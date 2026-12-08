"""Offline FCC-mue absolute joint cross sections, using original exported CSVs."""
import argparse, csv, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.ticker import MaxNLocator
LABEL={'O_Phi':r'O_\Phi','O_Theta':r'O_\Theta','cosTheta':r'\cos\Theta','cosChi':r'\cos\chi','abs_cosChi':r'|\cos\chi|'}
GROUP={'richard':[-1,0,1,1.5,2,5,10],'near':[.8,.9,1,1.1,1.2],'matched':[1,1.9,2,3]}
SLICES=[250,300,350,400,500,650,1000]
COLORS=['#0072B2','#E69F00','#009E73','#D55E00','#CC79A7','#8C564B','#56B4E9']
def check(ok,msg):
    if not ok: raise ValueError(msg)
def read(path):
    with path.open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def load(path,ks):
    rows=read(path);m=np.array(sorted({float(r[c]) for r in rows for c in ('m_low_GeV','m_high_GeV')}));x=np.array(sorted({float(r[c]) for r in rows for c in ('x_low','x_high')}))
    check(np.array_equal(m,np.arange(250,1001,25)) and np.allclose(np.diff(x),.05),f'{path}: wrong binning')
    check(set(float(r['kappa3']) for r in rows)==set(ks),f'{path}: wrong couplings')
    rate={k:np.full((len(m)-1,len(x)-1),np.nan) for k in ks}
    for r in rows:
        k=float(r['kappa3']);i=np.searchsorted(m,float(r['m_low_GeV']));j=np.searchsorted(x,float(r['x_low']));v=float(r['sigma_bin_fb']);d=float(r['dsigma_dm_dx_fb_per_GeV'])
        check(i<len(m)-1 and j<len(x)-1 and m[i+1]==float(r['m_high_GeV']) and x[j+1]==float(r['x_high']),f'{path}: wrong edges')
        check(np.isnan(rate[k][i,j]) and np.isfinite(v) and v>=0 and np.isclose(d,v/((m[i+1]-m[i])*(x[j+1]-x[j])),rtol=1e-10,atol=1e-14),f'{path}: duplicate or invalid bin')
        rate[k][i,j]=v
    check(all(np.isfinite(v).all() for v in rate.values()),f'{path}: missing bins')
    return m,x,rate

def matched(path,ks,x):
    rows=read(path);out={}
    for k in ks:
        rr=sorted([r for r in rows if float(r['kappa3'])==k],key=lambda r:float(r['x_low']))
        check(len(rr)==len(x)-1 and np.allclose([float(r['x_low']) for r in rr],x[:-1]) and np.allclose([float(r['x_high']) for r in rr],x[1:]),f'{path}: matched edges differ')
        a=np.array([float(r['BSM_density']) for r in rr]);b=np.array([float(r['SM_density_common_support']) for r in rr]);f=np.array([float(r['SM_mass_fraction_retained']) for r in rr])
        check(np.isfinite(a).all() and np.isfinite(b).all() and np.all(a>=0) and np.all(b>=0) and np.allclose(f,f[0]) and 0<f[0]<=1.00000001 and np.isclose(a@np.diff(x),1) and np.isclose(b@np.diff(x),1),f'{path}: invalid matched densities')
        out[k]=(np.divide(a,b,out=np.full_like(a,np.nan),where=b>0),float(f[0]))
    return out

