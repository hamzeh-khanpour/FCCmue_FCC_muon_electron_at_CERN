#!/usr/bin/env python3
"""Read-only postprocessor for validated FCCmue analysis v1.2.1 collections.
Fits absolute HH->4b bin rates at all 23 P0 kappa3 benchmarks.
Assumes independent benchmark samples; uses full within-histogram covariance
for mass-window rates. Never changes the analysis collection.
"""
import argparse, csv, hashlib, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

K = np.array([-10,-5,-3,-2,-1,0,.1,.5,.7,.8,.9,1,1.1,1.2,1.3,1.5,1.9,2,3,4,5,7,10])
D = np.column_stack((np.ones(len(K)),K,K*K))

def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def fit(y,var):
    good = np.isfinite(y)&np.isfinite(var)&(var>0)
    if good.sum()<4: return None
    X=D[good]/np.sqrt(var[good,None]); z=y[good]/np.sqrt(var[good])
    if np.linalg.matrix_rank(X)!=3: return None
    b=np.linalg.lstsq(X,z,rcond=None)[0]; V=np.linalg.inv(X.T@X)
    chi=float(np.sum((X@b-z)**2)); df=int(good.sum()-3)
    # PSD of the amplitude Gram matrix requires A,C >= 0 and B^2 <= 4AC.
    physical=bool(b[0]>=0 and b[2]>=0 and b[1]**2<=4*b[0]*b[2]+1e-14)
    # Conservative fit-quality flag; not a formal multiplicity-adjusted test.
    ok=physical and chi<=df+5*np.sqrt(2*df)
    ratio=err=float('nan')
    if ok and b[0]>3*np.sqrt(V[0,0]):
        ratio=b[2]/b[0]; g=np.array([-b[2]/b[0]**2,0,1/b[0]])
        err=np.sqrt(max(0,g@V@g))
    return b,V,chi,df,physical,ok,ratio,err,int(good.sum())

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('collection',type=Path);ap.add_argument('--selection',choices=['PL00','PL01','PL01_PT','PL02','PL03','STUDY_PL03_HHCUT'],default='PL00');ap.add_argument('--destination',type=Path,required=True);args=ap.parse_args()
    root=args.collection; out=args.destination; key=args.selection+'/m4b';meta=json.loads((root/'metadata.json').read_text()); marker=json.loads((root/'COMPLETE.json').read_text())['files']
    if meta.get('synthetic_fixture') or meta.get('stage')!='full': raise SystemExit('A real, full-stage collection is required.')
    if sha(root/'metadata.json')!=marker['metadata.json']:raise SystemExit('Metadata checksum mismatch')
    edges=np.asarray(meta['catalogue']['m4b']['axes'][0],float); n=len(edges)-1
    Y=[]; Cov=[]; WY=[]; WCov=[]
    spec=meta['catalogue']['m4b__ptmiss']; we=np.asarray(spec['axes'][0],float); wn=len(we)-1; shape=tuple(len(a)+2 for a in spec['axes'])
    for k in K:
        group=f'SIG_P000_k{k:g}'; p=root/(group+'.npz');rate=meta['rates'].get(group,{})
        if rate.get('events')!=1000000 or rate.get('chunks')!=10:raise SystemExit('Missing complete benchmark: '+group)
        if not p.is_file() or sha(p)!=marker.get(p.name):raise SystemExit('Missing or checksum mismatch: '+p.name)
        with np.load(p,allow_pickle=False) as f:
            y=f[key+'__value'][:n].copy();cov=(f[key+'__cov_mc']+f[key+'__cov_integration'])[:n,:n].copy()
            wk=args.selection+'/m4b__ptmiss'; c=f[wk+'__count'].reshape(shape).sum(axis=1)[:wn]; wy=f[wk+'__value'].reshape(shape).sum(axis=1)[:wn]
        N=rate['events']; prob=c/N; sigma=rate['sigma_fb']; se=rate['error_fb']
        if not np.allclose(wy,sigma*prob,rtol=1e-8,atol=1e-12):raise SystemExit('Equal-weight signal projection closure failed: '+group)
        WY.append(wy); WCov.append(sigma**2/(N-1)*(np.diag(prob)-np.outer(prob,prob))+se**2*np.outer(prob,prob))
        if y.shape!=(n,) or cov.shape!=(n,n) or not np.isfinite(y).all() or not np.isfinite(cov).all() or np.any(y<0):raise SystemExit('Invalid bin arrays: '+group)
        Y.append(y);Cov.append(cov)
    Y=np.array(Y);Cov=np.array(Cov);WY=np.array(WY);WCov=np.array(WCov); diag=np.diagonal(Cov,axis1=1,axis2=2);smidx=np.where(K==1)[0][0]; widths=np.diff(edges)
    fits=[fit(Y[:,j],diag[:,j]) for j in range(n)]
    out.mkdir(parents=True,exist_ok=False)
    fields=['lo_GeV','hi_GeV','A_fb','B_fb','C_fb','fit_SM_fb','direct_SM_fb','A_error_fb','B_error_fb','C_error_fb','cov_AB','cov_AC','cov_BC','chi2','dof','physical_gram','quality_flag','C_over_A','C_over_A_error','benchmarks_used']
    def row(lo,hi,r,sm):
        if r is None:return [lo,hi]+['']*4+[sm]+['']*(len(fields)-7)
        b,V,ch,df,phys,ok,rat,err,nk=r
        return [lo,hi,*b,b.sum(),sm,*np.sqrt(np.diag(V)),V[0,1],V[0,2],V[1,2],ch,df,phys,ok,rat,err,nk]
    with (out/'mass_bin_coefficients.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(row(edges[j],edges[j+1],r,Y[smidx,j]) for j,r in enumerate(fits))
    with (out/'mass_window_coefficients.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(fields)
        for lo,hi in [(edges[0],edges[-1]),(250,300),(250,350),(250,400),(400,1000)]:
            if not (np.any(np.isclose(we,lo)) and np.any(np.isclose(we,hi))):raise SystemExit('Mass-window edge unavailable')
            v=((we[:-1]>=lo)&(we[1:]<=hi)).astype(float); y=WY@v;var=np.einsum('i,kij,j->k',v,WCov,v)
            w.writerow(row(lo,hi,fit(y,var),y[smidx]))
    b=np.array([r[0] if r else [np.nan]*3 for r in fits]);err=np.array([np.sqrt(np.diag(r[1])) if r else [np.nan]*3 for r in fits]);ratio=np.array([r[6] if r else np.nan for r in fits]);re=np.array([r[7] if r else np.nan for r in fits]);cent=(edges[1:]+edges[:-1])/2
    fig,(ax,ra)=plt.subplots(2,1,figsize=(7.5,7.5),sharex=True,gridspec_kw={'height_ratios':[2.4,1]},layout='constrained')
    for j,c,l in [(0,'#009E73','A: nontrilinear'),(1,'#8954B2','B: interference'),(2,'#D55E00','C: trilinear squared')]:
        ax.stairs(b[:,j]/widths,edges,color=c,label=l);ax.errorbar(cent,b[:,j]/widths,yerr=err[:,j]/widths,fmt='none',ecolor=c,alpha=.45,lw=.7)
    ax.stairs(Y[smidx]/widths,edges,color='#0072B2',label='Direct SM (all diagrams)',lw=2)
    ax.errorbar(cent,Y[smidx]/widths,yerr=np.sqrt(np.maximum(diag[smidx],0))/widths,fmt='none',ecolor='#0072B2',lw=.7)
    ax.axhline(0,color='.5',lw=.7);ax.legend(fontsize=9);ax.set_ylabel('dσ/dm₄b [fb/GeV]');ax.set_title('FCC–μe | P0 | 1 TeV | '+args.selection+' | HH → 4b')
    ra.errorbar(cent,ratio,yerr=re,fmt='o',ms=3,color='#D55E00',lw=.8);ra.set_ylabel('C/A');ra.set_xlabel('m₄b [GeV]');ra.set_xlim(250,1000)
    for a in (ax,ra):a.axvspan(250,400,color='#009E73',alpha=.07);a.grid(alpha=.15)
    fig.savefig(out/'mass_amplitude_decomposition.pdf');fig.savefig(out/'mass_amplitude_decomposition.png',dpi=200);plt.close(fig)
    (out/'provenance.json').write_text(json.dumps({'source':str(root),'manifest_id':meta.get('manifest_id'),'selection':args.selection,'kappa_grid':K.tolist(),'fit':'Independent-benchmark per-bin WLS, absolute HH->4b bin rates; zero variance omitted (not interpreted as exact zero); no clipping or constrained fit; window fits use the mass projection of m4b__ptmiss including all ptmiss flow bins, with exact equal-weight multinomial covariance and shared integration uncertainty; fitted coefficients not event probabilities. Ratio masked for nonphysical Gram, poor fit or A<=3 standard errors. Fit uncertainty conditional on independence of benchmark samples. No between-bin coefficient covariance exported.','bins_fitted':sum(r is not None for r in fits),'bins_quality_flag_pass':sum(bool(r and r[5]) for r in fits)},indent=2))
    print(out)
if __name__=='__main__':main()
