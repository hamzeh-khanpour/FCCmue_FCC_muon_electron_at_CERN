#!/usr/bin/env python3
"""Command-line interface. Prepares jobs; never submits automatically."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

from fccmue.common import ROOT,cfg,grid,load,write_csv,write_json,sha,jobdir,PROD_STAGES,project_namespace

def preflight(eos,mg):
    project_namespace(eos)
    try:
        import numpy,matplotlib
    except Exception as exc:
        raise ValueError("Python dependency check failed. On LXPLUS use /usr/bin/python3, export PYTHONNOUSERSITE=1 and unset PYTHONPATH; avoid mixing user NumPy with system Matplotlib.") from exc
    from fccmue.generation import mg_version
    print("MG5:",mg_version(mg).strip())
    print("Python:",sys.executable,sys.version)
    print("Project:",project_namespace(eos),eos)
    for exe in ("condor_submit","condor_q","xrdcp","gfortran","eos","fs"):
        location=shutil.which(exe)
        print(exe,location)
        if not location: raise ValueError("Missing "+exe)
    print("NumPy",numpy.__version__,"Matplotlib",matplotlib.__version__)
    f=subprocess.run(["fs","listquota",str(Path.home())],text=True,capture_output=True,check=True)
    print(f.stdout)
    rows=f.stdout.splitlines()
    tokens=rows[1].split()
    free=(int(tokens[1])-int(tokens[2]))/1048576
    print(f"AFS free: {free:.3f} GiB")
    if free<cfg("cern_paths")["min_afs_free_gib"]:
        raise ValueError("Insufficient AFS headroom")
    env=dict(os.environ,EOS_MGM_URL=cfg("cern_paths")["xrootd"])
    subprocess.run(["eos","quota",str(Path(eos).parent)],env=env,check=True)
    print("Review EOS logical free capacity manually. Worker environment and XRootD transfer must be proved by pilots.")
    print("Preflight passed on this LXPLUS node; no submission performed.")

def summarize(report):
    print(json.dumps({k:report[k] for k in ("stage","kind","expected","validated","status")},indent=2))
    print("Missing:",len(report["missing"]),"failed:",len(report["failed"]),"active:",len(report["active"]),"duplicates:",len(report["duplicates"]))
    if report["failed"]:
        for r in report["failed"][:10]:
            print(r["job"],r["errors"][-1]["reason"])

def verify_package():
    for line in (ROOT/"SHA256SUMS").read_text().splitlines():
        expected,rel=line.split("  ",1)
        if sha(ROOT/rel)!=expected:
            raise ValueError("Package checksum mismatch: "+rel)
    print("All distributed file checksums match.")

def assemble_delivery(eos,data,plots,dest,allow_partial=False):
    data=Path(data);plots=Path(plots);dest=Path(dest)
    manifest=load(data/"manifest.json")
    if manifest.get("project_namespace")!=project_namespace(eos):
        raise ValueError("Export belongs to a different project namespace")
    if not manifest["complete"] and not allow_partial:
        raise ValueError("Delivery data incomplete")
    meta=load(plots/"plot_metadata.json")
    if meta["data_manifest_sha256"]!=sha(data/"manifest.json"):
        raise ValueError("Plots do not belong to supplied data manifest")
    if not (data/"cross_sections.csv").is_file() or not (data/"cutflows.csv").is_file():
        raise ValueError("Missing numerical tables")
    pdfs=list(plots.rglob("*.pdf"))
    if not pdfs or any(not p.with_suffix(".png").is_file() for p in pdfs):
        raise ValueError("Missing paired PDF/PNG figures")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(dest,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
        checks=[]
        def add(p,name):
            checks.append(sha(p)+"  "+name)
            z.write(p,name)
        for path,prefix in ((data,"results"),(plots,"plots")):
            for p in sorted(path.rglob("*")):
                if p.is_file() and not p.name.endswith((".lhe",".lhe.gz",".tar",".tar.gz")):
                    add(p,str(Path(prefix)/p.relative_to(path)))
        for rel in ("fccmue","config","reference","cards","models","manifests","README.md","CERN_EXECUTION_GUIDE.md","PHYSICS_CONFIGURATION.md","VALIDATION.md","requirements.txt","run.py"):
            p=ROOT/rel
            files=[p] if p.is_file() else sorted(p.rglob("*"))
            for f in files:
                if f.is_file() and "__pycache__" not in f.parts:
                    add(f,str(Path("software")/f.relative_to(ROOT)))
        for p in sorted((Path(eos)/"validation").glob("*.json")):
            add(p,"validation/"+p.name)
        for p in sorted((Path(eos)/"manifests").glob("*.json")):
            add(p,"campaign_manifests/"+p.name)
        z.writestr("DELIVERY_SHA256SUMS","\n".join(checks)+"\n")
    with zipfile.ZipFile(dest) as z:
        bad=z.testzip()
        if bad: raise ValueError("Delivery archive failed integrity: "+bad)
    digest=sha(dest)
    with Path(str(dest)+".sha256").open("x") as f: f.write(digest+"  "+dest.name+"\n")
    print(dest,digest,sep="\n")

def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--eos",default=cfg("cern_paths")["eos"])
    p.add_argument("--mg5",default=cfg("cern_paths")["mg5"])
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("verify")
    sub.add_parser("preflight")
    g=sub.add_parser("grid");g.add_argument("--stage",choices=PROD_STAGES,default="baseline");g.add_argument("--out",type=Path)
    t=sub.add_parser("prepare-templates");t.add_argument("--direct",action="store_true")
    for name in ("prepare-jobs","prepare-analysis","collect","collect-analysis"):
        s=sub.add_parser(name);s.add_argument("--stage",required=True,choices=PROD_STAGES)
        if name.startswith("prepare"):
            s.add_argument("--tag",required=True);s.add_argument("--only",nargs="+")
        else:s.add_argument("--deep",action="store_true");s.add_argument("--queue",action="store_true")
    a=sub.add_parser("approve");a.add_argument("--free-eos-gb",type=float,required=True);a.add_argument("--confirm-resources",action="store_true")
    c=sub.add_parser("choose-attempt");c.add_argument("--stage",choices=PROD_STAGES,required=True)
    c.add_argument("--kind",choices=("production","analysis"),default="production");c.add_argument("--job-id",required=True);c.add_argument("--receipt",required=True)
    w=sub.add_parser("worker");w.add_argument("kind",choices=("production","analysis"));w.add_argument("job_id");w.add_argument("input")
    e=sub.add_parser("export");e.add_argument("--stage",choices=PROD_STAGES,required=True);e.add_argument("--out",required=True);e.add_argument("--allow-partial",action="store_true");e.add_argument("--covariance",action="store_true")
    q=sub.add_parser("plot");q.add_argument("--data",required=True);q.add_argument("--out",required=True);q.add_argument("--mode",choices=("focused","complete"),default="focused")
    for arg in ("observables","selections","channels","energies"):q.add_argument("--"+arg,nargs="+")
    q=sub.add_parser("prepare-plots");q.add_argument("--data",required=True);q.add_argument("--tag",required=True);q.add_argument("--mode",choices=("focused","complete"),default="focused")
    for arg in ("observables","selections","channels","energies"):q.add_argument("--"+arg,nargs="+")
    q=sub.add_parser("collect-plots");q.add_argument("--tag",required=True);q.add_argument("--out",required=True)
    sub.add_parser("plot-worker")
    n=sub.add_parser("covariance");n.add_argument("--data",required=True);n.add_argument("--energy",required=True);n.add_argument("--channel",required=True);n.add_argument("--selection",required=True);n.add_argument("--observable",required=True)
    d=sub.add_parser("delivery");d.add_argument("--data",required=True);d.add_argument("--plots",required=True);d.add_argument("--out",required=True);d.add_argument("--allow-partial",action="store_true")
    i=sub.add_parser("inspect");i.add_argument("--stage",choices=PROD_STAGES,required=True);i.add_argument("--job-id",required=True);i.add_argument("--lhe",required=True);i.add_argument("--decayed",action="store_true")
    l=sub.add_parser("extract-lhe");l.add_argument("--stage",choices=PROD_STAGES,required=True);l.add_argument("--job-id",required=True);l.add_argument("--out",required=True);l.add_argument("--stable",action="store_true")
    return p

def main():
    args=parser().parse_args();cmd=args.cmd
    if cmd in ("prepare-templates","inspect"):
        from fccmue.generation import prepare_templates,inspect_sample
    if cmd in ("prepare-jobs","prepare-analysis","collect","collect-analysis","approve","choose-attempt","worker","extract-lhe"):
        from fccmue.workflow import prepare_submission,collect,active_jobs,approve,execute_worker,analysis_dir
    if cmd=="verify": verify_package()
    elif cmd=="preflight": preflight(args.eos,args.mg5)
    elif cmd=="grid":
        jobs=grid(args.stage)
        print(f"{len(jobs)} configurations, {sum(j['events'] for j in jobs):,} events")
        if args.out: write_csv(args.out,jobs);print(args.out)
    elif cmd=="prepare-templates": print(json.dumps(prepare_templates(args.eos,args.mg5,args.direct),indent=2))
    elif cmd in ("prepare-jobs","prepare-analysis"):
        prepare_submission(args.eos,args.mg5,args.stage,"production" if cmd=="prepare-jobs" else "analysis",args.tag,args.only)
    elif cmd in ("collect","collect-analysis"):
        summarize(collect(args.eos,args.stage,"production" if cmd=="collect" else "analysis",args.deep,active=active_jobs() if args.queue else None))
    elif cmd=="approve": print(json.dumps(approve(args.eos,args.free_eos_gb,args.confirm_resources),indent=2))
    elif cmd=="choose-attempt":
        j=next(j for j in grid(args.stage) if j["id"]==args.job_id)
        parent=jobdir(args.eos,j) if args.kind=="production" else analysis_dir(args.eos,j)
        r=collect(args.eos,args.stage,args.kind)
        duplicate=next((v for v in r["duplicates"] if v["job"]==args.job_id),None)
        if duplicate is None or args.receipt not in duplicate["attempts"]: raise ValueError("Not a currently valid duplicate receipt")
        write_json(parent/"accepted_attempt.json",{"receipt":args.receipt},exclusive=True)
    elif cmd=="worker": return execute_worker(args.kind,args.job_id,Path.cwd()/"jobs.json",template=args.input,payload=args.input)
    elif cmd=="export":
        from fccmue.export import export
        print(export(args.eos,args.stage,args.out,args.allow_partial,args.covariance))
    elif cmd=="plot":
        from fccmue.plotting import plot_all
        plot_all(args.data,args.out,args.mode,args.observables,args.selections,args.channels,args.energies)
        print(args.out)
    elif cmd=="prepare-plots":
        from fccmue.plot_batch import prepare_plot_batch
        prepare_plot_batch(args.eos,args.data,args.tag,args.mode,{k:getattr(args,k) for k in ("observables","selections","channels","energies")})
    elif cmd=="collect-plots":
        from fccmue.plot_batch import collect_plots
        collect_plots(args.eos,args.tag,args.out)
    elif cmd=="plot-worker":
        from fccmue.plot_batch import plot_worker
        return plot_worker()
    elif cmd=="covariance":
        from fccmue.export import covariance_from_export
        covariance_from_export(args.data,args.energy,args.channel,args.selection,args.observable)
    elif cmd=="delivery": assemble_delivery(args.eos,args.data,args.plots,args.out,args.allow_partial)
    elif cmd=="inspect":
        j=next(j for j in grid(args.stage) if j["id"]==args.job_id)
        print(json.dumps(inspect_sample(args.lhe,j,args.decayed,header=not args.decayed),indent=2))
    elif cmd=="extract-lhe":
        r=collect(args.eos,args.stage)
        item=next(r for r in r["accepted"] if r["job"]["id"]==args.job_id)
        member="stable_events.lhe.gz" if args.stable else "decayed_events.lhe.gz"
        with tarfile.open(item["path"]) as t:
            with t.extractfile(member) as f,Path(args.out).open("xb") as g: shutil.copyfileobj(f,g)
        expected=item["result"]["stable" if args.stable else "decayed"]["lhe_sha256"]
        if sha(args.out)!=expected:raise ValueError("Extracted LHE hash mismatch")
        print(args.out,expected)
    return 0

if __name__=="__main__":
    try: sys.exit(main())
    except Exception as e:
        print("ERROR:",e,file=sys.stderr)
        sys.exit(1)
