"""Analysis-only joint histograms. Original v1.1 source remains byte-identical."""
import sys, math, json, shutil, tarfile, tempfile
from pathlib import Path
from bisect import bisect_right
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'upstream'))
from fccmue.common import cfg, sha, analysis_signature, digest_obj, project_namespace, grid
from fccmue.generation import production_signature
from fccmue.analysis import Moment, Histogram
from fccmue.lhe_reader import LHE
from fccmue.kinematics import (truth_pairs,reco_pairs,observables,cuts,pair_indices,
                              validate_topology,boost_to_rest,unit,dot)
PRIMARY=('O_Phi','O_Theta','cosTheta','cosChi')
OBS=PRIMARY+('cosPhi',)+tuple('abs_'+x for x in PRIMARY+('cosPhi',))
SELS=tuple(cfg('cuts'))
FINE=np.unique(np.r_[np.arange(240.,2000.1,5.),np.linspace(240,2000,45)])
OLD=np.linspace(240,2000,45)
STAGES=('enter','pt','eta','dr','mass')

def signature():
    return digest_obj({'upstream':analysis_signature(),**{x:sha(ROOT/x) for x in ('joint.py','workflow2d.py','plot2d.py')}})

def edges(obs):
    return np.linspace(0,1,21) if obs.startswith('abs_') else np.linspace(-1,1,41)

def idx(v,e):
    """Regular bins then undefined, underflow, overflow. Last edge inclusive."""
    n=len(e)-1
    if v is None or not math.isfinite(v): return n
    if v<e[0]: return n+1
    if v>e[-1]: return n+2
    return min(bisect_right(e,v)-1,n-1)

def angles(pairs):
    o=observables(pairs)
    p=pairs[0][0].p+pairs[0][1].p
    t=p+pairs[1][0].p+pairs[1][1].p
    k=unit(boost_to_rest(p,t[1:]/t[0])[1:])
    o['cosChi']=dot(k,unit(t[1:]))
    o['abs_cosChi']=abs(o['cosChi']) if o['cosChi'] is not None else None
    return o

