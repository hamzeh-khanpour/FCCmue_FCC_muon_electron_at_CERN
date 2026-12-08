#!/usr/bin/env python3
"""Audit the four actual historical stable-HH LHE files (external archives).

No new collider events are generated. Archive paths are supplied explicitly.
"""
import argparse
import json
import shutil
import sys
import tarfile
import tempfile
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fccmue.common import write_json,sha,job_id,grid
from fccmue.generation import inspect_sample

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--archive-dir",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path)
    args=ap.parse_args()
    outcomes=[]
    for f in sorted(args.archive_dir.glob("smclosure_v1_1_*.tar.gz")):
        with tempfile.TemporaryDirectory() as temp,tarfile.open(f,"r:gz") as t:
            r=json.load(t.extractfile("result.json"))
            e=r["energy_id"];c=r["process_id"].split("_")[0]
            j=next(j for j in grid("full-pilot") if j["energy"]==e and j["channel"]==c).copy()
            j.update(events=r["n_events"],seed=r["seed"])
            path=Path(temp)/"stable.lhe.gz"
            with t.extractfile(r["lhe_file"]) as src,path.open("wb") as dst:
                shutil.copyfileobj(src,dst)
            if sha(path)!=r["lhe_sha256"]:
                raise ValueError("Archived LHE SHA mismatch")
            info=inspect_sample(path,j,header=True)
            outcomes.append({"archive":f.name,"job":j,"status":"PASS","validation":info})
            print(f.name,info["events"],info["sigma_fb"],"fb")
    if len(outcomes)!=4: raise ValueError("Expected four closure archives")
    write_json(args.out,{"scope":"Archived actual stable-HH LHE validation only; no generation/decays run",
                        "total_events":sum(x["validation"]["events"] for x in outcomes),
                        "samples":outcomes},exclusive=True)

if __name__=="__main__": main()
