"""Use the archived four-diagram workflow, then explicitly run MadSpin."""
import gzip
import io
import math
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from itertools import zip_longest
from functools import lru_cache
from contextlib import contextmanager
from pathlib import Path
import numpy as np
from . import card_utils
from .common import (ROOT,CHANNELS,ORDERS,PREFIX,cfg,sha,write_json,sigma_closure,digest_obj,project_namespace)
from .lhe_reader import LHE,banner_card
from .kinematics import validate_topology,norm

@lru_cache(maxsize=1)
def production_signature():
    files=[ROOT/"config/physics.json",ROOT/"reference/scan_points.csv",ROOT/"reference/surface_fits.json"]+[ROOT/"fccmue"/n for n in ("generation.py","common.py","card_utils.py","kinematics.py","lhe_reader.py")]
    files+=sorted(p for p in (ROOT/"cards").iterdir() if p.is_file())
    files+=sorted(p for p in (ROOT/"models/HHVBF_UFO_FCCmue").glob("*") if p.is_file())
    return digest_obj({str(p.relative_to(ROOT)):sha(p) for p in files})

def mg_version(mg):
    mg=Path(mg)
    if not (mg/"bin/mg5_aMC").is_file():
        raise ValueError("Missing MG5 executable: "+str(mg))
    text=(mg/"VERSION").read_text()
    if not re.search(r"(?m)^\s*version\s*=\s*3\.6\.4\s*$",text):
        raise ValueError("Expected MadGraph 3.6.4: "+text)
    return text

def install_model(mg):
    src=ROOT/"models/HHVBF_UFO_FCCmue"
    dst=Path(mg)/"models"/src.name
    if not dst.exists():
        shutil.copytree(src,dst)
    for p in src.glob("*"):
        if p.is_file() and (not (dst/p.name).is_file() or sha(p)!=sha(dst/p.name)):
            raise ValueError("Existing different UFO preserved: "+str(dst/p.name))
    return dst

def run_logged(cmd,cwd,log,stdin=None):
    with Path(log).open("w") as f:
        ret=subprocess.run([str(x) for x in cmd],cwd=cwd,stdout=f,stderr=subprocess.STDOUT,
                           input=stdin,text=True)
    text=Path(log).read_text(errors="replace")
    if ret.returncode or re.search(r"interrupted with error|Command .* interrupted|Traceback \(most recent call last\)",text,re.I):
        raise RuntimeError(f"Command failed: {cmd}; inspect {log}")
    return text

def proc_command(channel,direct=False):
    return "generate "+CHANNELS[channel]+" "+ORDERS+(", h > b b~" if direct else "")

def write_proc_card(path,channel,output,direct=False,combined=False):
    rows=PREFIX.copy()
    if combined:
        template=ROOT/"cards/combined_HH.mg5"
        rows += ["generate "+CHANNELS["CC"]+" "+ORDERS+" @1",
                 "add process "+CHANNELS["NC"]+" "+ORDERS+" @2"]
    else:
        template=ROOT/"cards"/(channel+("_direct.mg5" if direct else "_HH.mg5"))
        rows.append(proc_command(channel,direct))
    rows.append("output "+str(output))
    content=template.read_text().replace("@OUTPUT@",str(output))
    if content.strip()!="\n".join(rows):
        raise ValueError("Bundled and generated process cards differ")
    Path(path).write_text(content)

def validate_matrix_header(header,channel):
    tokens=header.split()
    if tokens and re.fullmatch(r"@[0-9]+",tokens[-1]):
        tokens.pop()
    base=CHANNELS[channel].split()
    orders=tokens[len(base):]
    if tokens[:len(base)]!=base:
        raise ValueError(f"Unexpected matrix process header: {header}")
    if len(orders)!=5 or set(orders)!={"QCD=0","QED<=4","CV<=2","C2V<=1","C3<=1"}:
        raise ValueError(f"Unexpected matrix order restriction: {orders}")

