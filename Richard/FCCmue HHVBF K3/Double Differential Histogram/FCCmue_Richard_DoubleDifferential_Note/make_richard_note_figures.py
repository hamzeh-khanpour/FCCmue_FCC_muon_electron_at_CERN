import zipfile, json, pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from pathlib import Path
from io import BytesIO
import argparse
parser=argparse.ArgumentParser(); parser.add_argument('--data',type=Path,default=Path('FCCmue_2D_P80_Final/P80_Main_Physics_Plots')); parser.add_argument('--out',type=Path,default=Path('FCCmue_2D_P80_Final/Richard_Note_Figures')); args=parser.parse_args(); out=args.out; out.mkdir(parents=True,exist_ok=True)
class Input:
 def read(self,name): return (args.data/name).read_bytes()
z=Input(); root=''
obs=['O_Phi','O_Theta','cosTheta','abs_cosChi']; lab=[r'O_\Phi',r'O_\Theta',r'\cos\Theta',r'|\cos\chi|']; sels=['S0','S2']; ks=[1,1.5,2,3]; col={1:'black',1.5:'#d62728',2:'#9467bd',3:'#0072b2',1.9:'#0072b2'}
plt.rcParams.update({'font.size':11,'axes.labelsize':12,'axes.titlesize':12,'xtick.direction':'in','ytick.direction':'in','xtick.top':True,'ytick.right':True,'legend.frameon':False,'axes.spines.top':True,'axes.spines.right':True,'figure.facecolor':'white','savefig.facecolor':'white'})
def read(s,o,g,f):return pd.read_csv(BytesIO(z.read(root+f'E1/TOTAL/P080/{s}/{o}/{g}/{f}')))
def data(s,o):
 a=pd.concat([read(s,o,g,'bins.csv') for g in ['richard','matched','near']]);
 # verify repeated samples agree exactly or at floating precision
 cols=['kappa3','m_low_GeV','x_low']; dups=a[a.duplicated(cols,keep=False)]; assert (dups.groupby(cols).sigma_bin_fb.agg(lambda x:x.max()-x.min())<1e-14).all(); a=a.drop_duplicates(cols)
 m=np.sort(np.unique(a[['m_low_GeV','m_high_GeV']].values)); x=np.sort(np.unique(a[['x_low','x_high']].values)); r={k:v.pivot(index='m_low_GeV',columns='x_low',values='sigma_bin_fb').sort_index().sort_index(axis=1).values for k,v in a.groupby('kappa3')}; assert all(np.isfinite(v).all() and (v>=0).all() for v in r.values()); return m,x,r
D={(s,o):data(s,o) for s in sels for o in obs}
for s in sels:
 for o in obs:
  m,x,r=D[s,o]; ref=D[s,obs[0]][2]; assert all(np.allclose(v.sum(1),ref[k].sum(1),atol=1e-13,rtol=1e-9) for k,v in r.items())

def save(fig,name):
 fig.savefig(out/(name+'.pdf'),bbox_inches='tight'); fig.savefig(out/(name+'.png'),dpi=240,bbox_inches='tight'); plt.close(fig)
base=r'FCC–$\mu e$ | $\sqrt{s}=1$ TeV | CC+NC | $P_{\mu^+}=+80\%$'
# fig 1: four columns, two hypotheses, common physical colour range
fig,ax=plt.subplots(2,4,figsize=(14,6.7),layout='constrained'); vals=[]
for o in obs:
 m,x,r=D['S0',o]; vals.extend([r[k]/np.diff(m)[:,None]/np.diff(x)[None,:] for k in [1,2]])
pos=np.concatenate([v[v>0] for v in vals]); norm=LogNorm(pos.min(),pos.max()); cmap=plt.get_cmap('viridis').copy();cmap.set_bad('#eeeeee')
for j,(o,L) in enumerate(zip(obs,lab)):
 m,x,r=D['S0',o]
 for i,k in enumerate([1,2]):
  a=ax[i,j]; v=r[k]/np.diff(m)[:,None]/np.diff(x)[None,:]; im=a.pcolormesh(x,m,np.ma.masked_less_equal(v,0),norm=norm,cmap=cmap,shading='flat'); a.set(title=rf'${L}$  |  $\kappa_3={k}$',xlabel='$'+L+'$',ylabel=r'$m_{HH}$ [GeV]' if j==0 else '',ylim=(250,1000));
