"""Truth ancestry, reconstructed pairing, rotations and parton-level cuts."""
from collections import Counter
from itertools import combinations
import math
import numpy as np
from .common import EXPECTED, cfg

def mass(p):
    m2=float(p[0]**2-np.dot(p[1:],p[1:]))
    if m2<-0.03:
        raise ValueError("Spacelike reconstructed four-vector")
    return math.sqrt(max(m2,0.))

def pt(p):
    return math.hypot(p[1],p[2])

def eta(p):
    t=pt(p)
    return math.asinh(p[3]/t) if t>0 else math.copysign(math.inf,p[3])

def rapidity(p):
    return .5*math.log((p[0]+p[3])/(p[0]-p[3])) if p[0]>abs(p[3]) else None

def dr(a,b):
    dphi=math.remainder(math.atan2(a[2],a[1])-math.atan2(b[2],b[1]),2*math.pi)
    return math.hypot(eta(a)-eta(b),dphi)

def boost_to_rest(p,beta):
    b2=float(np.dot(beta,beta))
    if b2>=1 or b2<0:
        raise ValueError("Nonphysical boost")
    if b2<1e-30:
        return p.copy()
    g=1/math.sqrt(1-b2)
    d=float(np.dot(beta,p[1:]))
    return np.r_[g*(p[0]-d),p[1:]+((g-1)*d/b2-g*p[0])*beta]

def norm(v):
    return float(np.linalg.norm(v))

def unit(v,eps=1e-12):
    n=norm(v)
    return v/n if n>eps else None

def dot(a,b):
    if a is None or b is None:
        return None
    d=float(np.dot(a,b))
    if abs(d)>1+1e-9:
        raise ValueError("Angular value outside physical range")
    return max(-1.,min(1.,d))

def ordered_pair(a,b):
    # Charge-labeled truth or reco when possible. Energy/index resolves otherwise.
    return tuple(sorted((a,b),key=lambda x:(-x.pdg,-x.p[0],x.index)))

def h_order(pairs):
    return tuple(sorted(pairs,key=lambda x:(-float(x[0].p[0]+x[1].p[0]),min(x[0].index,x[1].index))))

def pair_indices(pairs):
    return frozenset(frozenset(x.index for x in pair) for pair in pairs)

def truth_pairs(event):
    bs=[p for p in event.particles if p.status==1 and abs(p.pdg)==5]
    hs=[p for p in event.particles if p.pdg==25 and p.status==2]
    if len(hs)!=2 or Counter(b.pdg for b in bs)!=Counter([5,5,-5,-5]):
        raise ValueError(f"Event {event.index}: expected two intermediate Higgs and four b partons")
    out=[]
    for h in hs:
        children=[b for b in bs if h.index in b.mothers and b.mothers[0] in (h.index,0) and b.mothers[1] in (h.index,0)]
        if len(children)!=2 or Counter(b.pdg for b in children)!=Counter([5,-5]):
            raise ValueError("Invalid Higgs ancestry")
        if norm(children[0].p+children[1].p-h.p)>cfg("physics")["momentum_tolerance_GeV"]:
            raise ValueError("Parent/daughter four-momentum mismatch")
        out.append(ordered_pair(*children))
    if len(set(x.index for pair in out for x in pair))!=4:
        raise ValueError("Overlapping truth pairs")
    return h_order(out)

def reco_pairs(bs,mh=125.,sigma_m=10.):
    a,b,c,d=sorted(bs,key=lambda x:x.index)
    pairings=[((a,b),(c,d)),((a,c),(b,d)),((a,d),(b,c))]
    ranked=[]
    for pairs in pairings:
        cost=sum(((mass(x.p+y.p)-mh)/sigma_m)**2 for x,y in pairs)
        ranked.append((cost,pairs))
    ranked.sort(key=lambda r:r[0])
    best=h_order([ordered_pair(*p) for p in ranked[0][1]])
    return best, abs(ranked[1][0]-ranked[0][0])<1e-9