def validate_stable_matrix(text,channel):
    counts=re.findall(r"PARAMETER\s*\(\s*NGRAPHS\s*=\s*(\d+)\s*\)",text,re.I)
    if not counts or any(int(n)!=4 for n in counts):
        raise ValueError("Not the validated four-diagram process")
    headers=sorted(set(re.findall(r"^C\s+Process:\s*(.*?)\s*$",text,re.M)))
    if len(headers)!=1:
        raise ValueError("Unexpected matrix process headers: "+str(headers))
    validate_matrix_header(headers[0],channel)

def export_evidence(proc,channel,direct=False):
    sub=[p for p in (proc/"SubProcesses").glob("P*") if p.is_dir()]
    if len(sub)!=1:
        raise ValueError("Unexpected subprocess count")
    files=list(sub[0].glob("template_matrix*.f")) or list(sub[0].glob("matrix*.f"))
    if not files:
        raise ValueError("Exported matrix code missing")
    evidence={}
    for p in files:
        text=p.read_text()
        if not direct:
            validate_stable_matrix(text,channel)
        evidence[str(p.relative_to(proc))]=sha(p)
    coupling=proc/"Source/MODEL/couplings1.f"
    if not direct:
        compact=re.sub(r"\s+","",coupling.read_text()).upper()
        if "GC_89=-6.000000D+00*MDL_C3*MDL_COMPLEXI*MDL_LAM*MDL_VEV" not in compact:
            raise ValueError("Trilinear coupling mismatch")
        evidence[str(coupling.relative_to(proc))]=sha(coupling)
    return evidence

@contextmanager
def template_workspace(eos,direct):
    with tempfile.TemporaryDirectory(prefix="fccmue_templates_") as tmp:
        work=Path(tmp)
        try:
            yield work
        except Exception as exc:
            try:
                dest=Path(eos)/"diagnostics"; dest.mkdir(parents=True,exist_ok=True)
                saved=Path(tempfile.mkdtemp(prefix="direct_" if direct else "stable_",dir=dest))
                for p in work.iterdir():
                    if p.is_file() and p.suffix in (".log",".mg5"):
                        shutil.copy2(p,saved/p.name)
                (saved/"error.txt").write_text(str(exc)+"\n")
                print(f"Template diagnostics preserved: {saved}",file=sys.stderr)
            except Exception as diagnostic_error:
                print(f"Could not preserve diagnostics: {diagnostic_error}",file=sys.stderr)
            raise

