"""Local deterministic tests. Toy samples are for software validation only."""
import gzip
import json
import math
import tempfile
import unittest
import os
import subprocess
import tarfile
from unittest.mock import patch
from pathlib import Path
import numpy as np
from fccmue.common import ROOT,grid,cfg,jobdir,references,label_k,sha,write_json,analysis_signature,project_namespace,CHANNELS
from fccmue.generation import set_runtime_param,params,production_signature,inspect_sample,parent_closure,validate_matrix_header,validate_stable_matrix
from fccmue.kinematics import boost_to_rest,mass,truth_pairs,observables,reco_pairs,pair_indices,validate_topology
from fccmue.lhe_reader import LHE,Particle
from fccmue.analysis import analyze,hist_statistics,normalized,Histogram
from fccmue.export import rates,ratio
from fccmue.workflow import execute_worker,collect,render_submit,analysis_dir,package_output,active_match,require_gate
from fccmue import card_utils

def active(p,beta):
    return boost_to_rest(p,-np.asarray(beta))

def simple_event(rng,channel="CC",e=125,mu=2000,decayed=True):
    sqrt_s=2*math.sqrt(e*mu)
    mhh=400.; hE=mhh/2
    pH=math.sqrt(hE*hE-125**2)
    hs=[np.array([hE,pH,0.,0.]),np.array([hE,-pH,0.,0.])]
    reco_e=(sqrt_s-mhh)/2
    rec=[np.array([reco_e,0.,reco_e,0.]),np.array([reco_e,0.,-reco_e,0.])]
    beta=np.array([0,0,(e-mu)/(e+mu)])
    rs=[(11,-1,0,0,np.array([e,0.,0.,e]),0.),
        (-13,-1,0,0,np.array([mu,0.,0.,-mu]),0.)]
    for pdg,p in zip((12,-14) if channel=="CC" else (11,-13),rec):
        rs.append((pdg,1,1,2,active(p,beta),0.))
    for h in hs:
        rs.append((25,2 if decayed else 1,1,2,active(h,beta),125.))
    if decayed:
        for i,h in enumerate(hs,5):
            cost=rng.uniform(-1.,1.); phi=rng.uniform(0,2*math.pi)
            sin=math.sqrt(1-cost**2); p=math.sqrt((125/2)**2-4.7**2)
            v=p*np.array([sin*math.cos(phi),sin*math.sin(phi),cost])
            for pdg,sp in [(5,v),(-5,-v)]:
                daughter=active(np.r_[125/2,sp],h[1:]/h[0])
                rs.append((pdg,1,i,i,active(daughter,beta),4.7))
    return rs

def write_toy(path,n,channel="CC",e=125,mu=2000,decayed=True,seed=99):
    rng=np.random.default_rng(seed)
    with gzip.open(path,"wt") as f:
        f.write(f'<LesHouchesEvents version="3.0">\n<header>\n</header>\n<init>\n11 -13 {e} {mu} 0 0 0 0 -4 1\n0.00008 0.000001 0.00008 0\n</init>\n')
        for _ in range(n):
            rows=simple_event(rng,channel,e,mu,decayed)
            f.write(f"<event>\n{len(rows)} 0 0.00008 125.0 0.007 0.118\n")
            for pdg,status,a,b,p,m in rows:
                x,y,z=p[1:]
                f.write(f"{pdg} {status} {a} {b} 0 0 {x:.12e} {y:.12e} {z:.12e} {p[0]:.12e} {m:.12e} 0 9\n")
            f.write("</event>\n")
        f.write("</LesHouchesEvents>\n")

class GridTests(unittest.TestCase):
    def test_grid(self):
        rows=grid()
        self.assertEqual(len(rows),552)
        self.assertEqual(sum(x["events"] for x in rows),55200000)
        self.assertEqual(len({s for j in rows+grid("supplementary")+grid("pilot-sm")+grid("pilot-bsm")+grid("direct-pilot") for s in (j["seed"],j["decay_seed"])}),2*(552+96+4+4+2))
        self.assertEqual(set(references()),{x["id"] for x in rows})
        self.assertTrue(all(j in rows for j in grid("full-pilot")))
        self.assertNotEqual(label_k(-0.1),label_k(0.1))
    def test_cards(self):
        for e in ("E1","E2"):
            for c in ("CC","NC"):
                with tempfile.TemporaryDirectory() as t:
                    p=Path(t)/"run.dat"; p.write_bytes((ROOT/"cards"/f"{e}_{c}_HH_run_card.dat").read_bytes())
                    j=next(j for j in grid() if j["energy"]==e and j["channel"]==c and j["pol"]==80)
                    card_utils.configure(p,j["electron_GeV"],j["muplus_GeV"],j["pol"],100000,j["seed"])
                    r=card_utils.parse(p.read_text())
                    self.assertEqual(float(r["polbeam2"]),80)
                    self.assertEqual(float(r["polbeam1"]),0)
        for j in grid():
            p=params(set_runtime_param(j["kappa3"]))
            self.assertEqual((p["new",1],p["new",2],p["new",3]),(1.,1.,j["kappa3"]))

