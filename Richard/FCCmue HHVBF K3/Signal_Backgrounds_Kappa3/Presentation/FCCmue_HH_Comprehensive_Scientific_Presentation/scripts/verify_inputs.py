import json, io, re, hashlib, tarfile, zipfile, shutil, pathlib, sys, collections
import numpy as np
import pandas as pd
P=pathlib.Path
root=P(sys.argv[1]) if len(sys.argv)>1 else P('/mnt/data'); out=P(sys.argv[2]) if len(sys.argv)>2 else root/'FCCmue_HH_Comprehensive_Scientific_Presentation_P0_E1_AGH_v1.0'; out.mkdir(exist_ok=True)
for n in ['figures/gallery','figures/panels','figures/studies','diagrams/tikz','diagrams/pdf','sections','tables','numerical_data','scripts','interactive','validation','references']: (out/n).mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def shaf(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
inputs={}
for name in ['FCCmue_P0_Interactive_Scientific_Preview.zip','FCCmue_Presentation_MEGA_PROMPT_v1.0.zip','sm_71003c13ee9a4ab8851d0b52d340adcd.tar.gz','FCCmue_HH_PartonLevel_Baseline_Analysis_v1.2.1.zip','FCCmue_CC_HH_SM_Comprehensive_Physics_Review_v2.0.zip']:
 p=root/name; expected=(root/(name+'.sha256')).read_text().split()[0]; h=shaf(p); assert h==expected,name;inputs[name]=h
 if p.suffix=='.zip':
  with zipfile.ZipFile(p) as z: assert z.testzip() is None
print('input SHA verified',flush=True)
prev=root/'FCCmue_P0_Interactive_Scientific_Preview';html=(prev/'index.html').read_text();d=json.loads(re.search(r'<script type="application/json" id="payload">(.*?)</script>',html,re.S)[1]);frames=json.loads((prev/'scientific_preview_frames.json').read_text());graphs=json.loads((prev/'diagrams.json').read_text());assert len(frames)==60 and len(graphs)==26
with zipfile.ZipFile(root/'FCCmue_P0_Interactive_Scientific_Preview.zip') as z:
 for n in ['index.html','diagrams.json','scientific_preview_frames.json']:
  path=next(k for k in z.namelist() if k.endswith('/'+n));assert z.read(path)==(prev/n).read_bytes()
with zipfile.ZipFile(root/'FCCmue_Presentation_MEGA_PROMPT_v1.0.zip') as z:
 for n in ['beamerthemeAGH.sty','beamercolorthemeAGH.sty','Thank_You_2.jpg','Physics_I_Chap09_Tutorial_Slides_Final.tex']:
  k=next(k for k in z.namelist() if k.endswith('/'+n));b=z.read(k);assert b==(root/n).read_bytes();(out/(n if not n.endswith('Final.tex') else 'references/'+n)).write_bytes(b)
archive=root/'sm_71003c13ee9a4ab8851d0b52d340adcd.tar.gz'; prefix='sm_71003c13ee9a4ab8851d0b52d340adcd/'
raw={}; hashes={}; mans={}
with tarfile.open(archive,'r|gz') as t:
 for f in t:
  q=pathlib.PurePosixPath(f.name);assert not q.is_absolute() and '..' not in q.parts and not f.issym() and not f.islnk()
  if f.isdir():continue
  assert f.isfile() and f.name not in hashes
  b=t.extractfile(f).read();hashes[f.name]=sha(b)
  if f.name.endswith('figure_manifest.json'):mans[f.name]=json.loads(b)
  if '/figures/' not in f.name and not f.name.endswith('_P080_k1.npz'):raw[f.name]=b
em=json.loads(raw[prefix+'EXPORT_MANIFEST.json']);cm=json.loads(raw[prefix+'COMPLETE.json']); assert all(hashes[k]==v for k,v in em['files'].items());assert all(hashes[prefix+k]==v for k,v in cm['files'].items());assert hashes[prefix+'COMPLETE.json']==em['source_complete_sha256'];nfig=0
for k,m in mans.items():
 for k2,v in m['files'].items():assert hashes[k.rsplit('/',1)[0]+'/'+k2]==v;nfig+=1
meta=json.loads(raw[prefix+'metadata.json']);cat=meta['catalogue'];assert not meta['synthetic_fixture'];ids=['SIG','A01','A02','A05','A06','A07','A08'];groups=[s+'_P000_k1' for s in ids]
assert sum(meta['rates'][g]['events'] for g in groups)==7000000;assert len({x['id'] for g in groups for x in meta['inputs'][g]})==70
checked=0;maxabs=0.;maxclosure=0.;occupied=0;sparse=0
for g,s in zip(groups,ids):
 f=np.load(io.BytesIO(raw[prefix+g+'.npz']),allow_pickle=False)
 for section in ['data','slices']:
  for k,o in d[section].items():
   spec=cat[k.split('_',1)[1] if section=='slices' else k];axes=[np.asarray(a) for a in spec['axes']];assert o['axes']==spec['axes'];base='PL00/'+k;shape=tuple(len(a)-1 for a in axes);rec=o['groups'][s];v=f[base+'__value'];cnt=f[base+'__count'];ne=f[base+'__neff'];vm=f[base+'__mc'];vi=f[base+'__integration'];total=v.sum();assert np.isclose(total,rec['total'],rtol=1e-12,atol=1e-14)
   if section=='data':
    exp=meta['rates'][g]['sigma_fb']*spec.get('multiplicity',1);maxclosure=max(maxclosure,abs(total-exp));assert np.isclose(total,exp,rtol=1e-9,atol=1e-12)
   if len(shape)==1:
    n=shape[0];C=f[base+'__cov_mc'][:n,:n]+f[base+'__cov_integration'][:n,:n];v=v[:n];cnt=cnt[:n];ne=ne[:n];var=np.diag(C);ac=C.sum(axis=1);av=C.sum();w=np.diff(axes[0]);
   else:
    n,m=shape;full=(n+3,m+3);v=v.reshape(full)[:n,:m];cnt=cnt.reshape(full)[:n,:m];ne=ne.reshape(full)[:n,:m];var=(vm+vi).reshape(full)[:n,:m];ac=f[base+'__area_cov'].reshape(full)[:n,:m];av=float(f[base+'__area_var']);w=np.outer(np.diff(axes[0]),np.diff(axes[1]));
   S=v.sum();nv=var/S**2+v*v*av/S**4-2*v*ac/S**3 if S>0 else np.zeros_like(v);assert nv.min()>=-1e-12
   for key,a in [('v',v),('count',cnt),('neff',ne),('absErr',np.sqrt(np.maximum(var,0))/w),('normErr',np.sqrt(np.maximum(nv,0))/w)]:
    b=np.asarray(rec[key]);a=a.ravel();assert a.shape==b.shape and np.allclose(a,b,rtol=2e-10,atol=2e-12),(g,k,key,np.max(abs(a-b)));maxabs=max(maxabs,float(np.max(abs(a-b))))
   assert np.isclose(S,rec['inrange'],rtol=1e-12,atol=1e-14);checked+=1
   if section=='data':occupied+=int((v>0).sum());sparse+=int(((v>0)&(ne<25)).sum())
print('arrays verified',checked,flush=True)
for file,section in [('cross_sections.csv','rates'),('cutflow.csv','cutflow'),('candidate_cut_scan.csv','scan')]:
 df=pd.read_csv(io.BytesIO(raw[prefix+file]));df=df[df.group.isin(groups)];keys=['group']+(['selection'] if section!='rates' else []);df=df.set_index(keys)
 for r in d[section]:
  idx=r['group'] if section=='rates' else (r['group'],r['selection']);row=df.loc[idx]
  for k,v in r.items():
   if k not in row:continue
   if isinstance(v,(int,float)) and not isinstance(v,bool):assert np.isclose(v,row[k],rtol=1e-10,atol=2e-14),(file,idx,k)
 pd.DataFrame(d[section]).to_csv(out/'tables'/('p0_'+file),index=False)
with zipfile.ZipFile(root/'FCCmue_HH_PartonLevel_Baseline_Analysis_v1.2.1.zip') as z:
 k=next(k for k in z.namelist() if k.endswith('reference/signal/reference/scan_points.csv'));hist=pd.read_csv(io.BytesIO(z.read(k)));hist=hist[(hist.energy_id=='E1')&(hist.process_id=='CC_HH')&(hist.polarization_percent==0)].sort_values('kappa3');hp=pd.DataFrame(d['historical']).sort_values('kappa3');assert len(hist)==23;assert np.allclose(hist[['kappa3','sigma_fb','sigma_mc_err_fb']],hp[['kappa3','sigma_fb','sigma_mc_err_fb']],rtol=1e-13)
 x=hist.kappa3.to_numpy();y=hist.sigma_fb.to_numpy();err=hist.sigma_mc_err_fb.to_numpy();X=np.stack([x**0,x,x*x],axis=1);cov=np.linalg.inv((X/err[:,None]).T@(X/err[:,None]));fit=cov@((X/err[:,None]).T@(y/err));assert np.allclose(fit,d['fit']['coefficients_fb'],rtol=1e-11);assert np.allclose(cov,d['fit']['covariance_fb2'],rtol=1e-10)
 hist.to_csv(out/'tables/historical_scan_p0.csv',index=False)
nested={};bcards={}
with zipfile.ZipFile(root/'Bkgs zip.zip') as z:
 for n in z.namelist():
  if n.endswith('.zip'):
   b=z.read(n);h=sha(b);assert h==z.read(n+'.sha256').decode().split()[0];nested[P(n).name]=h
   with zipfile.ZipFile(io.BytesIO(b)) as zz:
    for k in zz.namelist():
     if re.search(r'/cards/(A\d\d|N\d\d|N?V\d\d)\.mg5$',k):bcards[P(k).stem]=zz.read(k).decode()
assert bcards==d['cards']
(out/'numerical_data/p0_payload.json').write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False));(out/'numerical_data/diagrams.json').write_text(json.dumps(graphs,ensure_ascii=False,indent=2));(out/'numerical_data/scientific_preview_frames.json').write_text(json.dumps(frames,ensure_ascii=False,indent=2));shutil.copy2(prev/'index.html',out/'interactive/index.html');shutil.copy2(prev/'Gate_A_B_validation.json',out/'references/Gate_A_B_previous.json');shutil.copy2(root/'Pasted text(20261213-181830).txt',out/'references/PRODUCTION_REQUIREMENTS.txt')
(out/'numerical_data/source_metadata.json').write_bytes(raw[prefix+'metadata.json']);(out/'numerical_data/source_COMPLETE.json').write_bytes(raw[prefix+'COMPLETE.json']);(out/'numerical_data/source_EXPORT_MANIFEST.json').write_bytes(raw[prefix+'EXPORT_MANIFEST.json']);(out/'tables/process_cards.json').write_text(json.dumps(bcards,indent=2))
report={'inputs_sha256':inputs,'nested_background_sha256':nested,'archive_files':len(hashes),'export_checks':len(em['files']),'collection_checks':len(cm['files']),'figure_manifest_checks':nfig,'p0_events':7000000,'p0_chunks':70,'inclusive_templates':784,'mass_slice_templates':441,'total_histograms_compared':checked,'max_absolute_preview_array_difference':maxabs,'max_inclusive_integral_difference_fb':maxclosure,'occupied_bin_instances':occupied,'sparse_occupied_bins_neff_lt25':sparse,'historical_fit_recomputed':True,'p0_candidate_rows':len(d['scan']),'p0_baseline_rows':len(d['cutflow']),'background_cards_checked':len(bcards),'theme_assets_byte_identical':True,'notes':'Numerical source comparison, not fresh generator-level validation. Raw events, effective native background cards and NC production results unavailable.'}
(out/'validation/input_verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
