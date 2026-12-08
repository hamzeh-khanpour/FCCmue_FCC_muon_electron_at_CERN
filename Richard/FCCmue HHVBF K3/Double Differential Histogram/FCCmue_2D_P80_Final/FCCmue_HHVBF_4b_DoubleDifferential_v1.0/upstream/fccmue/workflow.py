"""CERN workflow: immutable attempts, verified receipts, pilot gates, submissions."""
import getpass
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import traceback
from pathlib import Path
import numpy as np
from .common import (ROOT, cfg, sha, load, write_json, grid, jobdir, xurl, valid_tag,
                     write_csv, analysis_signature, digest_obj, PROD_STAGES, project_namespace)
from .generation import production_signature, production_job
from .analysis import analyze

def analysis_dir(eos,job):
    return Path(eos)/"analysis"/analysis_signature()/job["campaign"]/job["id"]

def worker_bundle(path):
    with tarfile.open(path,"w:gz") as t:
        for name in ("fccmue","config","cards","models","reference","run.py"):
            t.add(ROOT/name,arcname=name,filter=lambda m:None if "__pycache__" in Path(m.name).parts else m)

def package_output(output,path,success):
    with tarfile.open(path,"w") as t:
        if output.exists():
            for p in sorted(output.iterdir()):
                if p.is_file() and (success or not p.name.endswith((".lhe",".lhe.gz"))):
                    t.add(p,arcname=p.name)

def execute_worker(kind,identifier,manifest_file,template=None,payload=None):
    """Executed in a Condor-owned sandbox. Output files always exist on failure."""
    manifest=load(manifest_file)
    namespace=manifest["project_namespace"]
    jobs={j["job"]["id"]:j for j in manifest["entries"]}
    entry=jobs[identifier]; job=entry["job"]
    root=Path.cwd()
    output=root/"result_files"
    status="FAIL"
    try:
        if manifest["production_signature"]!=production_signature():
            raise ValueError("Worker production signature mismatch")
        if kind=="production":
            result=production_job(job,Path(template),entry["template_sha256"],output,manifest["mg5"])
            result["attempt_tag"]=manifest["tag"]
            result["submission_digest"]=digest_obj(manifest)
            write_json(output/"result.json",result)
            package_output(output,root/"job_output.tar",True)
            receipt={"status":"PASS","job":job,"kind":kind,"production_signature":production_signature(),
                     "payload_sha256":sha(root/"job_output.tar"),"payload_bytes":(root/"job_output.tar").stat().st_size,
                     "result":result}
        else:
            if manifest["analysis_signature"]!=analysis_signature():
                raise ValueError("Worker analysis signature mismatch")
            if sha(payload)!=entry["payload_sha256"]:
                raise ValueError("Production payload hash mismatch")
            with tarfile.open(payload,"r") as t:
                p=json.load(t.extractfile("result.json"))
                if p["status"]!="PASS" or p["job"]!=job:
                    raise ValueError("Production payload identity mismatch")
                info=t.getmember("decayed_events.lhe.gz")
                if not info.isfile(): raise ValueError("Invalid LHE tar member")
                with t.extractfile(info) as f,open(root/"decayed_events.lhe.gz","wb") as g:
                    shutil.copyfileobj(f,g)
            if sha(root/"decayed_events.lhe.gz")!=p["decayed"]["lhe_sha256"]:
                raise ValueError("Decayed LHE checksum mismatch")
            result=analyze(root/"decayed_events.lhe.gz",job,p["physical_4b_sigma_fb"],p["physical_4b_error_fb"])
            result["production_payload_sha256"]=entry["payload_sha256"]
            write_json(root/"analysis.json",result)
            receipt={"status":"PASS","kind":kind,"job":job,"production_signature":production_signature(),
                     "analysis_signature":analysis_signature(),"production_payload_sha256":entry["payload_sha256"],
                     "analysis_sha256":sha(root/"analysis.json"),
                     "scalar_azimuth":result["scalar_azimuth"]}
        status="PASS"
    except Exception as e:
        traceback.print_exc()
        receipt={"status":"FAIL","kind":kind,"job":job,"error":str(e),"production_signature":production_signature()}
        if kind=="production":
            output.mkdir(exist_ok=True)
            (output/"exception.txt").write_text(traceback.format_exc())
            package_output(output,root/"job_output.tar",False)
        else:
            write_json(root/"analysis.json",{"status":"FAIL","job":job,"error":str(e)})
    receipt["project_namespace"]=namespace
    write_json(root/"receipt.json",receipt)
    print(f"{kind} {job['campaign']} {identifier} {status}")
    return 0 if status=="PASS" else 1

