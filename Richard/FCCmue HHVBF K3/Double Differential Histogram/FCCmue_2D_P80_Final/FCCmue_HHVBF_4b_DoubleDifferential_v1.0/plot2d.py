"""Offline plots, compact statistics, rate fits and signal-only information tests."""
import argparse, csv, json, math
from collections import defaultdict
from pathlib import Path
from joint import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm, TwoSlopeNorm
from fccmue.common import write_json, label_k

LABEL={'O_Phi':r'$O_\Phi$','O_Theta':r'$O_\Theta$','cosTheta':r'$\cos\Theta$','cosChi':r'$\cos\chi$','cosPhi':r'$\cos\Phi$'}
LABEL.update({'abs_'+k:'$|'+v.strip('$')+'|$' for k,v in list(LABEL.items())})
COLORS={-1:'tab:blue',0:'tab:orange',1:'black',1.5:'tab:red',2:'tab:purple',5:'tab:brown',10:'tab:pink',.8:'tab:blue',.9:'tab:cyan',1.1:'tab:orange',1.2:'tab:red'}
SLICES=np.array([250,300,350,400,500,650,1000])

def divide(a,b):
    a,b=np.broadcast_arrays(a,b);return np.divide(a,b,out=np.full(a.shape,np.nan),where=b>0)

def rebin(a,source,target):
    idxs=np.searchsorted(source,target)
    if np.any(idxs>=len(source)) or not np.array_equal(source[idxs],target): raise ValueError('Nonaligned mass edges')
    return np.stack([a[l:r].sum(axis=0) for l,r in zip(idxs[:-1],idxs[1:])])

def components(records,s,o,mass_edges):
    out=[]
    for r in records:
        m=meta(r); a=rebin(r[s+'__'+o][:-3,:-3,:],r['mass_edges'],mass_edges)
        n,W,Q=m['total']; sig=m['sigma_fb']; err=m['sigma_error_fb']
        if n<2 or W<=0: raise ValueError('No valid sample')
        out.append((a,sig,err,n,W,Q))
    return out

def stats(comp,mode='rate'):
    """Rates and diagonal errors for absolute, unit area or mass-row normalization.
    Full covariance encoded by original n,sumw,sumw2, including lost events.
    Independent channel integration errors and sample MC errors as in v1.1.
    """
    y=sum(s*a[...,1]/W for a,s,e,n,W,Q in comp)
    v=np.zeros_like(y);vi=v.copy();neff_d=v.copy();raw=v.copy()
    for a,s,e,n,W,Q in comp:
        f=a[...,1]/W;q=a[...,2];scale=n/(n-1)/W**2
        v+=s*s*scale*(q*(1-2*f)+Q*f*f);vi+=(e*f)**2
        neff_d+=(s/W)**2*q;raw+=a[...,0]
    neff=divide(y*y,neff_d)
    if mode=='rate': return y,np.sqrt(np.maximum(v,0)),np.sqrt(np.maximum(vi,0)),neff,raw
    ax=None if mode=='shape' else 1
    T=y.sum(axis=ax,keepdims=True);z=divide(y,T); vm=np.zeros_like(y);vv=vm.copy()
    for a,s,e,n,W,Q in comp:
        f=a[...,1]/W;q=a[...,2];F=f.sum(axis=ax,keepdims=True);qs=q.sum(axis=ax,keepdims=True)
        scale=n/(n-1)/W**2
        # Cov(X_i,T) and Var(T), including common event-weight denominator.
        cov=s*s*scale*(q-q*F-f*qs+Q*f*F)
        vt=s*s*scale*(qs*(1-2*F)+Q*F*F)
        vx=s*s*scale*(q*(1-2*f)+Q*f*f)
        vm+=vx-2*z*cov+z*z*vt
        vv+=e*e*(f-z*F)**2
    return z,divide(np.sqrt(np.maximum(vm,0)),T),divide(np.sqrt(np.maximum(vv,0)),T),neff,raw

def ratio_stats(a,b,same=False):
    y,em,ei,n,_=a;d,dm,di,dn,_=b
    r=divide(y,d); valid=(n>=10)&(dn>=10)&(d>0)&np.isfinite(r)
    er=np.sqrt(divide(em**2+ei**2,d*d)+divide(y*y*(dm*dm+di*di),d**4))
    if same: er=np.zeros_like(er)
    return np.where(valid,r,np.nan),np.where(valid,er,np.nan)

def save(fig,base):
    fig.savefig(str(base)+'.pdf',bbox_inches='tight');fig.savefig(str(base)+'.png',dpi=180,bbox_inches='tight');plt.close(fig)