fig.colorbar(im,ax=ax,label=r'$d^2\sigma/(dm_{HH}\,dX)$ [fb/GeV]',shrink=.88);fig.suptitle(base+' | S0\nAbsolute double-differential cross sections — grey: zero entries',fontsize=15);save(fig,'Fig01_absolute_heatmaps')
# figures 2-5: three mass intervals and two selections, same y-limits per column
for n,(o,L) in enumerate(zip(obs,lab),2):
 fig,ax=plt.subplots(2,3,figsize=(12,6.7),sharex=True,sharey='col'); rows=[]
 for j,(lo,hi) in enumerate([(250,300),(300,400),(400,650)]):
  for i,s in enumerate(sels):
   m,x,r=D[s,o]; a=ax[i,j]; ids=(m[:-1]>=lo)&(m[1:]<=hi); assert np.isclose(np.diff(m)[ids].sum(),hi-lo)
   for k in ks:
    v=r[k][ids].sum(0)/((hi-lo)*np.diff(x)); assert np.isclose((v*np.diff(x)).sum()*(hi-lo),r[k][ids].sum(),rtol=1e-11,atol=1e-14);a.stairs(v,x,baseline=None,color=col[k],lw=2 if k==1 else 1.5,label=rf'$\kappa_3={k:g}$')
   a.set(xlim=(x[0],x[-1]),ylim=(0,None),xlabel='$'+L+'$' if i==1 else '',title=f'{lo}–{hi} GeV' if i==0 else '',ylabel=rf'$d^2\sigma/(dm_{{HH}}\,d{L})$ [fb/GeV]' if j==0 else '');a.grid(alpha=.15); a.text(.03,.94,s,transform=a.transAxes,va='top',fontweight='bold');a.ticklabel_format(axis='y',style='sci',scilimits=(-2,2))
 handles,labels=ax[0,0].get_legend_handles_labels();fig.legend(handles,labels,ncol=4,loc='upper center',bbox_to_anchor=(.5,.9));fig.suptitle(base+'\n'+rf'Absolute mass-bin-averaged distribution in ${L}$',fontsize=15);fig.tight_layout(rect=(0,0,1,.84));save(fig,f'Fig0{n}_{o}_mass_slices')
# fig6: mass matched actual CSV; support and TV
fig,ax=plt.subplots(2,4,figsize=(14,6.5),sharex='col'); tv={}; support={}
for j,(o,L) in enumerate(zip(obs,lab)):
 for i,s in enumerate(sels):
  a=ax[i,j]; t=read(s,o,'matched','mass_matched_5GeV.csv');
  for k,c in [(1.9,'#0072b2'),(2,'#d55e00'),(3,'#009e73')]:
   v=t[t.kappa3==k].sort_values('x_low'); x=np.r_[v.x_low.values,v.x_high.values[-1]]; b=v.BSM_density.values; sm=v.SM_density_common_support.values; sup=v.SM_mass_fraction_retained.values[0]; assert np.isclose(b@np.diff(x),1) and np.isclose(sm@np.diff(x),1);tv[s,o,k]=float(.5*np.abs(b-sm)@np.diff(x));support[s,o,k]=float(sup);a.stairs(np.divide(b,sm,out=np.full_like(b,np.nan),where=sm>0),x,baseline=None,lw=1.6,color=c,label=rf'$\kappa_3={k}$');
  a.axhline(1,color='black',linestyle='--',lw=1);a.set(xlim=(x[0],x[-1]),xlabel='$'+L+'$' if i==1 else '',ylabel='Mass-matched BSM / SM' if j==0 else '',title='$'+L+'$' if i==0 else '');a.text(.04,.94,s,transform=a.transAxes,va='top',fontweight='bold');a.grid(alpha=.15)
 # shared y range between S0/S2 of same observable; avoid range implying equivalence across columns
 lo=min(a.get_ylim()[0] for a in ax[:,j]);hi=max(a.get_ylim()[1] for a in ax[:,j]);
 for a in ax[:,j]:a.set_ylim(max(0,lo),hi)
handles,labels=ax[0,0].get_legend_handles_labels();fig.legend(handles,labels,ncol=3,loc='upper center',bbox_to_anchor=(.5,.90));fig.suptitle(base+'\n5 GeV mass matching — normalized angular shape ratios (diagnostic)',fontsize=15);fig.tight_layout(rect=(0,0,1,.84));save(fig,'Fig06_mass_matched')
# fig7: fitted rates, sample points from available exported groups
j=json.loads(z.read(root+'diagnostics.json')); fig,ax=plt.subplots(figsize=(8,4.7),layout='constrained'); xx=np.linspace(0,3.2,400)
for s,c in [('S0','#0072b2'),('S2','#d55e00')]:
 f=next(v['rate_fit'] for v in j if v['selection']==s and 'rate_fit' in v);a,b,c2=f['coefficients_fb']; pred=lambda k:a+b*k+c2*k*k; mk=f['matched_kappa']; mn=f['minimum_kappa']; ax.plot(xx,pred(xx),color=c,label=f'{s}: quadratic fit');r=D[s,obs[0]][2]; kk=np.array(sorted(k for k in r if 0<=k<=3.2));ax.scatter(kk,[r[k].sum() for k in kk],s=20,facecolors='none',edgecolors=c,label=f'{s}: MC benchmarks');ax.hlines(pred(1),1,mk,color=c,linestyle='--',lw=1);ax.scatter([1,mk],[pred(1)]*2,color=c,s=32,zorder=4);ax.annotate(f'{mk:.3f}',(mk,pred(1)),xytext=(8,8),textcoords='offset points',color=c); print(s,f)
ax.axvline(1,color='grey',ls=':',lw=1);ax.set(xlabel=r'$\kappa_3$',ylabel=r'$\sigma(hh\to 4b)$ [fb]',xlim=(0,3.2),ylim=(0,None));ax.grid(alpha=.15);ax.legend(ncol=2,fontsize=9);ax.set_title(base+'\nRate degeneracy — fitted equal-rate points are not generated samples');save(fig,'Fig07_rate_degeneracy')
print('TV at k=2',[(s,o,tv[s,o,2],support[s,o,2]) for s in sels for o in obs]);print('min support',min(support.values()))
for s in sels:
 m,x,r=D[s,obs[0]]; print(s,[(k,float(r[k].sum()),float(r[k][m[1:]<=350].sum()/r[k].sum())) for k in ks]);
print('Done')