def analyze_joint(path,job,sigma,error,old=None):
    if not (math.isfinite(sigma) and sigma>0 and math.isfinite(error) and error>=0):
        raise ValueError('Invalid physical 4b normalization')
    specs=cfg('binning'); selections=cfg('cuts')
    hist={(s,o):np.zeros((len(FINE)+2,len(edges(o))+2,3)) for s in SELS for o in OBS}
    one={s:{k:Histogram(b) for k,b in specs.items()} for s in SELS}
    flow={s:{k:Moment() for k in STAGES} for s in SELS}
    total=Moment(); correct=ambiguous=0
    ed={o:edges(o) for o in OBS}
    with LHE(path) as f:
        if f.beams!=(11,-13) or tuple(f.energies)!=(job['electron_GeV'],job['muplus_GeV']):
            raise ValueError('LHE beam mismatch')
        for ev in f.events():
            w=ev.weight
            if not math.isfinite(w) or w<=0: raise ValueError('Nonpositive LO weight')
            total.add(w); v=(1.,w,w*w)
            validate_topology(ev,job['channel'],True)
            truth=truth_pairs(ev)
            reco,tie=reco_pairs([x for pair in truth for x in pair],cfg('physics')['mh_GeV'])
            correct+=pair_indices(truth)==pair_indices(reco); ambiguous+=tie
            cache={}
            for s,sel in selections.items():
                mode=sel['pairing']; pairs=truth if mode=='truth' else reco
                flow[s]['enter'].add(w)
                checks=cuts(pairs,sel)
                for stage in STAGES[1:]:
                    if not checks[stage]: break
                    flow[s][stage].add(w)
                else:
                    if mode not in cache: cache[mode]=angles(pairs)
                    o=cache[mode]; mi=idx(o['mHH'],FINE)
                    for k in specs: one[s][k].fill(o[k],w)
                    for k in OBS: hist[s,k][mi,idx(o[k],ed[k])]+=v
    if total.n!=job['events']: raise ValueError('Incorrect event count')
    one={s:{k:h.result() for k,h in d.items()} for s,d in one.items()}
    flow={s:{k:m.result() for k,m in d.items()} for s,d in flow.items()}
    def moment_array(h): return np.asarray(h['bins']+[h['extra'][k] for k in ('undefined','underflow','overflow')])
    def equal(a,b,msg):
        a=np.asarray(a); b=np.asarray(b)
        if a.shape!=b.shape or not np.array_equal(a[...,0],b[...,0]) or not np.allclose(a[...,1:],b[...,1:],rtol=2e-8,atol=1e-14):
            raise ValueError('Closure failed: '+msg)
    oldidx=np.searchsorted(FINE,OLD)
    for (s,k),h in hist.items():
        equal(h.sum(axis=(0,1)),flow[s]['mass'],s+'/'+k+' accounting')
        m=h.sum(axis=1)
        proj=np.vstack([np.asarray([m[a:b].sum(axis=0) for a,b in zip(oldidx[:-1],oldidx[1:])]),m[-3:]])
        equal(proj,moment_array(one[s]['mHH']),s+'/'+k+' mass marginal')
        if k in specs: equal(h.sum(axis=0),moment_array(one[s][k]),s+'/'+k+' angular marginal')
    if old is not None:
        if old.get('status')!='PASS' or old['job']!=job or old['analysis_signature']!=analysis_signature(): raise ValueError('Archived analysis identity')
        if not math.isclose(old['sigma_fb'],sigma,rel_tol=1e-12) or not math.isclose(old['sigma_error_fb'],error,rel_tol=1e-12): raise ValueError('Archived rate mismatch')
        equal(total.result(),old['total'],'old total')
        for s in SELS:
            for k in STAGES: equal(flow[s][k],old['cutflow'][s][k],s+'/'+k+' archived cutflow')
            for k in specs: equal(moment_array(one[s][k]),moment_array(old['histograms'][s][k]),s+'/'+k+' archived 1D')
    meta={'status':'PASS','job':job,'sigma_fb':sigma,'sigma_error_fb':error,'total':total.result(),
          'cutflow':flow,'pairing':{'correct':int(correct),'ambiguous':int(ambiguous)},'archived_1d_closure':old is not None,
          'joint_signature':signature(),'source_analysis_signature':analysis_signature()}
    arrays={'mass_edges':FINE,'metadata':np.array(json.dumps(meta,allow_nan=False))}
    arrays.update({s+'__'+o:a for (s,o),a in hist.items()})
    return arrays

def read_npz(p):
    with np.load(p,allow_pickle=False) as z: return {k:z[k] for k in z.files}

def meta(a): return json.loads(str(a['metadata']))

def run_archive(entry,payload,old_path,out):
    """Read verified immutable original tar; no MadGraph invocation."""
    j=entry['job']; payload=Path(payload)
    if sha(payload)!=entry['payload_sha256'] or payload.stat().st_size!=entry['payload_bytes']: raise ValueError('Production archive checksum/size')
    with tempfile.TemporaryDirectory() as td:
        f=Path(td)/'decayed_events.lhe.gz'
        with tarfile.open(payload,'r') as t:
            p=json.load(t.extractfile('result.json'))
            if p!=entry['result'] or p['job']!=j or p['status']!='PASS': raise ValueError('Archive identity mismatch')
            member=t.getmember('decayed_events.lhe.gz')
            if not member.isfile(): raise ValueError('Invalid LHE member')
            with t.extractfile(member) as a,f.open('wb') as b: shutil.copyfileobj(a,b)
        if sha(f)!=p['decayed']['lhe_sha256']: raise ValueError('Decayed LHE checksum')
        old=None
        if entry.get('old_sha256'):
            if not old_path or sha(old_path)!=entry['old_sha256']: raise ValueError('Archived analysis checksum')
            old=json.loads(Path(old_path).read_text())
        result=analyze_joint(f,j,p['physical_4b_sigma_fb'],p['physical_4b_error_fb'],old)
    m=meta(result);m['production_payload_sha256']=entry['payload_sha256'];m['archived_analysis_sha256']=entry.get('old_sha256')
    result['metadata']=np.array(json.dumps(m,allow_nan=False));np.savez_compressed(out,**result)