def heatmaps(data,ref,ks,mode,m,x,lab,title,out):
    cols=3 if len(ks)>4 else 2;rows=math.ceil(len(ks)/cols)
    fig,axes=plt.subplots(rows,cols,figsize=(3.8*cols,3.0*rows),squeeze=False)
    vals=[]
    for k in ks:
        if mode in ('ratio','conditional_ratio'): v=ratio_stats(data[k],ref,k==1)[0]
        else:
            y,em,ei,n,_=data[k];v=divide(y,np.diff(m)[:,None]*np.diff(x)[None,:]) if mode in ('rate','shape') else divide(y,np.diff(x)[None,:])
            v=np.where((n>=10)&(v>0),v,np.nan)
        vals.append(v)
    if 'ratio' in mode:
        finite=np.concatenate([v[np.isfinite(v)] for v in vals]);delta=max(.1,float(np.max(np.abs(finite-1)))) if finite.size else .1
        norm=TwoSlopeNorm(vmin=1-delta,vcenter=1,vmax=1+delta);cmap='RdBu_r';unitlabel='BSM / SM'
    else:
        finite=np.concatenate([v[np.isfinite(v)&(v>0)] for v in vals]);hi=float(finite.max()) if finite.size else 1.;lo=max(float(finite.min()),hi*1e-5) if finite.size else .01
        norm=LogNorm(vmin=min(lo,hi/1.001),vmax=hi);cmap='viridis';unitlabel={'rate':'fb / GeV','shape':'1 / GeV','conditional':'conditional density'}[mode]
    im=None
    for ax,k,v in zip(axes.flat,ks,vals):
        im=ax.pcolormesh(x,m,v,shading='flat',norm=norm,cmap=cmap);ax.set_title(r'$\kappa_3=$'+f'{k:g}');ax.set_xlabel(lab);ax.set_ylabel(r'$m_{HH}$ [GeV]')
    for ax in list(axes.flat)[len(ks):]:ax.set_visible(False)
    fig.subplots_adjust(left=.08,right=.88,bottom=.10,top=.89,wspace=.35,hspace=.45)
    fig.colorbar(im,cax=fig.add_axes([.91,.16,.02,.68]),label=unitlabel);fig.suptitle(title+' | '+mode.replace('_',' '),fontsize=12);save(fig,out)

def conditional_plots(data,ks,m,x,lab,title,out):
    ref=data[1]; centers=(x[1:]+x[:-1])/2;w=np.diff(x)
    for mode in ('conditional','conditional_ratio'):
        fig,axes=plt.subplots(2,3,figsize=(13,7),sharex=True,squeeze=False)
        for i,ax in enumerate(axes.flat):
            for k in ks:
                if mode=='conditional_ratio':v,e=ratio_stats(data[k],ref,k==1)
                else:
                    y,em,ei,n,_=data[k];v=np.where(n>=10,y/w,np.nan);e=np.where(n>=10,np.hypot(em,ei)/w,np.nan)
                color=COLORS.get(k,None);ax.errorbar(centers,v[i],yerr=e[i],fmt='-',lw=1,elinewidth=.65,drawstyle='steps-mid',color=color,label=f'{k:g}')
            if mode.endswith('ratio'):ax.axhline(1,color='gray',ls='--',lw=.8)
            ax.set_title(f'{m[i]:g}–{m[i+1]:g} GeV');ax.set_xlabel(lab);ax.set_ylabel('BSM / SM' if mode.endswith('ratio') else 'Conditional density');ax.grid(alpha=.15)
        handles,labels=axes[0,0].get_legend_handles_labels();fig.legend(handles,labels,title=r'$\kappa_3$',loc='upper center',bbox_to_anchor=(.5,.93),ncol=min(7,len(ks)));fig.suptitle(title);fig.tight_layout(rect=(0,0,1,.85));save(fig,Path(str(out)+'_'+mode))

def matched_shapes(records,ref,s,o,mass_edges):
    # Match the SM mass distribution on 5 GeV common support. Reference weights
    # treated as fixed; plot diagnostics only, no statistical test claimed.
    comp=components(records,s,o,mass_edges);rc=components(ref,s,o,mass_edges)
    z=stats(comp,'conditional')[0]; zr=stats(rc,'conditional')[0]
    mass=stats(rc)[0].sum(axis=1); good=(stats(comp)[0].sum(axis=1)>0)&(mass>0)
    weight=np.where(good,mass,0);frac=float(weight.sum()/mass.sum()) if mass.sum()>0 else 0.
    if weight.sum()==0:return np.full(z.shape[1],np.nan),np.full(z.shape[1],np.nan),frac
    weight/=weight.sum()
    return np.nansum(z*weight[:,None],axis=0),np.nansum(zr*weight[:,None],axis=0),frac

