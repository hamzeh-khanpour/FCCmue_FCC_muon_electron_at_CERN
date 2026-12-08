"""Streaming event analysis, sufficient statistics, normalized covariance."""
from bisect import bisect_right
import math
import numpy as np
from .common import cfg, analysis_signature
from .lhe_reader import LHE
from .kinematics import truth_pairs, reco_pairs, observables, cuts, pair_indices, validate_topology

class Moment:
    def __init__(self):
        self.n=0; self.w=0.; self.q=0.
    def add(self,w):
        self.n+=1; self.w+=w; self.q+=w*w
    def result(self):
        return [self.n,self.w,self.q]

class Histogram:
    def __init__(self,spec):
        lo,hi,n=spec
        self.edges=np.linspace(lo,hi,int(n)+1).tolist()
        self.bins=[Moment() for _ in range(int(n))]
        self.extra={k:Moment() for k in ("undefined","underflow","overflow")}
    def fill(self,x,w):
        if x is None or not math.isfinite(x):
            self.extra["undefined"].add(w)
        elif x<self.edges[0]:
            self.extra["underflow"].add(w)
        elif x>self.edges[-1]:
            self.extra["overflow"].add(w)
        else:
            i=min(bisect_right(self.edges,x)-1,len(self.bins)-1)
            self.bins[i].add(w)
    def result(self):
        return dict(edges=self.edges,bins=[b.result() for b in self.bins],
                    extra={k:v.result() for k,v in self.extra.items()})

def hist_statistics(h,total,sigma,sigma_error):
    """Delta-method ratio-estimator covariance including per-job rate error.

    For equal weights this is the unbiased sample estimate of multinomial
    covariance; for positive heterogeneous weights the delta method is used.
    Integration and finite-sample errors treated as independent (documented).
    """
    n,W,Q=total
    if n<2 or W<=0:
        raise ValueError("No usable statistical sample")
    bins=np.asarray(h["bins"],float)
    f=bins[:,1]/W
    q=bins[:,2]
    cov=(np.diag(q)-np.outer(q,f)-np.outer(f,q)+Q*np.outer(f,f))*n/(n-1)/W**2
    counts=sigma*f
    c_mc=cov*sigma**2
    c_int=sigma_error**2*np.outer(f,f)
    return counts,c_mc,c_int

def normalized(counts,cov):
    s=np.sum(counts)
    if s<=0:
        return np.full_like(counts,np.nan),np.full_like(cov,np.nan)
    f=counts/s
    jac=(np.eye(len(counts))-f[:,None])/s
    return f,jac@cov@jac.T

def analyze(path,job,sigma_fb,sigma_error_fb,verify=True):
    specs=cfg("binning"); selections=cfg("cuts")
    hist={s:{k:Histogram(b) for k,b in specs.items()} for s in selections}
    stage_names=("enter","pt","eta","dr","mass")
    flow={s:{k:Moment() for k in stage_names} for s in selections}
    total=Moment(); correct=ambiguous=0
    with LHE(path) as f:
        if f.beams!=(11,-13) or tuple(f.energies)!=(job["electron_GeV"],job["muplus_GeV"]):
            raise ValueError("LHE beam mismatch")
        for ev in f.events():
            w=ev.weight
            if not math.isfinite(w) or w<=0:
                raise ValueError("Analysis expects positive LO event weights")
            total.add(w)
            if verify:
                validate_topology(ev,job["channel"],True,mass_tol=0.20 if job["campaign"]=="direct-pilot" else None)
            truth=truth_pairs(ev)
            reco,tie=reco_pairs([x for pair in truth for x in pair],cfg("physics")["mh_GeV"])
            correct+=pair_indices(truth)==pair_indices(reco); ambiguous+=tie
            cache={}
            for name,selection in selections.items():
                mode=selection["pairing"]
                pairs=truth if mode=="truth" else reco
                flow[name]["enter"].add(w)
                checks=cuts(pairs,selection)
                accepted=True
                for key in stage_names[1:]:
                    if not checks[key]:
                        accepted=False
                        break
                    flow[name][key].add(w)
                if not accepted:
                    continue
                if mode not in cache:
                    cache[mode]=observables(pairs)
                for key,value in cache[mode].items():
                    hist[name][key].fill(value,w)
    if total.n!=job["events"]:
        raise ValueError(f"Requested {job['events']}, analyzed {total.n}")
    output={s:{k:v.result() for k,v in hs.items()} for s,hs in hist.items()}
    flow={s:{k:v.result() for k,v in fl.items()} for s,fl in flow.items()}
    for s,hs in output.items():
        selected=flow[s]["mass"]
        for key,h in hs.items():
            moments=h["bins"]+list(h["extra"].values())
            if sum(x[0] for x in moments)!=selected[0] or not math.isclose(sum(x[1] for x in moments),selected[1],rel_tol=1e-9):
                raise ValueError("Histogram accounting failure "+s+" "+key)
    h=output["S0"]["cosPhi"]
    observed=np.array([b[0] for b in h["bins"]])
    edges=np.array(h["edges"])
    predicted=np.diff(np.arcsin(np.clip(edges,-1,1)))/math.pi*observed.sum()
    chi2=float(np.sum((observed-predicted)**2/predicted)) if observed.sum()>0 and np.all(predicted>0) else None
    ndof=len(observed)-1
    return dict(status="PASS",job=job,analysis_signature=analysis_signature(),
                sigma_fb=sigma_fb,sigma_error_fb=sigma_error_fb,total=total.result(),
                histograms=output,cutflow=flow,
                pairing={"correct":int(correct),"ambiguous":int(ambiguous),"total":total.n},
                scalar_azimuth={"chi2":chi2,"dof":ndof,
                    "pass":chi2 is not None and chi2/ndof<=cfg("physics")["max_azimuth_chi2_per_dof"]})

def select_rate(moment,total,sigma,error):
    n,W,Q=total
    _,w,q=moment
    f=w/W
    v=(q*(1-2*f)+Q*f*f)*n/(n-1)/W**2
    return sigma*f,sigma*math.sqrt(max(v,0.)),error*f,f
