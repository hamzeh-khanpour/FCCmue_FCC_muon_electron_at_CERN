"""Configuration, provenance and deterministic grid helpers."""
import csv
import hashlib
import json
import math
import os
import re
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config"
CHANNELS = {"CC": "e- mu+ > ve vm~ h h", "NC": "e- mu+ > e- mu+ h h"}
ORDERS = "QCD=0 QED=4 CV=2 C2V=1 C3=1"
PREFIX = ["set automatic_html_opening False", "set group_subprocesses False",
          "set gauge unitary", "import model HHVBF_UFO_FCCmue-fccmue"]
EXPECTED = {"CC": [12,-14], "NC": [11,-13]}
PROD_STAGES=("pilot-sm","pilot-bsm","direct-pilot","full-pilot","baseline","supplementary")

def load(path):
    return json.loads(Path(path).read_text())

@lru_cache(maxsize=None)
def cfg(name):
    return load(CONFIG / (name + ".json"))

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def hash_stream(f):
    h = hashlib.sha256()
    for chunk in iter(lambda: f.read(1024*1024), b""):
        h.update(chunk)
    return h.hexdigest()

def digest_obj(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",",":")).encode()).hexdigest()

def project_namespace(eos):
    path=os.path.normpath(str(eos))
    if not os.path.isabs(path):
        raise ValueError("Project EOS root must be absolute")
    if Path(path).name in ("FCCmue_HHVBF_4b_Differential_v1", "FCCmue_HHVBF_4b_Differential_v1.0"):
        raise ValueError("Legacy v1.0 EOS root is read-only to this release; choose a fresh v1.1 root")
    return "FCCmue-4b-v1.1-"+digest_obj(path)[:20]

def write_json(path, data, exclusive=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x" if exclusive else "w") as f:
        json.dump(data, f, indent=2, sort_keys=True, allow_nan=False)
        f.write("\n")

def label_k(k):
    d = Decimal(str(k))
    if not d.is_finite():
        raise ValueError("Nonfinite kappa3")
    s = format(abs(d).normalize(), "f").replace(".", "p")
    return ("m" if d < 0 else "p") + s

def job_id(e,c,p,k):
    return f"{e}_{c}_P{p:03d}_k{label_k(k)}"

def valid_tag(s):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",s):
        raise ValueError("Invalid submission/analysis tag")
    return s

def jobdir(eos, job):
    return Path(eos)/job["campaign"]/job["energy"]/job["channel"]/f'P{job["pol"]:03d}'/("k"+label_k(job["kappa3"]))

def xurl(path, endpoint=None):
    path = str(path)
    if not path.startswith("/"):
        raise ValueError("EOS path must be absolute")
    return (endpoint or cfg("cern_paths")["xrootd"]).rstrip("/") + "/" + path

def grid(stage="baseline", events=None):
    p=cfg("physics")
    base=[]
    supplements=[]
    fits=load(ROOT/"reference/surface_fits.json")["by_energy"]
    for e, beams in p["energies"].items():
        for c in p["channels"]:
            for pol in p["polarizations"]:
                for k in p["kappa3"]:
                    base.append((e,c,pol,k))
                a,b,q,d,f,g=fits[e]["total"]["coefficients_fb"]
                pp=pol/100
                km=-(b+pp*f)/(2*(q+pp*g))
                extra=list(p["supplementary"])
                if p.get("supplementary_fit_points"):
                    extra += [round(km,8),round(2*km-1,8)]
                for k in extra:
                    if k not in p["kappa3"]:
                        supplements.append((e,c,pol,k))
    if stage=="direct-pilot":
        rows=[("E1",c,0,1) for c in p["channels"]]
    elif stage in ("pilot-sm","pilot-bsm","full-pilot"):
        rows = [(e,c,0,1) for e in p["energies"] for c in p["channels"]] if stage != "pilot-bsm" else [(e,c,80,0 if e=="E1" else 2) for e in p["energies"] for c in p["channels"]]
    elif stage == "baseline":
        rows = base
    elif stage == "supplementary":
        rows = supplements
    else:
        raise ValueError("Unknown grid")
    campaign = stage if stage.startswith("pilot-") or stage=="direct-pilot" else "production" if stage in ("baseline","full-pilot") else "supplementary"
    n=int(events or (p["pilot_events"] if stage.startswith("pilot-") or stage=="direct-pilot" else p["events"]))
    if not 1<=n<=1000000:
        raise ValueError("Events must be 1..1000000")
    lookup={x:i for i,x in enumerate(base+supplements)}
    out=[]
    shift=10000000 if stage=="pilot-sm" else 20000000 if stage=="pilot-bsm" else 30000000 if stage=="direct-pilot" else 0
    for e,c,pol,k in rows:
        i=lookup[e,c,pol,k]
        seed=p["seed_base"]+shift+10*i+1
        out.append(dict(id=job_id(e,c,pol,k),campaign=campaign,energy=e,channel=c,pol=pol,kappa3=k,
                        electron_GeV=p["energies"][e][0],muplus_GeV=p["energies"][e][1],
                        events=n,seed=seed,decay_seed=seed+1))
    if len({j["id"] for j in out})!=len(out):
        raise ValueError("Job ID collision")
    return out

def references():
    with (ROOT/"reference/scan_points.csv").open() as f:
        rows=list(csv.DictReader(f))
    return {job_id(r["energy_id"],r["process_id"].split("_")[0],
               int(r["polarization_percent"]),float(r["kappa3"])):r for r in rows}

def sigma_closure(job,sigma,error):
    r=references().get(job["id"])
    if r is None:
        # Supplementary off-grid values have no independent integrated reference.
        return {"status":"NO_DIRECT_REFERENCE"}
    ref,err=float(r["sigma_fb"]),float(r["sigma_mc_err_fb"])
    pull=(sigma-ref)/math.hypot(error,err)
    return {"status":"PASS" if abs(pull)<=cfg("physics")["closure_max_pull"] else "FAIL",
            "pull":pull,"reference_fb":ref,"reference_error_fb":err}

def write_csv(path, rows):
    rows=list(rows)
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",newline="") as f:
        if rows:
            fields=list(dict.fromkeys(k for r in rows for k in r))
            w=csv.DictWriter(f,fieldnames=fields)
            w.writeheader()
            w.writerows(rows)

@lru_cache(maxsize=1)
def analysis_signature():
    files=[CONFIG/(n+".json") for n in ("physics","cuts","binning")]
    files+=[ROOT/"fccmue"/n for n in ("analysis.py","kinematics.py","lhe_reader.py","common.py")]
    return digest_obj({str(x.relative_to(ROOT)):sha(x) for x in files})