def write_table(path,ks,rate,shape,cond,m,x):
    with path.open('w',newline='') as f:
        wr=csv.writer(f);wr.writerow(['kappa3','m_low_GeV','m_high_GeV','x_low','x_high','sigma_bin_fb','mc_error_fb','integration_error_fb','N_eff','count','dsigma_dm_dx_fb_per_GeV','unit_joint_density_per_GeV','conditional_density','absolute_ratio','absolute_ratio_error','conditional_ratio','conditional_ratio_error','unit_joint_mc_error_per_GeV','unit_joint_integration_error_per_GeV','conditional_mc_error','conditional_integration_error'])
        for k in ks:
            y,em,ei,n,c=rate[k];r,re=ratio_stats(rate[k],rate[1],k==1);q,qe=ratio_stats(cond[k],cond[1],k==1)
            for i in range(len(m)-1):
                for j in range(len(x)-1):
                    w=(m[i+1]-m[i])*(x[j+1]-x[j]);v=[k,m[i],m[i+1],x[j],x[j+1],y[i,j],em[i,j],ei[i,j],n[i,j],c[i,j],y[i,j]/w,shape[k][0][i,j]/w,cond[k][0][i,j]/(x[j+1]-x[j]),r[i,j],re[i,j],q[i,j],qe[i,j],shape[k][1][i,j]/w,shape[k][2][i,j]/w,cond[k][1][i,j]/(x[j+1]-x[j]),cond[k][2][i,j]/(x[j+1]-x[j])]
                    wr.writerow([a if math.isfinite(a) else '' for a in v])

def fit_rate(records,s):
    ks=sorted(records);ks=[k for k in ks if k in cfg('physics')['kappa3']]
    if len(ks)<23:return {'status':'requires all 23 baseline points'}
    ys=[];errs=[]
    from fccmue.analysis import select_rate
    for k in ks:
        rates=[];v=[]
        for a in records[k]:
            md=meta(a);y,mc,it,_=select_rate(md['cutflow'][s]['mass'],md['total'],md['sigma_fb'],md['sigma_error_fb']);rates.append(y);v.append(mc*mc+it*it)
        ys.append(sum(rates));errs.append(math.sqrt(sum(v)))
    K=np.array(ks);Y=np.array(ys);E=np.array(errs)
    if np.any(E<=0):return {'status':'invalid rate errors'}
    A=np.stack([np.ones_like(K),K,K*K],axis=1);coef=np.linalg.lstsq(A/E[:,None],Y/E,rcond=None)[0];pull=(A@coef-Y)/E; a,b,c=coef
    return {'status':'PASS' if c>0 and a>=0 and b*b<=4*a*c+1e-10 and np.max(np.abs(pull))<=5 else 'REVIEW', 'coefficients_fb':coef.tolist(),'max_abs_pull':float(np.max(np.abs(pull))),'chi2':float(pull@pull),'ndof':len(K)-3,'matched_kappa':float(-b/c-1) if c>0 else None,'minimum_kappa':float(-b/(2*c)) if c>0 else None,'note':'Rate fit only; matched value is not a generated event sample.'}

def sensitivity(records,s,o,m):
    """Local signal-only Poisson information, derivative from symmetric .9/1.1; no luminosity assumed."""
    if not all(k in records for k in (.9,1,1.1)):return {'status':'requires 0.9,1,1.1'}
    z={k:stats(components(records[k],s,o,m))[0] for k in (.9,1,1.1)}
    y=z[1];d=(z[1.1]-z[.9])/.2
    ne=stats(components(records[1],s,o,m))[3]; ne_l=stats(components(records[.9],s,o,m))[3];ne_h=stats(components(records[1.1],s,o,m))[3]
    # Same common supported cells for all nested comparisons. This is diagnostic only.
    ok=(ne>=10)&(ne_l>=10)&(ne_h>=10)&(y>0);Y=np.where(ok,y,0);D=np.where(ok,d,0)
    if Y.sum()<=0:return {'status':'insufficient MC'}
    info=lambda a,b:float(np.sum(np.divide(b*b,a,out=np.zeros_like(a),where=a>0)))
    ir=info(np.array([Y.sum()]),np.array([D.sum()]));im=info(Y.sum(1),D.sum(1));ij=info(Y,D)
    return {'status':'diagnostic','rate_per_fb_inv':ir,'mass_per_fb_inv':im,'joint_per_fb_inv':ij,'gain_joint_over_mass':ij/im if im>0 else None,'retained_SM_fraction':float(Y.sum()/y.sum()),'note':'Observable-specific common mask, finite-difference derivative, signal only; MC derivative noise can inflate gain. Not an experimental precision or a cross-observable ranking.'}