class PhysicsTests(unittest.TestCase):
    def test_boost(self):
        p=np.array([10.,3.,4.,5.]); b=p[1:]/p[0]
        q=boost_to_rest(p,b)
        np.testing.assert_allclose(q,[math.sqrt(50),0,0,0],atol=1e-11)
        self.assertAlmostEqual(mass(p),mass(q))
    def test_lhe_ancestry_angles(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"test.lhe.gz";write_toy(p,30)
            with LHE(p) as f:
                self.assertEqual(f.beams,(11,-13))
                count=0
                for ev in f.events():
                    validate_topology(ev,"CC",True)
                    pairs=truth_pairs(ev)
                    o=observables(pairs)
                    self.assertAlmostEqual(o["mHH"],400.,places=6)
                    self.assertAlmostEqual(o["O_Phi"],math.sin(o["alpha12"])*math.sin(o["alpha34"])*o["cosPhi"],places=10)
                    self.assertAlmostEqual(o["O_Theta"],math.sin(o["alpha12"])*o["cosTheta"],places=10)
                    self.assertEqual(pair_indices(pairs),pair_indices(reco_pairs([x for q in pairs for x in q])[0]))
                    count+=1
                self.assertEqual(count,30)
    def test_truncated_lhe(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"bad.lhe.gz"
            with gzip.open(p,"wt") as f:f.write("<LesHouchesEvents>\n<init>\n11 -13 125 2000 0 0 0 0 -4 1\n0.1 0.01 0.1 0\n</init>\n<event>\n")
            with self.assertRaises(ValueError):
                with LHE(p) as f:list(f.events())
    def test_degenerate_normals_and_flight(self):
        energy=62.5;p=math.sqrt(energy**2-4.7**2)
        def particle(i,pdg,v):
            return Particle(i,pdg,1,(0,0),np.r_[energy,v],4.7)
        pairs=[(particle(1,5,[p,0,0]),particle(2,-5,[-p,0,0])),
               (particle(3,5,[0,p,0]),particle(4,-5,[0,-p,0]))]
        o=observables(pairs)
        self.assertAlmostEqual(o["O_Phi"],0.)
        self.assertIsNone(o["cosPhi"])
        self.assertIsNone(o["O_Theta"])
        self.assertIsNone(o["cosTheta"])
    def test_charge_sign_and_invalid_ancestry(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"test.lhe.gz";write_toy(p,1)
            with LHE(p) as f:ev=list(f.events())[0]
            pairs=truth_pairs(ev)
            o=observables(pairs)
            reversed_o=observables([pairs[0][::-1],pairs[1]])
            self.assertAlmostEqual(o["O_Phi"],-reversed_o["O_Phi"])
            self.assertAlmostEqual(o["O_Theta"],-reversed_o["O_Theta"])
            pairs[0][0].mothers=(1,2)
            with self.assertRaises(ValueError):truth_pairs(ev)
    def test_histogram_covariance(self):
        h=Histogram([-1,1,2])
        for x in [-.5]*25+[.5]*50+[None]*25:h.fill(x,1.)
        y,mc,it=hist_statistics(h.result(),[100,100.,100.],10.,.1)
        np.testing.assert_allclose(y,[2.5,5.])
        self.assertLess(mc[0,1],0)
        f,c=normalized(y,mc)
        self.assertAlmostEqual(f.sum(),1.)
        np.testing.assert_allclose(c.sum(axis=0),0,atol=1e-12)
        r,c=ratio(y,y,mc,mc,same=True)
        np.testing.assert_allclose(r,1.)
        np.testing.assert_allclose(c,0.)

class WorkflowTests(unittest.TestCase):
    def test_analysis_end_to_end(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"dec.lhe.gz";s=Path(t)/"st.lhe.gz"
            job=grid("pilot-sm")[0].copy();job["events"]=1200
            write_toy(p,1200);write_toy(s,1200,decayed=False)
            self.assertEqual(inspect_sample(s,job)["events"],1200)
            self.assertEqual(inspect_sample(p,job,True)["events"],1200)
            self.assertLess(parent_closure(s,p,job),1e-7)
            r=analyze(p,job,.028,.0001)
            self.assertTrue(r["scalar_azimuth"]["pass"])
            self.assertEqual(r["cutflow"]["S0"]["mass"][0],1200)
            self.assertEqual(r["pairing"]["correct"],1200)
            h=rates([r,r],"S0","cosPhi")
            self.assertAlmostEqual(h["y"].sum(),.056)
            self.assertAlmostEqual(h["shape"].sum(),1)
            self.assertAlmostEqual(h["mc"].sum(),0,places=10)
    def test_submit_syntax(self):
        with tempfile.TemporaryDirectory() as t:
            j=grid("pilot-sm")[0]
            m={"tag":"test","analysis_signature":"x","entries":[{"job":j,"input":"/eos/user/h/hakhanpo/templates/CC.tar.gz"}]}
            text=render_submit(t,m,"/eos/user/h/hakhanpo/test","production")
            self.assertIn("root://eosuser.cern.ch//eos/user",text)
            self.assertIn("transfer_output_files = receipt.json,job_output.tar",text)
            self.assertIn("output_destination = $(destination)/test.$(ClusterId).$(ProcId)/",text)
            self.assertIn("MY.XRDCP_CREATE_DIR = True",text)
            self.assertIn("+FCCmueProject",text)
    def test_release_isolation(self):
        j=grid("pilot-sm")[0];eos=cfg("cern_paths")["eos"]
        ad={"FCCmueJobId":j["id"],"FCCmueCampaign":j["campaign"],"FCCmueKind":"production"}
        self.assertFalse(active_match([ad],j,"production",eos))
        ad["FCCmueProject"]=project_namespace(eos)
        self.assertTrue(active_match([ad],j,"production",eos))
        self.assertFalse(active_match([ad],j,"production",eos+"_other"))
        with self.assertRaises(ValueError):project_namespace(eos.removesuffix("_1"))
    def test_gate_namespace_and_signature(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);eos=root/"eos"
            with patch("fccmue.workflow.ROOT",root):
                with self.assertRaises(ValueError):require_gate(eos)
                gate={"project_namespace":project_namespace(eos),"production_signature":production_signature(),"analysis_signature":analysis_signature()}
                write_json(root/"state/production_gate.json",gate)
                require_gate(eos)
                with self.assertRaises(ValueError):require_gate(root/"other")
                gate["production_signature"]="stale"
                write_json(root/"state/production_gate.json",gate)
                with self.assertRaises(ValueError):require_gate(eos)
    def test_worker_environment(self):
        # Exercise the actual wrappers, with a tiny stand-in CLI (no physics or Condor).
        for name,args in (("worker.sh",["production","id","input"]),("plot_worker.sh",[])):
            with tempfile.TemporaryDirectory() as t:
                tmp=Path(t);src=tmp/"source";src.mkdir()
                write_json(src/"config/cern_paths.json",{"worker_python":cfg("cern_paths")["worker_python"],"worker_setup":""})
                (src/"run.py").write_text("import os,sys,json\nprint(json.dumps({k:os.environ.get(k) for k in ['PYTHONNOUSERSITE','PYTHONDONTWRITEBYTECODE','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','PYTHONPATH']}))\n")
                with tarfile.open(tmp/"worker_bundle.tar.gz","w:gz") as archive:
                    archive.add(src/"config",arcname="config");archive.add(src/"run.py",arcname="run.py")
                script=ROOT/"condor"/name
                subprocess.run(["bash","-n",str(script)],check=True)
                env=dict(os.environ,PYTHONPATH="/unwanted/user/path",PYTHONNOUSERSITE="0",OMP_NUM_THREADS="9")
                p=subprocess.run(["bash",str(script),*args],cwd=tmp,env=env,check=True,capture_output=True,text=True)
                observed=json.loads(p.stdout.splitlines()[-1])
                for k in ("PYTHONNOUSERSITE","PYTHONDONTWRITEBYTECODE","OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):
                    self.assertEqual(observed[k],"1")
                self.assertEqual(observed["PYTHONPATH"],str(tmp/"worker_pkg"))
    def test_mg5_matrix_header(self):
        order="C2V<=1 C3<=1 CV<=2 QCD=0 QED<=4"
        for channel in CHANNELS:
            h=CHANNELS[channel]+" "+order
            for tail in (""," @1"," @2"):
                validate_matrix_header(h+tail,channel)
                validate_stable_matrix("C     Process: "+h+tail+"\n      PARAMETER (NGRAPHS=4)\n",channel)
            for bad in (h+" @bad",h.replace("C3<=1","C3<=2"),h+" QCD=0",h+" @1 @2",h.replace("QCD=0","QCD=1")):
                with self.assertRaises(ValueError):validate_matrix_header(bad,channel)
            with self.assertRaises(ValueError):validate_stable_matrix("C     Process: "+h+"\n      PARAMETER (NGRAPHS=5)\n",channel)
    def test_simulated_transfer_collect_export_plot(self):
        """Only synthetic local fixtures, never a claim of CERN output."""
        from fccmue.export import export
        from fccmue.plotting import plot_all
        with tempfile.TemporaryDirectory() as t:
            tmp=Path(t);eos=tmp/"mock_eos";j=grid("pilot-sm")[0]
            prod=jobdir(eos,j)/"attempts"/"fixture.1.0";prod.mkdir(parents=True)
            source=tmp/"synthetic";source.mkdir()
            write_toy(source/"stable_events.lhe.gz",j["events"],decayed=False)
            write_toy(source/"decayed_events.lhe.gz",j["events"])
            st=inspect_sample(source/"stable_events.lhe.gz",j)
            dt=inspect_sample(source/"decayed_events.lhe.gz",j,True)
            result={"status":"PASS","job":j,"stable":st,"decayed":dt,
                    "physical_4b_sigma_fb":st["sigma_fb"]*.582**2,
                    "physical_4b_error_fb":st["error_fb"]*.582**2,
                    "fixture":"synthetic testing only"}
            write_json(source/"result.json",result)
            payload=prod/"job_output.tar";package_output(source,payload,True)
            digest=sha(payload)
            write_json(prod/"receipt.json",{"status":"PASS","job":j,"kind":"production",
                       "project_namespace":project_namespace(eos),
                       "production_signature":production_signature(),"payload_sha256":digest,
                       "payload_bytes":payload.stat().st_size,"result":result})
            worker=tmp/"worker";worker.mkdir()
            manifest={"entries":[{"job":j,"payload_sha256":digest}],"tag":"fixture",
                      "project_namespace":project_namespace(eos),
                      "production_signature":production_signature(),"analysis_signature":analysis_signature()}
            write_json(worker/"jobs.json",manifest)
            old=Path.cwd()
            try:
                os.chdir(worker)
                self.assertEqual(execute_worker("analysis",j["id"],worker/"jobs.json",payload=payload),0)
            finally:
                os.chdir(old)
            ad=analysis_dir(eos,j)/"attempts"/"fixture.2.0";ad.mkdir(parents=True)
            for name in ("receipt.json","analysis.json"):
                (ad/name).write_bytes((worker/name).read_bytes())
            with patch("fccmue.workflow.ROOT",tmp):
                p=collect(eos,"pilot-sm","production",deep=True,save=False)
                a=collect(eos,"pilot-sm","analysis",deep=True,save=False)
                self.assertEqual((p["validated"],a["validated"]),(1,1))
                out=tmp/"results"
                export(eos,"pilot-sm",out,allow_partial=True,covariance=True)
                self.assertTrue((out/"histograms/E1/CC/S0/O_Phi.csv").exists())
                plots=tmp/"plots"
                from matplotlib.axes import Axes
                set_ticks=Axes.set_yticks
                def legacy_set_ticks(ax,ticks,**kwargs):
                    return set_ticks(ax,ticks,**kwargs)
                with patch.object(Axes,"set_yticks",legacy_set_ticks):
                    plot_all(out,plots,observables=["O_Phi"],selections=["S0"],channels=["CC"],energies=["E1"])
                self.assertTrue((plots/"E1/CC/S0/O_Phi/all_couplings_polarizations.pdf").exists())
                from fccmue.plot_batch import pack_zip,plot_worker
                pw=tmp/"plotworker";pw.mkdir()
                pack_zip(pw/"plot_input.zip",[out/"manifest.json",out/"cutflows.csv"]+
                         sorted((out/"histograms").glob("*/*/*/*.csv")),out)
                write_json(pw/"plot_job.json",{"tag":"fixtureplot","input_sha256":sha(pw/"plot_input.zip"),
                           "project_namespace":project_namespace(eos),
                           "mode":"focused","filters":{"observables":["O_Phi"],"selections":["S0"],"channels":["CC"],"energies":["E1"]}})
                try:
                    os.chdir(pw)
                    self.assertEqual(plot_worker(),0)
                    self.assertTrue((pw/"plots.zip").is_file())
                finally:
                    os.chdir(old)
                # Corrupt transfer: must not be accepted with a stale cached hash.
                with payload.open("ab") as f:f.write(b"corrupt")
                self.assertEqual(collect(eos,"pilot-sm",deep=True,save=False)["validated"],0)

if __name__=="__main__":
    unittest.main()