def prepare_templates(eos,mg,direct=False):
    namespace=project_namespace(eos)
    mg=Path(mg).resolve(); version=mg_version(mg); install_model(mg)
    eos=Path(eos)
    dest=eos/"templates"/("direct" if direct else "stable")
    if dest.exists():
        raise ValueError(f"Template destination exists, preserving it: {dest}")
    if not shutil.which("gfortran"):
        raise ValueError("gfortran is required")
    with template_workspace(eos,direct) as work:
        templates={}
        for channel in CHANNELS:
            proc=work/channel
            card=work/(channel+".mg5")
            write_proc_card(card,channel,proc,direct)
            run_logged([sys.executable,mg/"bin/mg5_aMC",card],work,work/(channel+".log"))
            for p in (proc/"bin/generate_events",proc/"Cards/run_card.dat",proc/"Cards/param_card.dat"):
                if not p.is_file():
                    raise ValueError("Incomplete MadEvent export "+str(p))
            generated=(proc/"Cards/param_card.dat").read_text()
            block=re.search(r"(?im)^\s*block\s+new\b[^\n]*\n(.*?)(?=^\s*(?:block|decay)\b|\Z)",generated,re.S|re.M|re.I)
            if block is None or {int(i) for i in re.findall(r"(?m)^\s*([123])\s+[+-]?[\d.]",block[1])}!={1,2,3}:
                raise ValueError("Generated UFO did not preserve all NEW parameters")
            ev=export_evidence(proc,channel,direct)
            shutil.copy2(ROOT/"cards/param_card_SM.dat",proc/"Cards/param_card.dat")
            shutil.copy2(ROOT/"cards/param_card_SM.dat",proc/"Cards/param_card_default.dat")
            original=proc/"Cards/proc_card_mg5.dat"
            shutil.copy2(original,proc/"FCCMUE_ORIGINAL_proc_card.dat")
            # Preserve explicit original commands; independently audited matrix source.
            original.write_text(card.read_text())
            for p in proc.rglob("*"):
                resolved=p.resolve(strict=True)
                if proc.resolve() not in resolved.parents and resolved!=proc.resolve():
                    raise ValueError("External template file dependency "+str(p))
                if not (p.is_file() or p.is_dir()):
                    raise ValueError("Unsupported template member")
            archive=work/(channel+".tar.gz")
            with tarfile.open(archive,"w:gz",dereference=True) as t:
                t.add(proc,arcname="process",filter=lambda x:None if "__pycache__" in Path(x.name).parts else x)
            templates[channel]={"file":archive.name,"sha256":sha(archive),"bytes":archive.stat().st_size,
                                "process":proc_command(channel,direct),"matrix_evidence":ev}
        if not direct:
            combined=work/"combined"
            card=work/"combined.mg5"
            write_proc_card(card,None,combined,combined=True)
            run_logged([sys.executable,mg/"bin/mg5_aMC",card],work,work/"combined.log")
            sub=[p for p in (combined/"SubProcesses").glob("P*") if p.is_dir()]
            if len(sub)!=2:
                raise ValueError("Combined process must export two separate subprocesses")
            found=[]
            for p in sub:
                files=list(p.glob("template_matrix*.f")) or list(p.glob("matrix*.f"))
                if not files: raise ValueError("Combined matrix code missing")
                matches=[]
                for c in CHANNELS:
                    try:
                        for f in files: validate_stable_matrix(f.read_text(),c)
                        matches.append(c)
                    except ValueError: pass
                if len(matches)!=1: raise ValueError("Combined subprocess validation failed: "+str(p))
                found.extend(matches)
            if sorted(found)!=sorted(CHANNELS):
                raise ValueError("Combined CC/NC external states not verified")
        dest.mkdir(parents=True,exist_ok=False)
        for c in CHANNELS:
            for suffix in (".tar.gz",".log",".mg5"):
                shutil.copy2(work/(c+suffix),dest/(c+suffix))
        if not direct:
            for name in ("combined.log","combined.mg5"):
                shutil.copy2(work/name,dest/name)
        manifest={"status":"PREPARED","mg5_version":version,"production_signature":production_signature(),"project_namespace":namespace,
                  "direct":direct,"combined_verified":not direct,"templates":templates}
        write_json(dest/"manifest.json",manifest,exclusive=True)
    return manifest

def unpack_template(path,target):
    with tarfile.open(path,"r:gz") as t:
        seen=set()
        for m in t.getmembers():
            p=Path(m.name)
            if p.is_absolute() or ".." in p.parts or not p.parts or p.parts[0]!="process" or m.name in seen or not (m.isfile() or m.isdir()):
                raise ValueError("Unsafe template member "+m.name)
            seen.add(m.name)
        t.extractall(target)

def set_runtime_param(k):
    original=(ROOT/"cards/param_card_SM.dat").read_text()
    lines=[]; block=None; n=0
    for line in original.splitlines():
        t=line.split("#",1)[0].split()
        if t and t[0].lower()=="block":
            block=t[1].lower()
        elif t and t[0].lower()=="decay":
            block=None
        elif block=="new" and t and t[0]=="3":
            line=f"  3 {k:.12e} # C3 = kappa3"; n+=1
        lines.append(line)
    if n!=1:
        raise ValueError("Missing or duplicate NEW[3]")
    return "\n".join(lines)+"\n"

def params(text):
    out={}; block=None
    for line in text.splitlines():
        t=line.split("#",1)[0].split()
        if not t: continue
        if t[0].lower()=="block":
            block=t[1].lower(); continue
        if t[0].lower()=="decay":
            key=("decay",int(t[1])); val=t[2]; block=None
        elif block:
            key=(block,*map(int,t[:-1])); val=t[-1]
        else: continue
        if key in out: raise ValueError("Duplicate SLHA entry")
        out[key]=float(val.replace("D","E").replace("d","e"))
    return out