def bin_fits(records,s,o,m):
    """Independent per-bin weighted quadratic audit; no fake off-grid samples.
    Sparse or inconsistent bins are flagged, not repaired or extrapolated.
    """
    ks=np.array(cfg('physics')['kappa3'],float)
    if not all(k in records for k in ks):return None
    Y=[];E=[];N=[]
    for k in ks:
        comp=components(records[k],s,o,m);y,mc,it,n,_=stats(comp)
        # Conservative floor for empty/low-count bins (one effective event scale).
        floor=math.sqrt(sum((sig/max(nn,1))**2 for a,sig,err,nn,W,Q in comp))
        Y.append(y);E.append(np.maximum(np.hypot(mc,it),floor));N.append(np.nan_to_num(n,nan=0))
    Y=np.array(Y);E=np.array(E);N=np.array(N);A=np.stack([np.ones_like(ks),ks,ks*ks],axis=1)
    coeff=np.full(Y.shape[1:]+(3,),np.nan);maxpull=np.full(Y.shape[1:],np.nan);flags=np.zeros(Y.shape[1:],bool)
    for i,j in np.ndindex(Y.shape[1:]):
        if np.sum(N[:,i,j]>=10)<6:continue
        e=E[:,i,j];v=Y[:,i,j];c=np.linalg.lstsq(A/e[:,None],v/e,rcond=None)[0];pull=(A@c-v)/e
        coeff[i,j]=c;maxpull[i,j]=np.max(np.abs(pull));a,b,q=c
        # Physical Cauchy bound is necessary for exact LO bin coefficients.
        flags[i,j]=a>=0 and q>=0 and b*b<=4*a*q+1e-14 and maxpull[i,j]<=5
    return {'mass_edges':m,'angular_edges':edges(o),'kappa_grid':ks,'coefficients_fb':coeff,'max_abs_pull':maxpull,'pass_mask':flags,'sampled_bin_rate_fb':Y,'sampled_bin_error_fb':E,'sampled_neff':N}

