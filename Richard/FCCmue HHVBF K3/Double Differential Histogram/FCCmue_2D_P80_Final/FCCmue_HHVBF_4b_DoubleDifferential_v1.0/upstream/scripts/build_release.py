#!/usr/bin/env python3
"""Create a release ZIP with internal inventory and checksums."""
import argparse
import csv
import json
import sys
import zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fccmue.common import ROOT,sha,write_json,load,analysis_signature
from fccmue.generation import production_signature

def included():
    return sorted(p for p in ROOT.rglob("*") if p.is_file() and
                  not any(x in p.parts for x in ("__pycache__","state","submissions","diagnostics",".git",".venv")) and not p.name.endswith((".pyc",".lhe",".lhe.gz",".pem",".key")))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--original-richard",type=Path)
    p.add_argument("--parent-release",type=Path)
    args=p.parse_args()
    old=load(ROOT/"manifests/source_manifest.json")
    source={
      "release_version":"1.1",
      "parent_release_sha256":sha(args.parent_release) if args.parent_release else old.get("parent_release_sha256"),
      "historical_cern_v1_0_production_signature":"20ae63a87a0ee4cc66a363704fbc2179ef07cacf05afc9876ceccebccdd831d5",
      "production_signature":production_signature(),"analysis_signature":analysis_signature(),
      "original_richard_archive_sha256":sha(args.original_richard) if args.original_richard else old.get("original_richard_archive_sha256"),
      "original_ufo_archive": "models/HHVBF_UFO_source.tar.gz",
      "original_ufo_sha256":sha(ROOT/"models/HHVBF_UFO_source.tar.gz"),
      "corrected_ufo_origin":"Richard.zip / FCCmue_HHVBF_ModelValidation_v1.zip / HHVBF_UFO_FCCmue",
      "runtime_and_run_cards_origin":"Richard.zip / FCCmue_HHVBF_Kappa3PolarizationScan_v1.zip / corrected param_card_SM.dat + reference run cards",
      "rate_grid_origin":"Richard.zip / FCCmue_HH_plot_and_logs_results / FCCmue_HHVBF_Kappa3PolarizationScan_v1 / reports and plots",
      "actual_lhe_validation_origin":"FCCmue_HHVBF_SMClosure_v1_1.zip / local_validation/results four verified historical archives",
      "bundled_files":{str(f.relative_to(ROOT)):sha(f) for d in ("models","cards","reference") for f in sorted((ROOT/d).rglob("*")) if f.is_file() and "__pycache__" not in f.parts}
    }
    write_json(ROOT/"manifests/source_manifest.json",source)
    inventory=ROOT/"FILE_INVENTORY.csv"; checks=ROOT/"SHA256SUMS"
    with inventory.open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["path","bytes","sha256"])
        for x in included():
            if x not in (inventory,checks):
                w.writerow([str(x.relative_to(ROOT)),x.stat().st_size,sha(x)])
        w.writerow(["FILE_INVENTORY.csv","","self-inventory"]);w.writerow(["SHA256SUMS","","checksum manifest"])
    checks.write_text("".join(sha(f)+"  "+str(f.relative_to(ROOT))+"\n" for f in included() if f!=checks))
    with zipfile.ZipFile(args.out,"x",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for f in included(): z.write(f,str(Path(ROOT.name)/f.relative_to(ROOT)))
    with zipfile.ZipFile(args.out) as z:
        if z.testzip(): raise RuntimeError("Bad ZIP CRC")
        print("ZIP entries:",len(z.namelist()))
    digest=sha(args.out)
    with Path(str(args.out)+".sha256").open("x") as f:f.write(digest+"  "+args.out.name+"\n")
    print("ZIP:",args.out,"bytes:",args.out.stat().st_size,"SHA256:",digest)

if __name__=="__main__":main()