def verify_header(lhe,job):
    run=card_utils.parse(banner_card(lhe.header,"MGRunCard"))
    expected={"lpp1":"0","lpp2":"0","ebeam1":str(job["electron_GeV"]),
              "ebeam2":str(job["muplus_GeV"]),"polbeam1":"0","polbeam2":str(job["pol"]),
              "iseed":str(job["seed"]),"nevents":str(job["events"])}
    for k,v in expected.items():
        if k not in run or not card_utils._equal(v,run[k]):
            raise ValueError("Banner run-card mismatch "+k)
    actual=params(banner_card(lhe.header,"slha"))
    for k,v in params(set_runtime_param(job["kappa3"])).items():
        if k not in actual or not math.isclose(actual[k],v,rel_tol=1e-10,abs_tol=1e-14):
            raise ValueError("Banner parameter mismatch "+str(k))

def inspect_sample(path,job,decayed=False,header=False,mass_tol=None):
    n=0; minw=math.inf; maxw=0.; sumw=0.; q=0.; max_res=0.
    with LHE(path) as f:
        if f.beams!=(11,-13) or f.energies!=(job["electron_GeV"],job["muplus_GeV"]):
            raise ValueError("Incorrect LHE beams")
        if header: verify_header(f,job)
        if f.sigma_pb<=0 or f.error_pb<0 or f.idwtup not in (-4,4,3,-3):
            raise ValueError("Unsupported or bad LHE normalization")
        for ev in f.events():
            _,res=validate_topology(ev,job["channel"],decayed,mass_tol=mass_tol)
            inc={p.pdg:p.p for p in ev.particles if p.status==-1}
            expected=[np.array([job["electron_GeV"],0.,0.,job["electron_GeV"]]),
                      np.array([job["muplus_GeV"],0.,0.,-job["muplus_GeV"]])]
            if max(norm(inc[11]-expected[0]),norm(inc[-13]-expected[1]))>cfg("physics")["momentum_tolerance_GeV"]:
                raise ValueError("Event-level beam direction or energy mismatch")
            if ev.weight<=0: raise ValueError("Non-positive weight in expected positive LO sample")
            n+=1; minw=min(minw,ev.weight); maxw=max(maxw,ev.weight)
            sumw+=ev.weight; q+=ev.weight**2; max_res=max(max_res,res)
        if n!=job["events"]: raise ValueError(f"Event count {n} != {job['events']}")
        if not math.isclose(minw,maxw,rel_tol=0.005): raise ValueError("Not an unweighted sample")
        target=f.sigma_pb if abs(f.idwtup)==4 else 1.
        if not math.isclose(minw,target,rel_tol=.005,abs_tol=1e-14):
            raise ValueError(f"Event weights inconsistent with IDWTUP {f.idwtup}: {minw} versus {target}")
        return {"events":n,"sigma_fb":1000*f.sigma_pb,"error_fb":1000*f.error_pb,
                "idwtup":f.idwtup,"sumw":sumw,"sumw2":q,"min_weight":minw,"max_weight":maxw,
                "max_momentum_residual_GeV":max_res,"lhe_sha256":sha(path)}

def parent_closure(stable,decayed,job):
    with LHE(stable) as a,LHE(decayed) as b:
        maxres=0.
        for x,y in zip_longest(a.events(),b.events()):
            if x is None or y is None: raise ValueError("MadSpin event count changed")
            v=[p.p for p in x.particles if p.status==1 and p.pdg==25]
            w=[p.p for p in y.particles if p.status==2 and p.pdg==25]
            if len(v)!=2 or len(w)!=2: raise ValueError("Missing Higgs parents")
            res=min(max(norm(v[0]-w[0]),norm(v[1]-w[1])),max(norm(v[0]-w[1]),norm(v[1]-w[0])))
            recoil_a={p.pdg:p.p for p in x.particles if p.status==1 and p.pdg!=25}
            recoil_b={p.pdg:p.p for p in y.particles if p.status==1 and abs(p.pdg)!=5}
            if recoil_a.keys()!=recoil_b.keys():raise ValueError("MadSpin recoil identities changed")
            res=max(res,max(norm(recoil_a[k]-recoil_b[k]) for k in recoil_a))
            maxres=max(maxres,res)
            if res>cfg("physics")["momentum_tolerance_GeV"]:
                raise ValueError("MadSpin parent momenta/order differ from stable event")
    return maxres

