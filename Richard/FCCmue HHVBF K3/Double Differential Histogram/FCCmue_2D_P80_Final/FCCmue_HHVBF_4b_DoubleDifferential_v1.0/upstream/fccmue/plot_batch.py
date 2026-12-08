"""Optional CERN batch plotting: only exported numerical CSVs, no raw LHE."""
import json
import shutil
import sys
import traceback
import zipfile
from pathlib import Path
from .common import ROOT,cfg,sha,write_json,load,xurl,valid_tag,project_namespace
from .workflow import worker_bundle

def pack_zip(dest,files,root):
    with zipfile.ZipFile(dest,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for f in files: z.write(f,str(f.relative_to(root)))

def unpack_zip(src,dest):
    with zipfile.ZipFile(src) as z:
        names=set()
        for info in z.infolist():
            p=Path(info.filename)
            if p.is_absolute() or ".." in p.parts or info.filename in names or "\\" in info.filename:
                raise ValueError("Unsafe/duplicate ZIP member")
            names.add(info.filename)
        z.extractall(dest)

def prepare_plot_batch(eos,data,tag,mode,filters):
    valid_tag(tag);eos=Path(eos);data=Path(data)
    if not (data/"manifest.json").is_file(): raise ValueError("Missing numerical export manifest")
    namespace=project_namespace(eos)
    if load(data/"manifest.json").get("project_namespace")!=namespace: raise ValueError("Plot input project mismatch")
    if not list((data/"histograms").glob("*/*/*/*.csv")):raise ValueError("Missing histogram CSVs")
    sd=ROOT/"submissions"/tag
    inp=eos/"plot_inputs"/tag
    if sd.exists() or inp.exists():raise ValueError("Plot tag already exists")
    sd.mkdir(parents=True);(sd/"logs").mkdir()
    inp.mkdir(parents=True)
    files=[data/"manifest.json",data/"cutflows.csv"]+sorted((data/"histograms").glob("*/*/*/*.csv"))
    archive=inp/"plot_input.zip"
    pack_zip(archive,files,data)
    m={"tag":tag,"project_namespace":namespace,"input_sha256":sha(archive),"mode":mode,"filters":filters}
    write_json(sd/"plot_job.json",m,exclusive=True)
    worker_bundle(sd/"worker_bundle.tar.gz")
    r=cfg("cern_paths")["plotting"]
    text="\n".join([
      "universe = vanilla",f"executable = {ROOT/'condor/plot_worker.sh'}",f"initialdir = {sd}",
      "should_transfer_files = YES","when_to_transfer_output = ON_EXIT",
      f"transfer_input_files = {sd/'worker_bundle.tar.gz'},{sd/'plot_job.json'},{xurl(archive)}",
      "transfer_output_files = receipt.json,plots.zip",
      f"output_destination = {xurl(eos/'plot_batches'/tag)}/$(ClusterId).$(ProcId)/",
      "MY.XRDCP_CREATE_DIR = True",f'+FCCmueProject = "{namespace}"','+FCCmueKind = "plotting"',"log = logs/plot.$(ClusterId).$(ProcId).log",
      "output = logs/plot.$(ClusterId).$(ProcId).out","error = logs/plot.$(ClusterId).$(ProcId).err",
      f"request_cpus = {r['cpus']}",f"request_memory = {r['memory']}",f"request_disk = {r['disk']}",
      f'+JobFlavour = "{r["flavour"]}"',"queue 1",""])
    (sd/"jobs.sub").write_text(text)
    print(sd/"jobs.sub","(not submitted)")

def plot_worker():
    from .plotting import plot_all
    m=load("plot_job.json")
    try:
        if sha("plot_input.zip")!=m["input_sha256"]:raise ValueError("Plot input digest mismatch")
        dest=Path("plot_input");dest.mkdir()
        unpack_zip("plot_input.zip",dest)
        if load(dest/"manifest.json").get("project_namespace")!=m["project_namespace"]:raise ValueError("Plot input namespace mismatch")
        out=Path("plot_outputs")
        plot_all(dest,out,mode=m["mode"],**m["filters"])
        pack_zip("plots.zip",sorted(p for p in out.rglob("*") if p.is_file()),out)
        write_json("receipt.json",{"status":"PASS","tag":m["tag"],"project_namespace":m["project_namespace"],"input_sha256":m["input_sha256"],
                                  "plots_sha256":sha("plots.zip"),"pdf_count":len(list(out.rglob("*.pdf")))})
        return 0
    except Exception as e:
        traceback.print_exc()
        if not Path("plots.zip").exists():
            with zipfile.ZipFile("plots.zip","x") as z:z.writestr("FAILURE.txt",str(e))
        write_json("receipt.json",{"status":"FAIL","tag":m["tag"],"error":str(e)})
        return 1

def collect_plots(eos,tag,out):
    valid_tag(tag);eos=Path(eos);out=Path(out)
    m=load(ROOT/"submissions"/tag/"plot_job.json")
    if m.get("project_namespace")!=project_namespace(eos):raise ValueError("Plot batch project mismatch")
    valid=[]
    for f in sorted((eos/"plot_batches"/tag).glob("*/receipt.json")):
        r=load(f);z=f.parent/"plots.zip"
        if r.get("status")=="PASS" and r.get("project_namespace")==m["project_namespace"] and r.get("tag")==tag and r.get("input_sha256")==m["input_sha256"] and z.is_file() and sha(z)==r.get("plots_sha256"):
            valid.append((z,r))
    if len(valid)!=1:
        raise ValueError(f"Expected one validated plot batch; found {len(valid)}")
    out.mkdir(parents=True,exist_ok=False)
    unpack_zip(valid[0][0],out)
    if len(list(out.rglob("*.pdf")))!=valid[0][1]["pdf_count"]:
        raise ValueError("Plot count mismatch")
    write_json(out/"plot_receipt.json",valid[0][1])
    print(out,valid[0][1]["pdf_count"],"PDF figures")
