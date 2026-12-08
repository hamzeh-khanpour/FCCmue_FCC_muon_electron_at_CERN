import sys, tempfile, unittest, json, tarfile, os
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'upstream/tests'))
from joint import *
from plot2d import stats,components,rebin,ratio_stats,matched_shapes,SLICES
from workflow2d import discover,collect,worker
from fccmue.analysis import analyze,hist_statistics,normalized
from fccmue.common import jobdir,write_json
from fccmue.workflow import analysis_dir
from test_core import write_toy

class JointTests(unittest.TestCase):
    def test_bins(self):
        e=np.array([-1,0,1]);self.assertEqual([idx(x,e) for x in [-1,0,1,None,-2,2]], [0,1,1,2,3,4])
    def test_projection_and_old_closure(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'toy.lhe.gz';j=next(x.copy() for x in grid() if x['energy']=='E1' and x['channel']=='CC' and x['pol']==80 and x['kappa3']==1);j['events']=100
            write_toy(p,100);old=analyze(p,j,.04,.001);a=analyze_joint(p,j,.04,.001,old)
            self.assertTrue(meta(a)['archived_1d_closure']);self.assertEqual(a['S0__O_Phi'][...,0].sum(),100)
            self.assertEqual(a['S0__abs_cosChi'][...,0].sum(),100)
            comp=components([a],'S0','cosChi',SLICES);y,mc,it,n,_=stats(comp)
            self.assertAlmostEqual(y.sum(),.04);self.assertAlmostEqual(it.sum(),.001)
            # Toy h axis perpendicular to lab reference; cosChi is zero up to rounding.
            self.assertAlmostEqual(y[:,19:21].sum(),.04)
            y,mc,it,n,_=stats(comp,'conditional');np.testing.assert_allclose(np.nansum(y,axis=1)[np.any(np.isfinite(y),axis=1)],1.);self.assertAlmostEqual(np.nansum(it),0.,places=12)
            old['total'][0]+=1
            with self.assertRaises(ValueError):analyze_joint(p,j,.04,.001,old)
    def test_covariance(self):
        a=np.array([[[20,20,20],[30,30,30]],[[10,10,10],[15,15,15]]],float);b=a.copy();b[...,1:]*=2;b[...,2]*=2
        comp=[(a,2.,.1,100,100.,100.),(b,1.,.04,100,200.,400.)]
        # Compare compact diagonal formula to dense upstream covariance.
        yy=np.zeros(4);C=np.zeros((4,4));I=C.copy()
        for z,s,e,n,W,Q in comp:
            y,mc,it=hist_statistics({'bins':z.reshape(-1,3)},[n,W,Q],s,e);yy+=y;C+=mc;I+=it
        for mode in ('rate','shape','conditional'):
            y,mc,it,_,_=stats(comp,mode)
            if mode=='rate':expect=yy;cm=C;ci=I
            elif mode=='shape':expect,cm=normalized(yy,C);_,ci=normalized(yy,I)
            else:
                expect=[];md=[];idt=[]
                for ix in ([0,1],[2,3]):
                    q,c=normalized(yy[ix],C[np.ix_(ix,ix)]);_,i=normalized(yy[ix],I[np.ix_(ix,ix)]);expect.extend(q);md.extend(np.diag(c));idt.extend(np.diag(i))
                cm=np.diag(md);ci=np.diag(idt)
            np.testing.assert_allclose(y.ravel(),expect,atol=1e-12);np.testing.assert_allclose(mc.ravel()**2,np.diag(cm),atol=1e-12);np.testing.assert_allclose(it.ravel()**2,np.diag(ci),atol=1e-12)
    def test_archive_worker_and_collector(self):
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);j=next(x.copy() for x in grid() if x['energy']=='E1' and x['channel']=='CC' and x['pol']==80 and x['kappa3']==1);j['events']=50
            lhe=t/'decayed_events.lhe.gz';write_toy(lhe,50);old=t/'analysis.json';write_json(old,analyze(lhe,j,.04,.001))
            result={'status':'PASS','job':j,'decayed':{'lhe_sha256':sha(lhe),'events':50},'stable':{'events':50},'physical_4b_sigma_fb':.04,'physical_4b_error_fb':.001}
            write_json(t/'result.json',result)
            with tarfile.open(t/'job_output.tar','w') as f:
                for name in ('result.json','decayed_events.lhe.gz'):f.add(t/name,arcname=name)
            entry={'job':j,'input':str(t/'job_output.tar'),'payload_sha256':sha(t/'job_output.tar'),'payload_bytes':(t/'job_output.tar').stat().st_size,'result':result,'old_input':str(old),'old_sha256':sha(old)}
            dest=t/'dest';m={'entries':[entry],'destination':str(dest),'joint_signature':signature(),'source_production_signature':production_signature()};write_json(t/'jobs.json',m)
            cwd=Path.cwd()
            try:
                os.chdir(t);self.assertEqual(worker(j['id'],1),0)
            finally:os.chdir(cwd)
            p=dest/j['id']/'1.0';p.mkdir(parents=True)
            for f in ('joint.npz','joint_receipt.json'):shutil.copy2(t/f,p/f)
            collect(t/'jobs.json',t/'out');self.assertTrue((t/'out/manifest.json').exists())
            (p/'joint.npz').write_bytes(b'bad')
            with self.assertRaises(ValueError):collect(t/'jobs.json',t/'bad')
    def test_mass_matching(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'toy.lhe.gz';j=next(x.copy() for x in grid() if x['energy']=='E1' and x['channel']=='CC');j['events']=80;write_toy(p,80)
            a=analyze_joint(p,j,.04,.001);x,y,f=matched_shapes([a],[a],'S0','O_Phi',np.arange(250,1001,5));np.testing.assert_allclose(x,y);self.assertAlmostEqual(f,1.)
if __name__=='__main__':unittest.main()