def save(fig,base,dpi):
    fig.savefig(base.with_suffix('.pdf'),bbox_inches='tight');fig.savefig(base.with_suffix('.png'),dpi=dpi,bbox_inches='tight');plt.close(fig)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--groups',nargs='+',choices=GROUP,default=['richard']);p.add_argument('--selections',nargs='+',choices=['S0','S2'],default=['S0','S2']);p.add_argument('--observables',nargs='+',choices=LABEL,default=['O_Phi','O_Theta','cosTheta','cosChi']);p.add_argument('--dpi',type=int,default=200);p.add_argument('--slice-scale',choices=['log','linear'],default='log');p.add_argument('--check-only',action='store_true');a=p.parse_args()
    plt.rcParams.update({'font.size':11,'axes.labelsize':12,'xtick.direction':'in','ytick.direction':'in','xtick.top':True,'ytick.right':True,'legend.frameon':False,'pdf.fonttype':42})
    jobs=[];audit=[]
    for s in a.selections:
        for g in a.groups:
            ref=None
            for o in a.observables:
                src=a.data/'E1'/'TOTAL'/'P080'/s/o/g;ks=GROUP[g];m,x,r=load(src/'bins.csv',ks);ma=matched(src/'mass_matched_5GeV.csv',ks,x)
                if ref is None:ref={k:r[k].sum(1) for k in ks}
                else:
                    for k in ks:check(np.allclose(ref[k],r[k].sum(1),rtol=1e-8,atol=1e-12),f'{src}: mass projection differs')
                if o=='cosChi' and x[0]<0:
                    neg=x[1:]<=1e-12
                    if all(np.all(v[:,neg]==0) for v in r.values()):
                        j=int(neg.sum());x=x[j:];r={k:v[:,j:] for k,v in r.items()};ma={k:(v[j:],f) for k,(v,f) in ma.items()}
                jobs.append((s,g,o,ks,m,x,r,ma))
    print(f'PASS: {len(jobs)} input groups, bin densities and mass projections validated.',flush=True)
    if a.check_only:return
    check(not a.out.exists(),f'Output already exists: {a.out}');a.out.mkdir(parents=True)
    for s,g,o,ks,m,x,r,ma in jobs:
        dest=a.out/'E1'/'TOTAL'/'P080'/s/o/g;dest.mkdir(parents=True);d={k:r[k]/np.diff(m)[:,None]/np.diff(x)[None,:] for k in ks};lab='$'+LABEL[o]+'$';ylabel=r'$\mathrm{d}^2\sigma/(\mathrm{d}m_{HH}\,\mathrm{d}'+LABEL[o]+r')$ [fb/GeV]';title=r'FCC–$\mu e$ | $\sqrt{s}=1$ TeV | CC+NC | '+s+r' | $P_{\mu^+}=+80\%$';nc=4 if len(ks)>5 else 3 if len(ks)==5 else 2;nr=(len(ks)+nc-1)//nc;colors={k:'black' if k==1 else COLORS[i] for i,k in enumerate(ks)};colors.update({-1:'tab:blue',0:'tab:orange',1:'black',1.5:'tab:red',2:'tab:purple',5:'tab:brown',10:'tab:pink'} if g=='richard' else {})
        # A: shared logarithmic colour scale; no interpolation.
        pos=np.concatenate([v[v>0] for v in d.values()]);norm=LogNorm(vmin=float(pos.min()),vmax=float(pos.max()));cmap=plt.get_cmap('viridis').copy();cmap.set_bad('#eeeeee')
        fig,axs=plt.subplots(nr,nc,figsize=(3.4*nc+1,3.2*nr),sharex=True,sharey=True,squeeze=False,constrained_layout=True)
        for ax,k in zip(axs.flat,ks):
            im=ax.pcolormesh(x,m,np.ma.masked_less_equal(d[k],0),cmap=cmap,norm=norm,shading='flat');ax.set(title=rf'$\kappa_3={k:g}$',xlabel=lab,ylabel=r'$m_{HH}$ [GeV]');ax.tick_params(labelbottom=True,labelleft=True)
        for ax in list(axs.flat)[len(ks):]:ax.set_visible(False)
        fig.colorbar(im,ax=list(axs.flat)[:len(ks)],label=ylabel,shrink=.86);fig.suptitle(title+'\nAbsolute joint cross section (grey: zero entries)');save(fig,dest/'A_absolute_heatmaps',a.dpi)
        # B: piecewise constant 3D surfaces; independent vertical scales.
        fig=plt.figure(figsize=(3.9*nc,3.65*nr+.5));M,X=np.meshgrid(np.repeat(m,2)[1:-1],np.repeat(x,2)[1:-1],indexing='ij')
        for i,k in enumerate(ks):
            ax=fig.add_subplot(nr,nc,i+1,projection='3d');Z=np.repeat(np.repeat(d[k],2,axis=0),2,axis=1);surf=ax.plot_surface(M,X,Z,cmap='viridis',rstride=1,cstride=1,linewidth=0,antialiased=False,shade=False);surf.set_rasterized(True);ax.set(xlabel=r'$m_{HH}$ [GeV]',ylabel=lab,zlabel='',title=rf'$\kappa_3={k:g}$',xlim=(m[0],m[-1]),ylim=(x[0],x[-1]),zlim=(0,float(d[k].max())*1.04));ax.zaxis.set_major_locator(MaxNLocator(4));ax.view_init(elev=27,azim=-122);ax.tick_params(labelsize=8);ax.zaxis.labelpad=1
        fig.suptitle(title+'\n'+ylabel+' — vertical axis, individual linear scales');fig.subplots_adjust(top=.85,wspace=.3,hspace=.2);save(fig,dest/'B_absolute_surfaces',a.dpi)
        # C: exact bin sums divided by both bin widths.
        fig,axs=plt.subplots(2,3,figsize=(14.5,8),sharex=True);rows=[]
        for ax,lo,hi in zip(axs.flat,SLICES[:-1],SLICES[1:]):
            idx=(m[:-1]>=lo)&(m[1:]<=hi);check(np.isclose(np.diff(m)[idx].sum(),hi-lo),'Slice edges not aligned')
            for k in ks:
                v=r[k][idx,:].sum(0)/((hi-lo)*np.diff(x));check(np.isclose(np.sum(v*np.diff(x))*(hi-lo),r[k][idx,:].sum(),rtol=1e-12,atol=1e-14),'Slice closure failed');ax.stairs(np.where(v>0,v,np.nan) if a.slice_scale=='log' else v,x,baseline=None,color=colors[k],linewidth=2 if k==1 else 1.4,label=f'{k:g}');rows.extend((k,lo,hi,l,h,y) for l,h,y in zip(x[:-1],x[1:],v))
            ax.set(title=rf'${lo}\leq m_{{HH}}<{hi}$ GeV',xlabel=lab,ylabel=ylabel,yscale=a.slice_scale,xlim=(x[0],x[-1]));ax.grid(alpha=.15);ax.tick_params(labelbottom=True)
        handles,labels=axs.flat[0].get_legend_handles_labels();fig.legend(handles,labels,title=r'$\kappa_3$',loc='upper center',bbox_to_anchor=(.5,.91),ncol=len(ks));fig.suptitle(title+'\nMass-bin-averaged absolute joint cross sections'+(' (zero bins omitted on log axes)' if a.slice_scale=='log' else ''));fig.tight_layout(rect=(0,0,1,.85));save(fig,dest/'C_absolute_mass_slices',a.dpi)
        with (dest/'C_absolute_mass_slices.csv').open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f);w.writerow(['kappa3','m_low_GeV','m_high_GeV','x_low','x_high','dsigma_dm_dx_fb_per_GeV']);w.writerows(rows)
        # D: use original fine mass-matched densities, never approximate from 25 GeV cells.
        fig,ax=plt.subplots(figsize=(8,5.3),constrained_layout=True)
        for k in ks:
            if k!=1:
                v,f=ma[k];ax.stairs(v,x,baseline=None,label=f'{k:g} ({f:.2%} support)',color=colors[k],linewidth=1.5)
        ax.axhline(1,color='black',linestyle='--',label='SM reference');ax.set(xlabel=lab,ylabel='Mass-matched BSM / SM',title=title+'\n5 GeV mass matching — shape diagnostic only',xlim=(x[0],x[-1]));ax.legend(title=r'$\kappa_3$',fontsize=9,ncol=2);ax.grid(alpha=.15);save(fig,dest/'D_mass_matched_ratios',a.dpi)
        for k in ks:
            sig=float(r[k].sum());integ=float(np.sum(d[k]*np.diff(m)[:,None]*np.diff(x)[None,:]));check(np.isclose(sig,integ,rtol=1e-12,atol=1e-14),'Joint integral failed');audit.append(dict(selection=s,group=g,observable=o,kappa3=k,integrated_sigma_fb=sig,density_integral_fb=integ,mass_matched_SM_support=ma[k][1]))
        print(f'PASS {s} {o} {g}: 4 PDF + 4 PNG; mass-slice and joint closure',flush=True)
    (a.out/'validation.json').write_text(json.dumps(dict(status='PASS',figures_per_format=4*len(jobs),notes=['CSV densities and projections checked; no event-level revalidation.','No uncertainty bands: cross-bin covariance not available in CSV.','Sparse positive bins shown; not significance plots.','3D panels have independent z scales.','Mass-matched ratios from original 5 GeV diagnostic CSV; support may differ by hypothesis.'],records=audit),indent=2),encoding='utf-8')
    print(f'COMPLETE: {4*len(jobs)} PDF and {4*len(jobs)} PNG figures in {a.out}')
if __name__=='__main__':main()