def finite_test(records,s,o,m):
    """Asimov signal-only q per inverse fb for actual generated hypotheses."""
    if 1 not in records:return []
    y,_,_,n,_=stats(components(records[1],s,o,m));out=[]
    for k in sorted(records):
        if k not in (1.9,2,3) and not (k not in cfg('physics')['kappa3'] and 1.8<k<2.5):continue
        b,_,_,bn,_=stats(components(records[k],s,o,m));ok=(n>=10)&(bn>=10)&(y>0)&(b>0)
        a=np.where(ok,y,0.);c=np.where(ok,b,0.)
        if a.sum()<=0:continue
        def q(x,z):
            v=(x>0)&(z>0);return float(2*np.sum(z[v]-x[v]+x[v]*np.log(x[v]/z[v])))
        out.append({'kappa3':k,'rate_q_per_fb_inv':q(np.array([a.sum()]),np.array([c.sum()])), 'mass_q_per_fb_inv':q(a.sum(1),c.sum(1)), 'joint_q_per_fb_inv':q(a,c),'retained_SM_fraction':float(a.sum()/y.sum()),'retained_BSM_fraction':float(c.sum()/b.sum()),'note':'Actual sample; common populated cell mask; signal-only, no backgrounds or MC-nuisance treatment.'})
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',required=True);p.add_argument('--out',required=True);p.add_argument('--pols',nargs='+',type=int,default=[80]);p.add_argument('--channels',nargs='+',choices=['CC','NC','TOTAL'],default=['TOTAL']);p.add_argument('--selections',nargs='+',choices=SELS,default=['S0','S2']);p.add_argument('--observables',nargs='+',choices=OBS,default=list(PRIMARY)+['abs_cosChi','cosPhi']);p.add_argument('--groups',nargs='+',choices=['richard','near','matched'],default=['richard','near','matched']);a=p.parse_args()
    src=Path(a.data);manifest=json.loads((src/'manifest.json').read_text());out=Path(a.out)
    if manifest['status']!='COMPLETE' or manifest['joint_signature']!=signature():raise ValueError('Incompatible or incomplete manifest')
    data=defaultdict(dict)
    for r in manifest['records']:
        f=src/r['file'];
        if sha(f)!=r['sha256']:raise ValueError('Collected checksum mismatch')
        z=read_npz(f);j=meta(z)['job'];
        if j!=r['job']:raise ValueError('Collected job identity mismatch')
        if j['pol'] in a.pols: data[(j['energy'],j['pol'],j['channel'])][j['kappa3']]=[z]
    for e,pol,c in list(data):
        if c!='CC':continue
        cc=data[e,pol,'CC'];nc=data.get((e,pol,'NC'),{});data[e,pol,'TOTAL']={k:cc[k]+nc[k] for k in cc.keys()&nc.keys()}
    out.mkdir(parents=True,exist_ok=False);summary=[]
    for (energy,pol,channel),records in sorted(data.items()):
        if channel not in a.channels or 1 not in records:continue
        endpoint=1000 if energy=='E1' else 2000
        m=np.arange(250,endpoint+1,25);slices=SLICES if energy=='E1' else np.array([250,300,400,600,900,1300,2000]);fine=np.arange(250,endpoint+1,5)
        for s in a.selections:
            fit=fit_rate(records,s);summary.append({'energy':energy,'pol':pol,'channel':channel,'selection':s,'rate_fit':fit})
            for o in a.observables:
                x=edges(o); title=f'FCC–μe | {energy} | {channel} | {s} | P={pol}% | '+LABEL[o]
                base=out/energy/channel/f'P{pol:03d}'/s/o;base.mkdir(parents=True)
                summary.append({'energy':energy,'pol':pol,'channel':channel,'selection':s,'observable':o,'information':sensitivity(records,s,o,slices),'finite_hypothesis_tests':finite_test(records,s,o,slices)})
                audit=bin_fits(records,s,o,slices)
                if audit is not None:
                    np.savez_compressed(base/'quadratic_bin_audit.npz',**audit)
                    evaluated=np.isfinite(audit['max_abs_pull']);summary[-1]['quadratic_bin_audit']={'evaluated':int(evaluated.sum()),'passed':int(audit['pass_mask'].sum()),'note':'Independent per-bin fits; sparse and failed physical/pull checks flagged. No off-grid histograms advertised as generated data.'}
                for group in a.groups:
                    if group=='richard':wanted=[-1,0,1,1.5,2,5,10]
                    elif group=='near':wanted=[.8,.9,1,1.1,1.2]
                    else:
                        # Exact supplementary generated point (if present), otherwise nearby baseline.
                        exact=[k for k in records if k not in cfg('physics')['kappa3'] and 1.8<k<2.5]
                        wanted=[1]+(sorted(exact) if exact else [1.9,2,3])
                    ks=[k for k in wanted if k in records]
                    if len(ks)<2:continue
                    d=base/group;d.mkdir();comp={k:components(records[k],s,o,m) for k in ks}
                    rate={k:stats(v) for k,v in comp.items()};shape={k:stats(v,'shape') for k,v in comp.items()};cond={k:stats(v,'conditional') for k,v in comp.items()}
                    write_table(d/'bins.csv',ks,rate,shape,cond,m,x)
                    for mode,ds in [('rate',rate),('shape',shape),('ratio',rate),('conditional_ratio',cond)]:heatmaps(ds,ds[1],ks,mode,m,x,LABEL[o],title,d/mode)
                    coarse={k:stats(components(records[k],s,o,slices),'conditional') for k in ks}
                    conditional_plots(coarse,ks,slices,x,LABEL[o],title,d/'mass_slices')
                    with (d/'mass_matched_5GeV.csv').open('w',newline='') as f:
                        wr=csv.writer(f);wr.writerow(['kappa3','x_low','x_high','BSM_density','SM_density_common_support','SM_mass_fraction_retained'])
                        fig,ax=plt.subplots(figsize=(7,4.5))
                        for k in ks:
                            z,zr,fraction=matched_shapes(records[k],records[1],s,o,fine);w=np.diff(x)
                            for i in range(len(w)):wr.writerow([k,x[i],x[i+1],z[i]/w[i],zr[i]/w[i],fraction])
                            if k!=1:ax.step((x[1:]+x[:-1])/2,divide(z,zr),where='mid',label=f'{k:g} ({fraction:.1%} support)')
                        ax.axhline(1,color='black',ls='--');ax.set(xlabel=LABEL[o],ylabel='Mass-matched BSM / SM',title=title+'\n5 GeV mass matching; diagnostic only');ax.legend(fontsize=8);save(fig,d/'mass_matched')
    write_json(out/'diagnostics.json',summary);print('Plots and diagnostics:',out)
if __name__=='__main__':main()