def active_jobs():
    cmd=["condor_q",getpass.getuser(),"-json","-attributes",
         "FCCmueProject,FCCmueJobId,FCCmueCampaign,FCCmueKind,FCCmueAnalysisSig,JobStatus,ClusterId,ProcId"]
    p=subprocess.run(cmd,text=True,capture_output=True,check=True)
    rows=json.loads(p.stdout or "[]")
    return rows

def active_match(active,job,kind,eos):
    return any(r.get("FCCmueProject")==project_namespace(eos) and r.get("FCCmueJobId")==job["id"] and r.get("FCCmueCampaign")==job["campaign"]
               and r.get("FCCmueKind")==kind and
               (kind!="analysis" or r.get("FCCmueAnalysisSig")==analysis_signature()) for r in active)

def cached_hash(path,cache):
    path=Path(path); st=path.stat()
    key=str(path); token=[st.st_size,st.st_mtime_ns]
    if key in cache and cache[key]["stat"]==token:
        return cache[key]["sha256"]
    h=sha(path)
    cache[key]={"stat":token,"sha256":h}
    return h

def collect(eos,stage,kind="production",deep=False,save=True,active=None):
    """Validate each transferred receipt and payload; do not trust queue departure."""
    eos=Path(eos)
    namespace=project_namespace(eos)
    jobs=grid(stage)
    state=ROOT/"state"
    cachefile=state/"verified_hashes.json"
    cache={} if deep or not cachefile.exists() else load(cachefile)
    active=[] if active is None else active
    accepted=[]; missing=[]; failures=[]; duplicates=[]; pending=[]
    prod_index=None
    if kind=="analysis":
        prod_index={r["job"]["id"]:r for r in collect(eos,stage,"production",deep,save=False)["accepted"]}
    for job in jobs:
        parent=jobdir(eos,job) if kind=="production" else analysis_dir(eos,job)
        valid=[]; errors=[]
        receipts=sorted((parent/"attempts").glob("*/receipt.json"))
        for p in receipts:
            try:
                r=load(p)
                if r.get("status")!="PASS":
                    raise ValueError(r.get("error","Failed receipt"))
                if r.get("project_namespace")!=namespace or r["kind"]!=kind or r["job"]!=job or r["production_signature"]!=production_signature():
                    raise ValueError("Receipt identity/signature mismatch")
                if kind=="production":
                    payload=p.parent/"job_output.tar"
                    if cached_hash(payload,cache)!=r["payload_sha256"] or payload.stat().st_size!=r["payload_bytes"]:
                        raise ValueError("Payload checksum/size mismatch")
                    with tarfile.open(payload,"r") as t:
                        result=json.load(t.extractfile("result.json"))
                        if result!=r["result"] or result.get("status")!="PASS":
                            raise ValueError("Result receipt mismatch")
                        if result["decayed"]["events"]!=job["events"]:
                            raise ValueError("Incomplete decay sample")
                        if job["campaign"]!="direct-pilot" and result["stable"]["events"]!=job["events"]:
                            raise ValueError("Incomplete production sample")
                        if not t.getmember("decayed_events.lhe.gz").isfile():
                            raise ValueError("Missing decayed LHE")
                        if job["campaign"]!="direct-pilot" and not t.getmember("stable_events.lhe.gz").isfile():
                            raise ValueError("Missing stable LHE")
                    valid.append({"job":job,"path":str(payload),"payload_sha256":r["payload_sha256"],
                                  "bytes":r["payload_bytes"],"result":r["result"],"receipt":str(p)})
                else:
                    a=p.parent/"analysis.json"
                    if r["analysis_signature"]!=analysis_signature() or cached_hash(a,cache)!=r["analysis_sha256"]:
                        raise ValueError("Analysis signature/hash mismatch")
                    if job["id"] not in prod_index or r["production_payload_sha256"]!=prod_index[job["id"]]["payload_sha256"]:
                        raise ValueError("Analysis does not refer to accepted production")
                    result=load(a)
                    if result["status"]!="PASS" or result["job"]!=job or result["total"][0]!=job["events"] or result["analysis_signature"]!=analysis_signature():
                        raise ValueError("Analysis identity/count mismatch")
                    valid.append({"job":job,"path":str(a),"sha256":r["analysis_sha256"],
                                  "scalar_azimuth":r["scalar_azimuth"],"receipt":str(p)})
            except Exception as e:
                errors.append({"receipt":str(p),"reason":str(e)})
        if len(valid)>1:
            duplicates.append({"job":job["id"],"attempts":[v["receipt"] for v in valid]})
            # Choose only if operator has explicitly recorded an attempt.
            choice=parent/"accepted_attempt.json"
            if choice.exists():
                selected=[v for v in valid if v["receipt"]==load(choice)["receipt"]]
                if len(selected)==1:
                    accepted.append(selected[0]); duplicates.pop()
            continue
        if len(valid)==1:
            accepted.append(valid[0])
        elif active_match(active,job,kind,eos):
            pending.append(job["id"])
        elif errors:
            failures.append({"job":job["id"],"errors":errors})
        else:
            missing.append(job["id"])
    report={"stage":stage,"kind":kind,"project_namespace":namespace,"expected":len(jobs),"validated":len(accepted),
            "accepted":accepted,"missing":missing,"failed":failures,"duplicates":duplicates,"active":pending,
            "production_signature":production_signature(),"analysis_signature":analysis_signature(),
            "status":"COMPLETE" if len(accepted)==len(jobs) else "INCOMPLETE"}
    if save:
        write_json(eos/"manifests"/f"{kind}_{stage}_{analysis_signature()[:12] if kind=='analysis' else 'v1'}.json",report)
        write_json(cachefile,cache)
    return report