def configure_me(proc,mg):
    cfgpath=proc/"Cards/me5_configuration.txt"
    lines=cfgpath.read_text().splitlines() if cfgpath.exists() else []
    lines=[x for x in lines if not re.match(r"^\s*(run_mode|nb_core|automatic_html_opening|mg5_path)\s*=",x)]
    cfgpath.write_text("\n".join(lines+["run_mode = 0","nb_core = 1","automatic_html_opening = False","mg5_path = "+str(mg)])+"\n")
    for p in (proc/"Cards").iterdir():
        if p.is_file() and not p.name.endswith("_default.dat") and (p.name.startswith("madanalysis5_") or p.name in ("pythia_card.dat","pythia8_card.dat","delphes_card.dat","pgs_card.dat","rivet_card.dat","madspin_card.dat","reweight_card.dat")):
            p.unlink()  # only a newly extracted worker template

def copy_gz(source,dest):
    if source.suffix==".gz":
        shutil.copy2(source,dest)
    else:
        with source.open("rb") as f,gzip.open(dest,"wb") as g: shutil.copyfileobj(f,g)

def production_job(job,template,expected_hash,output,mg):
    """All modifications are within a disposable, job-owned scratch directory."""
    output=Path(output); output.mkdir(exist_ok=False)
    work=output.parent/"work"
    work.mkdir(exist_ok=False)
    if sha(template)!=expected_hash: raise ValueError("Transferred template hash mismatch")
    mg_version(mg)
    unpack_template(template,work)
    proc=work/"process"
    direct=job["campaign"]=="direct-pilot"
    export_evidence(proc,job["channel"],direct)
    cards=proc/"Cards"
    run=cards/"run_card.dat"
    reference=ROOT/"cards"/f'{job["energy"]}_{job["channel"]}_HH_run_card.dat'
    if direct:
        # A decayed matrix-element export has extra b-specific run-card keys.
        # Keep its complete schema but copy every shared archived setting.
        text=run.read_text()
        old=card_utils.parse(reference.read_text())
        common={k:v for k,v in old.items() if k in card_utils.parse(text)}
        run.write_text(card_utils.replace(text,common))
    else:
        shutil.copy2(reference,run)
    a=card_utils.configure(run,job["electron_GeV"],job["muplus_GeV"],job["pol"],job["events"],job["seed"])
    (cards/"param_card.dat").write_text(set_runtime_param(job["kappa3"]))
    shutil.copy2(cards/"param_card.dat",cards/"param_card_default.dat")
    configure_me(proc,mg)
    for name in ("proc_card_mg5.dat","param_card.dat","run_card.dat","me5_configuration.txt"):
        shutil.copy2(cards/name,output/name)
    write_json(output/"run_card_audit.json",a)
    log=run_logged([sys.executable,proc/"bin/generate_events","-f"],proc,output/"production.log")
    seeds=set(map(int,re.findall(r"Using random number seed offset\s*=\s*(\d+)",log)))
    if seeds!={job["seed"]}: raise ValueError("Production seed not verified: "+str(seeds))
    before=card_utils.parse((output/"run_card.dat").read_text())
    after=card_utils.parse(run.read_text())
    for k,v in before.items():
        if k=="iseed" and after.get(k)=="0":continue
        if k not in after or not card_utils._equal(v,after[k]):
            raise ValueError("MadEvent changed configured run setting: "+k)
    stable=[p for p in (proc/"Events").glob("run_*/unweighted_events.lhe*") if p.is_file() and p.name in ("unweighted_events.lhe","unweighted_events.lhe.gz")]
    if len(stable)!=1: raise ValueError("Missing or ambiguous generated LHE")
    stable=stable[0]
    # Direct-decay validation preserves the raw generator rate; it is not a
    # replacement for the physical BR-normalized production campaign.
    if direct:
        copy_gz(stable,output/"decayed_events.lhe.gz")
        dt=inspect_sample(output/"decayed_events.lhe.gz",job,decayed=True,header=True,mass_tol=0.20)
        for p in (proc/"Events").glob("run_*/*banner*.txt"):
            shutil.copy2(p,output/(p.parent.name+"_"+p.name))
        return {"status":"PASS","job":job,"production_signature":production_signature(),
                "template_sha256":expected_hash,"decayed":dt,
                "normalization":"Direct finite-width generator rate; historical width/Yukawa; validation only",
                "physical_4b_sigma_fb":dt["sigma_fb"],"physical_4b_error_fb":dt["error_fb"],
                "production_seed_log_verified":job["seed"]}
    copy_gz(stable,output/"stable_events.lhe.gz")
    st=inspect_sample(output/"stable_events.lhe.gz",job,header=True)
    closure=sigma_closure(job,st["sigma_fb"],st["error_fb"])
    if closure["status"]=="FAIL": raise ValueError("Inclusive rate closure failed: "+str(closure))
    ms_card=(ROOT/"cards/madspin_card.template").read_text().replace("@DECAY_SEED@",str(job["decay_seed"]))
    (cards/"madspin_card.dat").write_text(ms_card)
    shutil.copy2(cards/"madspin_card.dat",output/"madspin_card.dat")
    # Explicit documented LO Madevent interface; no shower.
    run_logged([sys.executable,proc/"bin/madevent"],proc,output/"madspin.log",
               stdin=f"decay_events {stable.parent.name} -f\nquit\n")
    dec=[p for d in (proc/"Events").glob(stable.parent.name+"_decayed_*") if d.is_dir()
         for p in d.glob("*.lhe*") if p.name in ("unweighted_events.lhe","unweighted_events.lhe.gz","events.lhe","events.lhe.gz")]
    if len(dec)!=1: raise ValueError("Missing or ambiguous MadSpin decay LHE; inspect madspin.log")
    copy_gz(dec[0],output/"decayed_events.lhe.gz")
    dt=inspect_sample(output/"decayed_events.lhe.gz",job,decayed=True)
    with LHE(output/"decayed_events.lhe.gz") as df:
        seed_records={int(x) for x in re.findall(r"(?im)^\s*set\s+seed\s+(\d+)\s*$",df.header)}
        if seed_records and seed_records!={job["decay_seed"]}:
            raise ValueError("MadSpin banner seed mismatch")
    dm=parent_closure(output/"stable_events.lhe.gz",output/"decayed_events.lhe.gz",job)
    br=cfg("physics")["br_hbb"]
    generator_ratio=dt["sigma_fb"]/st["sigma_fb"]
    if not 0<generator_ratio<=1.005: raise ValueError("Unexpected MadSpin branch-normalization ratio")
    for p in (proc/"Events").glob("run_*/*banner*.txt"):
        shutil.copy2(p,output/(p.parent.name+"_"+p.name))
    result={"status":"PASS","job":job,"production_signature":production_signature(),"template_sha256":expected_hash,
            "stable":st,"decayed":dt,"reference_closure":closure,
            "generator_decay_to_stable_ratio":generator_ratio,"br_hbb_reference":br,
            "physical_4b_sigma_fb":st["sigma_fb"]*br**2,"physical_4b_error_fb":st["error_fb"]*br**2,
            "normalization":"Use stable XSECUP in pb converted to fb, multiplied by reference BR^2 exactly once; use decayed events for relative bin fractions.",
            "decay_seed_card":job["decay_seed"],"decay_seed_banner_verified":bool(seed_records),
            "production_seed_log_verified":job["seed"],"max_parent_difference_GeV":dm}
    return result