def validate_topology(event,channel,decayed, tol=None,mass_tol=None):
    conf=cfg("physics")
    tol=conf["momentum_tolerance_GeV"] if tol is None else tol
    incoming=[p for p in event.particles if p.status==-1]
    final=[p for p in event.particles if p.status==1]
    if Counter(p.pdg for p in incoming)!=Counter([11,-13]):
        raise ValueError("Wrong incoming particles")
    expected=EXPECTED[channel]+([5,5,-5,-5] if decayed else [25,25])
    if Counter(p.pdg for p in final)!=Counter(expected):
        raise ValueError(f"Event {event.index}: wrong {channel} final-state topology")
    residual=np.sum([p.p for p in incoming],axis=0)-np.sum([p.p for p in final],axis=0)
    if norm(residual)>tol:
        raise ValueError(f"Event {event.index}: momentum closure failed")
    if decayed:
        for b in final:
            if abs(b.pdg)==5 and abs(b.mass-conf["mb_GeV"])>conf["mass_tolerance_GeV"]:
                raise ValueError("Bottom LHE mass inconsistent with production card")
        pairs=truth_pairs(event)
        hs=[a.p+b.p for a,b in pairs]
    else:
        hs=[p.p for p in final if p.pdg==25]
    for h in hs:
        if abs(mass(h)-conf["mh_GeV"])>(conf["mass_tolerance_GeV"] if mass_tol is None else mass_tol):
            raise ValueError(f"Event {event.index}: reconstructed H mass outside narrow-width tolerance")
    return sorted(hs,key=lambda p:-p[0]),norm(residual)

def observables(pairs):
    a,b,c,d=(x.p for pair in pairs for x in pair)
    total=a+b+c+d
    m=mass(total)
    if total[0]<=0 or m<=0:
        raise ValueError("Invalid 4b four-vector")
    f=unit(total[1:])
    beta=total[1:]/total[0]
    rest=[boost_to_rest(p,beta) for p in (a,b,c,d)]
    residual=norm(np.sum(rest,axis=0)-np.array([m,0.,0.,0.]))
    if residual>cfg("physics")["momentum_tolerance_GeV"]:
        raise ValueError("Rest-frame total failed")
    u=[unit(v[1:]) for v in rest]
    q1=np.cross(u[0],u[1]) if u[0] is not None and u[1] is not None else None
    q2=np.cross(u[2],u[3]) if u[2] is not None and u[3] is not None else None
    n1=unit(q1) if q1 is not None else None
    n2=unit(q2) if q2 is not None else None
    cp=dot(n1,n2); ct=dot(n1,f)
    op=dot(q1,q2); ot=dot(q1,f)
    if cp is not None and abs(op-norm(q1)*norm(q2)*cp)>1e-10:
        raise ValueError("O_Phi identity failed")
    if ct is not None and abs(ot-norm(q1)*ct)>1e-10:
        raise ValueError("O_Theta identity failed")
    da=dot(u[0],u[1]); db=dot(u[2],u[3])
    out={"O_Phi":op,"O_Theta":ot,"cosPhi":cp,"cosTheta":ct,
         "alpha12":math.acos(da) if da is not None else None,
         "alpha34":math.acos(db) if db is not None else None,
         "mHH":m,"pT_HH":pt(total),"yHH":rapidity(total)}
    for key in ("O_Phi","O_Theta","cosPhi","cosTheta"):
        out["abs_"+key]=abs(out[key]) if out[key] is not None else None
    # Signed oriented normals require a b and bbar label in every relevant pair.
    if pairs[0][0].pdg==pairs[0][1].pdg:
        for key in ("O_Phi","O_Theta","cosPhi","cosTheta"):
            out[key]=None
    elif pairs[1][0].pdg==pairs[1][1].pdg:
        for key in ("O_Phi","cosPhi"):
            out[key]=None
    return out

def cuts(pairs,selection):
    bs=[x.p for pair in pairs for x in pair]
    stages={"pt":all(pt(p)>selection["pt_min"] for p in bs) if "pt_min" in selection else True,
            "eta":all(abs(eta(p))<selection["eta_max"] for p in bs) if "eta_max" in selection else True,
            "dr":all(dr(a,b)>selection["dr_min"] for a,b in combinations(bs,2)) if "dr_min" in selection else True,
            "mass":all(selection["mass_window"][0]<mass(a.p+b.p)<selection["mass_window"][1] for a,b in pairs) if "mass_window" in selection else True}
    return stages