def pilot_requirements(eos,full=False):
    stages=["pilot-sm","pilot-bsm","direct-pilot"]+(["full-pilot"] if full else [])
    results={}
    for stage in stages:
        p=collect(eos,stage)
        a=collect(eos,stage,"analysis")
        if p["status"]!="COMPLETE" or a["status"]!="COMPLETE":
            raise ValueError("Production/analysis pilot incomplete: "+stage)
        for item in a["accepted"]:
            if not item["scalar_azimuth"]["pass"]:
                raise ValueError("Scalar azimuth validation failed: "+item["job"]["id"])
        results[stage]=(p,a)
    # Independent direct-decay comparison at E1 SM P0. Compare generator raw
    # rates (same historical decay convention), not reference-normalized rates.
    checks=[]
    for d in results["direct-pilot"][0]["accepted"]:
        s=next(x for x in results["pilot-sm"][0]["accepted"] if x["job"]["id"]==d["job"]["id"])
        dval=d["result"]["decayed"]; sval=s["result"]["decayed"]
        diff=abs(dval["sigma_fb"]-sval["sigma_fb"])
        allowed=max(5*math.hypot(dval["error_fb"],sval["error_fb"]),0.05*sval["sigma_fb"])
        row={"job":d["job"]["id"],"direct_raw_fb":dval["sigma_fb"],"madspin_raw_fb":sval["sigma_fb"],
             "allowed_rate_difference_fb":allowed,"rate_pass":diff<=allowed,"shape_checks":{}}
        da=load(next(x["path"] for x in results["direct-pilot"][1]["accepted"] if x["job"]["id"]==d["job"]["id"]))
        sa=load(next(x["path"] for x in results["pilot-sm"][1]["accepted"] if x["job"]["id"]==s["job"]["id"]))
        for obs in ("O_Phi","O_Theta","cosPhi","mHH"):
            n=np.array([b[0] for b in da["histograms"]["S0"][obs]["bins"]])
            m=np.array([b[0] for b in sa["histograms"]["S0"][obs]["bins"]])
            distance=float(np.max(np.abs(np.cumsum(n)/n.sum()-np.cumsum(m)/m.sum())))
            limit=2*math.sqrt(1/n.sum()+1/m.sum())
            row["shape_checks"][obs]={"cdf_distance":distance,"limit":limit,"pass":distance<=limit}
        checks.append(row)
    write_json(Path(eos)/"validation"/"direct_decay_comparison.json",checks)
    if not all(c["rate_pass"] and all(s["pass"] for s in c["shape_checks"].values()) for c in checks):
        raise ValueError("Direct decay comparison failed; inspect validation/direct_decay_comparison.json")
    return results

def approve(eos,free_gb,confirm):
    if not math.isfinite(free_gb) or free_gb<=0:
        raise ValueError("Enter a finite positive logical EOS free-space value")
    if not confirm:
        raise ValueError("Review actual Condor history/resource use and explicitly provide --confirm-resources")
    reports=pilot_requirements(eos,full=True)
    full=reports["full-pilot"][0]["accepted"]
    max_bytes=max(r["bytes"] for r in full)
    remaining=len(grid("baseline"))-len(full)
    estimated_gb=1.25*max_bytes*remaining/1e9+cfg("cern_paths")["min_eos_headroom_gb"]
    if free_gb<estimated_gb:
        raise ValueError(f"Insufficient EOS headroom: {free_gb:.2f} < estimated {estimated_gb:.2f} GB")
    gate={"project_namespace":project_namespace(eos),"production_signature":production_signature(),"analysis_signature":analysis_signature(),
          "free_gb_operator_reported":free_gb,"largest_full_pilot_bytes":max_bytes,
          "remaining_estimated_gb_including_headroom":estimated_gb,
          "resource_review_confirmed":True,"pilot_payload_hashes":[r["payload_sha256"] for r in full]}
    write_json(ROOT/"state/production_gate.json",gate)
    write_json(Path(eos)/"validation"/"production_gate.json",gate)
    return gate

def require_gate(eos):
    p=ROOT/"state/production_gate.json"
    if not p.exists(): raise ValueError("Full production gate absent; run approve after pilots")
    g=load(p)
    if g.get("project_namespace")!=project_namespace(eos) or g["production_signature"]!=production_signature() or g["analysis_signature"]!=analysis_signature():
        raise ValueError("Pilot gate no longer matches configuration")

def render_submit(subdir,manifest,eos,kind):
    """Generate documented CERN XRootD URL transfer submit syntax."""
    sd=Path(subdir).resolve()
    for p in (sd,ROOT,eos):
        if re.search(r'[\s,;"\x27$]',str(p)):
            raise ValueError("Path contains unsupported Condor metacharacters")
    resources=cfg("cern_paths")[kind]
    resource_lines=[f"request_cpus = {resources['cpus']}",f"request_memory = {resources['memory']}",
                    f"request_disk = {resources['disk']}",f'+JobFlavour = "{resources["flavour"]}"']
    output_files="receipt.json,job_output.tar" if kind=="production" else "receipt.json,analysis.json"
    template_file="$(inputfile)"
    rows=[
        "universe = vanilla",f"executable = {ROOT/'condor/worker.sh'}",
        f"initialdir = {sd}",
        f"arguments = {kind} $(jobid) $(inputname)",
        "should_transfer_files = YES","when_to_transfer_output = ON_EXIT",
        f"transfer_input_files = {sd/'worker_bundle.tar.gz'},{sd/'jobs.json'},$(inputfile)",
        f"transfer_output_files = {output_files}",
        "output_destination = $(destination)/"+manifest["tag"]+".$(ClusterId).$(ProcId)/",
        "MY.XRDCP_CREATE_DIR = True",
        "output = logs/$(jobid).$(ClusterId).$(ProcId).out",
        "error = logs/$(jobid).$(ClusterId).$(ProcId).err",
        "log = logs/$(jobid).$(ClusterId).$(ProcId).log",
        f'+FCCmueProject = "{project_namespace(eos)}"','+FCCmueJobId = "$(jobid)"','+FCCmueCampaign = "$(campaign)"',
        f'+FCCmueKind = "{kind}"',f'+FCCmueAnalysisSig = "{manifest["analysis_signature"]}"',
        *resource_lines,"max_materialize = 24",
        "queue jobid,campaign,inputfile,inputname,destination from ("
    ]
    for entry in manifest["entries"]:
        j=entry["job"]
        dest=(jobdir(eos,j) if kind=="production" else analysis_dir(eos,j))/"attempts"
        rows.append(" ".join((j["id"],j["campaign"],xurl(entry["input"]),Path(entry["input"]).name,xurl(dest))))
    rows.append(")")
    return "\n".join(rows)+"\n"

def prepare_submission(eos,mg,stage,kind,tag,only=None):
    valid_tag(tag); eos=Path(eos)
    if kind=="production":
        if stage=="full-pilot": pilot_requirements(eos)
        if stage in ("baseline","supplementary"): require_gate(eos)
    active=active_jobs()
    report=collect(eos,stage,kind,active=active)
    if report["duplicates"]:
        raise ValueError("Duplicate valid attempts; resolve explicitly using choose-attempt")
    accepted={r["job"]["id"] for r in report["accepted"]}
    target=grid(stage)
    if only:
        known={j["id"] for j in target}
        if not set(only)<=known or len(only)!=len(set(only)):
            raise ValueError("Invalid or duplicate --only job IDs")
        target=[j for j in target if j["id"] in only]
    selected=[j for j in target if j["id"] not in accepted and not active_match(active,j,kind,eos)]
    if kind=="analysis":
        prod={r["job"]["id"]:r for r in collect(eos,stage)["accepted"]}
        entries=[{"job":j,"input":prod[j["id"]]["path"],"payload_sha256":prod[j["id"]]["payload_sha256"]}
                 for j in selected if j["id"] in prod]
    else:
        template_dir=eos/"templates"/("direct" if stage=="direct-pilot" else "stable")
        t=load(template_dir/"manifest.json")
        if t.get("project_namespace")!=project_namespace(eos) or t["production_signature"]!=production_signature() or t["status"]!="PREPARED":
            raise ValueError("Template manifest mismatch")
        entries=[]
        for j in selected:
            x=t["templates"][j["channel"]]; p=template_dir/x["file"]
            if not p.is_file(): raise ValueError("Template missing")
            entries.append({"job":j,"input":str(p),"template_sha256":x["sha256"]})
    if not entries:
        print("No eligible missing jobs (already validated, active, or production not available).")
        return None
    sd=ROOT/"submissions"/tag
    sd.mkdir(parents=True,exist_ok=False)
    (sd/"logs").mkdir()
    manifest={"kind":kind,"tag":tag,"stage":stage,"entries":entries,"mg5":str(mg),"project_namespace":project_namespace(eos),
              "production_signature":production_signature(),"analysis_signature":analysis_signature()}
    write_json(sd/"jobs.json",manifest,exclusive=True)
    worker_bundle(sd/"worker_bundle.tar.gz")
    (sd/"jobs.sub").write_text(render_submit(sd,manifest,eos,kind))
    print(f"Prepared {len(entries)} jobs: {sd/'jobs.sub'} (not submitted)")
    return sd
