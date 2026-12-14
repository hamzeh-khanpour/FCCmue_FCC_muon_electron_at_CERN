"""Regenerate vector plots from the verified P0 payload; no event production."""
from pathlib import Path
import json, csv, re, math, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.colors import LogNorm
from matplotlib.ticker import MaxNLocator
from matplotlib import rcParams
P=Path; root=P(__file__).resolve().parents[1]; d=json.loads((root/'numerical_data/p0_payload.json').read_text()); ids=['SIG','A01','A02','A05','A06','A07','A08']; names=['SM HH','A01 FULL','A02 EW',r'A05 $Hb\bar b$','A06 HZ','A07 ZZ',r'A08 $Zb\bar b$']; colors=['#0072B2','#171717','#009E73','#D89000','#55A8D8','#8954B2','#C74D00']; ls=['-','-','--','-.','--',':','-.']; catalog=d['data']; slices=d['slices']; reg=[]
rcParams.update({'font.family':'serif','font.serif':['DejaVu Serif'],'mathtext.fontset':'stix','font.size':9,'axes.labelsize':10,'axes.titlesize':10,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'pdf.fonttype':42,'axes.linewidth':.75,'axes.spines.top':True,'axes.spines.right':True,'figure.facecolor':'white','savefig.facecolor':'white','axes.grid':False})
label=lambda o,i=0:o['label'][i].replace(r'\overline m_H',r'\overline{m}_H')+(' ['+o['unit'][i].replace('²',r'$^2$')+']' if o['unit'][i] else '')
legend=[Line2D([0],[0],color=c,linestyle=l,lw=1.6 if i==0 else 1.15,label=n) for i,(c,l,n) in enumerate(zip(colors,ls,names))]
focus=d['plotting']['display_ranges']; zoom=d['plotting']['zoom_ranges'];
# Keep all main 1D data in original bins. Norm and abs uncertainties stored as density errors.
def save(fig, rel, keys='', norm='', samples=None, selection='PL00', note='', png=True):
 p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);fig.savefig(p,bbox_inches=None); 
 if png:fig.savefig(p.with_suffix('.png'),dpi=300,bbox_inches=None)
 plt.close(fig);reg.append({'file':rel,'observable_keys':keys,'polarization':'n/a' if selection in ['external','theory'] else 'P0','energy':'LHC Run 2' if selection=='external' else 'n/a' if selection=='theory' else 'E1 1 TeV','selection':selection,'normalization':norm,'samples':','.join(ids if samples is None else samples),'source':'PRL 137 131803 (2026) Table I' if selection=='external' else 'analytic potential' if selection=='theory' else 'historical signal scan_points.csv / verified payload' if selection=='historical scan' else 'verified p0_payload.json / recovered v1.2.1','note':note})
def hist(ax,key,norm=True,log=False,foc=True,subset=ids,sl=False,mark=True):
 o=(slices if sl else catalog)[key]; e=np.array(o['axes'][0]);w=np.diff(e);vals=[];xmin,xmax=e[0],e[-1]
 base=key.split('_',1)[1] if sl else key
 if foc and base in focus:xmin,xmax=focus[base]
 if foc and base=='m4b':xmin,xmax=0,1000
 if foc and base=='eta_b':xmin,xmax=-6,5
 if foc and base in ['m1_centered','m2_centered']:xmin,xmax=e[0],e[-1]
 for s in subset:
  i=ids.index(s);r=o['groups'][s];v=np.array(r['v']);S=r['inrange'];y=v/w/(S if norm and S>0 else 1);err=np.array(r['normErr'] if norm else r['absErr']);
  if norm and S<=0:continue
  # zero bins are discontinuities on log axes; not replaced by pseudocounts
  yy=np.where(y>0,y,np.nan) if log else y
  ax.stairs(yy,e,color=colors[i],linestyle=ls[i],linewidth=1.65 if i==0 else 1.05,baseline=None,zorder=4 if i==0 else 2)
  pos=y>0;lo=y-err;hi=y+err
  if log:lo=np.where(lo>0,lo,np.nan);hi=np.where(pos,hi,np.nan)
  ax.fill_between(e,np.r_[lo,lo[-1]],np.r_[hi,hi[-1]],step='post',color=colors[i],alpha=.10,linewidth=0,zorder=1)
  vals.extend(y[(e[:-1]<xmax)&(e[1:]>xmin)&pos].tolist())
 ax.set_xlim(xmin,xmax);ax.set_xlabel(label(o));
 u=o['unit'][0].replace('²',r'$^2$');ax.set_ylabel(('Unit-area density' if norm else r'$d\sigma/dx$ [fb'+('/'+u if u else '')+']'))
 if norm and u:ax.set_ylabel('Unit-area density ['+u+r'$^{-1}$]') if '²' not in o['unit'][0] else ax.set_ylabel(r'Unit-area density [GeV$^{-2}$]')
 if log:
  ax.set_yscale('log');ax.set_ylim(max(min(vals)*.45,1e-13) if vals else 1e-10,max(vals)*2.5 if vals else 1)
 else:ax.set_ylim(bottom=0,top=max(vals)*1.15 if vals else 1)
 ax.tick_params(direction='in',top=True,right=True);ax.xaxis.set_major_locator(MaxNLocator(5));ax.grid(axis='y',alpha=.13)
 if mark:
  m={'m1':[91.188,125],'m2':[91.188,125],'m1_centered':[91.188,125],'m2_centered':[91.188,125],'m1_zoom':[91.188,125],'m2_zoom':[91.188,125],'m4b':[250],'min_mbb':[20],'min_dr':[.4],'pt_b4':[20],'max_abs_eta':[5],'DHZ_minus_DHH':[0],'DZZ_minus_DHH':[0]}.get(base,[])
  for x in m:
   if xmin<x<xmax:ax.axvline(x,color='.55',linestyle=':',lw=.8,zorder=0)
 if sl:
  i=int(key[1:key.index('_')]);a,b=d['massSlices'][i:i+2];ax.set_title(f'{a}–{b} GeV')
  missing=[names[ids.index(s)] for s in subset if norm and o['groups'][s]['inrange']<=0]
  if missing:ax.text(.02,.97,'Zero area: '+', '.join(missing),transform=ax.transAxes,va='top',fontsize=7,color='.4')

def top(fig,s='P0 | PL00 | 1 TeV | LO partons'):fig.text(.5,.985,s,ha='center',va='top',fontsize=9,color='#0B7A53',fontweight='bold')
def panel(keys,rel,modes=None,sub=ids,sl=False):
 n=len(keys);modes=modes or [(True,False,True)]*n;fig,axs=plt.subplots(1,n,figsize=(5.0,2.77),squeeze=False);fig.subplots_adjust(left=.125,right=.975,bottom=.30,top=.855,wspace=.50 if n>1 else .25);top(fig)
 for i,(k,(norm,log,foc)) in enumerate(zip(keys,modes)):
  hist(axs[0,i],k,norm,log,foc,sub,sl);axs[0,i].set_title(('Normalized' if norm else 'Absolute')+(' • log' if log else ' • linear') if len(set(keys))==1 and not sl else ('Normalized' if norm else 'Absolute') if not sl else axs[0,i].get_title(),fontsize=9)
 fig.legend(handles=[legend[ids.index(s)] for s in sub],loc='lower center',bbox_to_anchor=(.5,.015),ncol=4,frameon=False,columnspacing=.8,handlelength=1.8,fontsize=7.8)
 save(fig,rel,','.join(keys),';'.join(('unit area' if a else 'absolute')+(' log' if b else ' linear') for a,b,c in modes),sub,note='Original bins; bands = combined MC + integration error, covariance-aware unit-area errors; focused range not renormalized.')
# gallery: every 1D definition in both modes, original bins
for k,o in catalog.items():
 if len(o['axes'])==1:panel([k,k],f'figures/gallery/{k}.pdf',[(True,False,True),(False,True,False)])
print('82 one-dimensional figures generated',flush=True)
# additional panels used in the deck, each 2 distinct observables
pairs={'bottom_pt12':['pt_b1','pt_b2'],'bottom_pt34':['pt_b3','pt_b4'],'acceptance':['eta_b','max_abs_eta'],'continuum_all':['min_m_pair_all6','all_dr'],'resonance_mass':['m1_centered','m2_centered'],'mass_original':['m1_zoom','m2_zoom'],'Hkin_pt':['pt_H1','pt_H2'],'Hkin_y':['y_H1','y_H2'],'global':['HT','y4b'],'HHsep':['dr_HH','dphi_HH'],'recoil':['ptmiss','m_recoil'],'recoil_extra':['missing_energy','y_nunu'],'scores':['DHH','DHZ'],'score_diffs':['DHZ_minus_DHH','DZZ_minus_DHH'],'angular_raw':['O_Phi','O_Theta'],'angular_norm':['cosTheta','abs_coschi'],'helicity':['abs_cos_theta1_star','abs_cos_theta2_star'],'angular_extra':['cosPhi','phi_planes_signed'],'energy12':['energy_b1','energy_b2'],'energy34':['energy_b3','energy_b4'],'eta12':['eta_b1','eta_b2'],'eta34':['eta_b3','eta_b4'],'pairing_extra':['pairing_gap_HH','mass_asymmetry_HH'],'mass_extra':['mean_mH','max_mass_deviation_H'],'pair_mass':['max_mbb','m_pair_all'],'sep_extra':['max_dr','dr_HH'],'Hkin_other':['dy_HH','pt_asymmetry_HH'],'DZZ_Z':['DZZ','min_Z_mass_distance'],'signed_angles':['coschi','cos_theta1_star'],'signed_angles2':['cos_theta2_star','abs_O_Phi'],'global_extra':['energy4b','pt4b'],'Hkin_E':['energy_H1','energy_H2']}
for name,keys in pairs.items():panel(keys,f'figures/panels/{name}.pdf')
# double differential gallery and selected panels. Show physical bin area, common norm.
def heat(key,sub,rel,absolute=False,gallery=False):
 o=catalog[key];xe,ye=map(np.asarray,o['axes']);area=np.outer(np.diff(xe),np.diff(ye));vs=[]
 for s in sub:
  r=o['groups'][s];v=np.array(r['v']).reshape(area.shape)/area;v=v if absolute else v/r['inrange'] if r['inrange'] else np.zeros_like(v);vs.append(v)
 pos=np.concatenate([v[v>0] for v in vs]);vmax=pos.max();vmin=pos.min();norm=LogNorm(vmin=max(vmin,vmax*1e-8),vmax=vmax)
 nc=4 if gallery else len(sub);nr=math.ceil(len(sub)/nc);fig,axs=plt.subplots(nr,nc,figsize=(10,5.6) if gallery else (5.0,2.77),squeeze=False);fig.subplots_adjust(left=.095,right=.87,bottom=.25 if not gallery else .19,top=.84,wspace=.53,hspace=.55);top(fig)
 for j,(s,v) in enumerate(zip(sub,vs)):
  a=axs.flat[j];im=a.pcolormesh(xe,ye,np.ma.masked_less_equal(v.T,0),cmap='viridis',norm=norm,shading='flat',rasterized=False);a.set_title(names[ids.index(s)],fontsize=9);a.set_xlabel(label(o));a.set_ylabel(label(o,1));a.tick_params(labelsize=7,direction='in');a.xaxis.set_major_locator(MaxNLocator(4));a.yaxis.set_major_locator(MaxNLocator(4))
  if key=='m1__m2':a.set_xlim(0,200);a.set_ylim(0,200);a.add_patch(plt.Rectangle((110,110),20,20,fill=False,ec='#C74D00',lw=1,ls='--'));a.axvline(91.188,ls=':',lw=.6,c='.6');a.axhline(91.188,ls=':',lw=.6,c='.6')
  if key=='min_mbb__min_dr':a.set_xlim(0,160);a.set_ylim(0,4);a.axvline(20,ls=':',lw=.7,c='red');a.axhline(.4,ls=':',lw=.7,c='red')
  if key.startswith('m4b__'):a.axvline(250,ls=':',lw=.7,c='red')
  if key=='DHZ_minus_DHH__DZZ_minus_DHH':a.set_xlim(-10000,10000);a.set_ylim(-10000,10000);a.axvline(0,ls='--',lw=.8,c='red');a.axhline(0,ls='--',lw=.8,c='red')
 for a in list(axs.flat)[len(sub):]:a.axis('off')
 cax=fig.add_axes([.90,.23,.025,.59]);cb=fig.colorbar(im,cax=cax);cb.ax.tick_params(labelsize=7);cb.ax.set_title('fb/area' if absolute else 'Density',fontsize=7,pad=3)
 fig.text(.5,.025,('Absolute' if absolute else 'Unit-area')+' density per bin area; shared log scale; white = zero weight.',ha='center',fontsize=8)
 save(fig,rel,key,'absolute density' if absolute else 'unit-area density',sub,note='Physical bin widths; common scale; original binning; 2D numerical uncertainties in payload. White denotes zero observed weight.' + (' Focused score range ±10000 GeV²; full in-range normalization.' if key=='DHZ_minus_DHH__DZZ_minus_DHH' else ''))
for k,o in catalog.items():
 if len(o['axes'])==2:heat(k,ids,f'figures/gallery/{k}.pdf',gallery=True)
print('30 two-dimensional gallery figures generated',flush=True)
core2=['m1__m2','min_mbb__min_dr','pt_b4__min_mbb','pt_b4__min_dr','m4b__O_Phi','m4b__O_Theta','m4b__cosTheta','m4b__abs_coschi','DHZ_minus_DHH__DZZ_minus_DHH']
for k in core2:heat(k,['SIG','A01'],f'figures/panels/2D_{k}.pdf',absolute=(k=='min_mbb__min_dr'))
heat('m1__m2',['SIG','A05'],'figures/panels/2D_mass_overlap.pdf');heat('m1__m2',['A06','A07'],'figures/panels/2D_mass_Z.pdf');heat('m1__m2',['A02','A08'],'figures/panels/2D_mass_EW_Zbb.pdf');heat('m4b__O_Phi',['SIG','A05'],'figures/panels/2D_ang_overlap.pdf')
# mass slices: main comparison in 3 intervals, and all 9 angular definitions x seven in gallery
for k in ['O_Phi','O_Theta','cosTheta','abs_coschi','cosPhi','coschi','phi_planes_signed','abs_cos_theta1_star','abs_cos_theta2_star']:
 fig,axs=plt.subplots(2,4,figsize=(10,5.5));fig.subplots_adjust(left=.075,right=.975,bottom=.15,top=.88,hspace=.65,wspace=.42);top(fig,'P0 | PL00 | normalized within mass interval')
 for i,a in enumerate(axs.flat):
  if i==7:a.axis('off');continue
  hist(a,'R'+str(i)+'_'+k,True,False,False,ids,True,False)
 fig.legend(handles=legend,loc='lower center',bbox_to_anchor=(.5,.015),ncol=7,frameon=False,fontsize=8);save(fig,f'figures/gallery/slices_{k}.pdf',k,'slice unit area',ids,note='Seven stored mass intervals. Zero area undefined; no invented shape.')
for k in ['O_Phi','O_Theta','cosTheta','abs_coschi']:
 panel(['R1_'+k,'R2_'+k],f'figures/panels/slice_{k}_low.pdf',sub=['SIG','A01','A05'],sl=True)
 panel(['R3_'+k,'R4_'+k],f'figures/panels/slice_{k}_high.pdf',sub=['SIG','A01','A05'],sl=True)
# Potential, external limits, historical scan
fig,ax=plt.subplots(figsize=(4.8,2.65));fig.subplots_adjust(left=.16,right=.97,bottom=.21,top=.87);x=np.linspace(-.75,.75,401)
for k,c in [(-1,'#C74D00'),(0,'#777777'),(1,'#0072B2'),(2,'#009E73')]:ax.plot(x,x*x+k*x**3+x**4/4,label=rf'$\kappa_3={k}$',color=c,lw=1.8)
ax.axhline(0,c='.6',lw=.6);ax.axvline(0,c='.6',ls=':',lw=.7);ax.set(xlabel=r'$h/v$',ylabel=r'$V/(m_H^2v^2/2)$');ax.legend(ncol=2,frameon=False,loc='upper center');ax.set_title('Local cubic deformation at fixed quartic');save(fig,'figures/studies/potential.pdf','Higgs potential','illustration',[],selection='theory',note='Analytic illustration; not global vacuum-stability analysis.')
lims={'lambda':{'obs':[[-1.3,7.2],[-1.4,6.6],[-.71,6.1]],'exp':[[-1.7,7.2],[-2.2,8],[-1.3,6.7]]},'2V':{'obs':[[.57,1.5],[.66,1.4],[.73,1.3]],'exp':[[.41,1.7],[.63,1.4],[.66,1.4]]}}
fig,axs=plt.subplots(1,2,figsize=(5,2.6));fig.subplots_adjust(left=.20,right=.97,bottom=.24,top=.86,wspace=.48)
for ax,(k,v) in zip(axs,lims.items()):
 for i,(ob,ex) in enumerate(zip(v['obs'],v['exp'])):
  y=2-i;ax.plot(ob,[y+.10]*2,c=colors[i],lw=3,solid_capstyle='round');ax.plot(ex,[y-.10]*2,c=colors[i],lw=1.3,ls='--');ax.scatter(ob,[y+.10]*2,c=colors[i],s=9)
 ax.axvline(1,c='#009E73',ls=':',lw=1);ax.set_yticks([2,1,0],['ATLAS','CMS','Joint']);ax.set_ylim(-.5,2.5);ax.set_xlabel(r'$\kappa_\lambda$' if k=='lambda' else r'$\kappa_{2V}$');ax.grid(axis='x',alpha=.15)
fig.legend(handles=[Line2D([0],[0],lw=3,c='k',label='Observed'),Line2D([0],[0],lw=1.5,c='k',ls='--',label='Expected')],loc='lower center',bbox_to_anchor=(.5,.01),ncol=2,frameon=False);fig.suptitle('Matched Run-2 95% CL intervals',fontsize=10);save(fig,'figures/studies/lhc_limits.pdf','LHC intervals','95% CL',[],selection='external',note='Table I; one coupling varied at a time; expected intervals assume SM HH.')
histdata=sorted(d['historical'],key=lambda x:x['kappa3']);x=np.array([r['kappa3'] for r in histdata]);y=np.array([r['sigma_fb'] for r in histdata]);err=np.array([r['sigma_mc_err_fb'] for r in histdata]);A,B,C=d['fit']['coefficients_fb'];km=d['fit']['kappa_min'];ka=d['fit']['kappa_equal_SM'];f=lambda t:A+B*t+C*t*t
for name,xlim,br in [('scan_full',[-10,10],1),('scan_zoom',[-1,4],1),('scan_4b',[-1,4],.338724)]:
 fig,ax=plt.subplots(figsize=(4.9,2.75));fig.subplots_adjust(left=.16,right=.97,bottom=.20,top=.88);xx=np.linspace(*xlim,401);ax.axvspan(-.71,6.1,color='#009E73',alpha=.06);ax.plot(xx,f(xx)*br,c=colors[0],lw=1.8,label='Weighted quadratic fit');ax.errorbar(x,y*br,yerr=err*br,fmt='o',ms=2.7,c=colors[0],elinewidth=.8,label='Historical MC');ax.axhline(f(1)*br,c='#C74D00',ls='--',lw=.9);ax.scatter([1,ka],[f(1)*br]*2,c='#C74D00',s=30,zorder=5);ax.scatter([km],[f(km)*br],c='#009E73',s=30,zorder=5);ax.set(xlim=xlim,ylim=(0,12*br if name=='scan_full' else .65*br),xlabel=r'$\kappa_3$',ylabel=r'$\sigma$ [fb]');ax.legend(loc='upper right',frameon=False,fontsize=8);ax.set_title('Historical P0 integration | 1 TeV'+(' | external BR²' if br<1 else ' | stable HH'));save(fig,f'figures/studies/{name}.pdf','kappa3','stable HH' if br==1 else 'HH to 4b external BR squared',['SIG'],selection='historical scan',note='23 direct integration points, 30k events each; shaded observed joint LHC interval; integration uncertainty only.')
# cutflow and candidate scans
cf={(r['group'].split('_')[0],r['selection']):r for r in d['cutflow']};scan={(r['group'].split('_')[0],r['selection']):r for r in d['scan']};base=['PL00','PL01','PL01_PT','PL02','PL03','STUDY_PL03_HHCUT'];rates={r['sample']:r for r in d['rates']}
fig,ax=plt.subplots(figsize=(4.9,2.7));fig.subplots_adjust(left=.28,right=.96,bottom=.19,top=.90);ax.barh(range(7),[rates[s]['sigma_fb'] for s in ids],xerr=[rates[s]['error_fb'] for s in ids],color=colors,alpha=.86);ax.set_yticks(range(7),names);ax.invert_yaxis();ax.set_xlabel('Inclusive cross section [fb]');ax.set_title('P0 PL00 | independently generated templates');save(fig,'figures/studies/rates.pdf','sigma','absolute cross sections',selection='PL00')
def study_curve(pattern,title,xlab,rel):
 keys=[]
 for (s,k),r in scan.items():
  if s=='SIG' and k.startswith(pattern):
   try:keys.append((float(k[len(pattern):]),k))
   except ValueError:pass
 keys.sort();assert keys,pattern
 fig,ax=plt.subplots(figsize=(5,2.77));fig.subplots_adjust(left=.14,right=.97,bottom=.30,top=.86);top(fig,title)
 for i,s in enumerate(ids):
  rows=[scan[(s,k)] for _,k in keys];ax.errorbar([v for v,k in keys],[100*r['parent_efficiency'] for r in rows],yerr=[100*r['parent_efficiency_error'] for r in rows],color=colors[i],ls=ls[i],marker='o',ms=2.7,lw=1.35 if i==0 else 1.05)
 ax.set(xlabel=xlab,ylabel='Parent retention [%]',ylim=(-2,105));ax.grid(alpha=.15);fig.legend(handles=legend,loc='lower center',ncol=4,bbox_to_anchor=(.5,.01),frameon=False,fontsize=7.8);save(fig,rel,pattern,'parent efficiency',selection=scan[('SIG',keys[0][1])]['parent'],note='Exact stored threshold masks and covariance-aware parent efficiency errors; not a new joint optimization.')
for pattern,title,xlab,name in [('SCAN_PL00_min_mbb_gt_','P0 | independent PL00 minimum-mass cuts','Minimum mass threshold [GeV]','scan_min_mass'),('SCAN_PL00_min_dr_gt_','P0 | independent PL00 separation cuts',r'$\Delta R_{\min}$ threshold','scan_min_dr'),('SCAN_PL00_pt_b4_gt_','P0 | independent PL00 all-bottom pT cuts',r'$p_{T,b_4}$ threshold [GeV]','scan_softpt'),('SCAN_PL00_max_abs_eta_lt_','P0 | independent PL00 acceptance cuts',r'$\max|\eta_b|$ upper limit','scan_eta'),('SCAN_PL00_m4b_gt_','P0 | independent PL00 lower mass cuts',r'$m_{4b}$ threshold [GeV]','scan_m4b'),('SCAN_PL00_ptmiss_gt_','P0 | independent PL00 missing-pT cuts',r'$p_T^{\rm miss}$ threshold [GeV]','scan_ptmiss'),('SCAN_PL00_m_recoil_gt_','P0 | independent PL00 recoil cuts',r'$m_{\rm recoil}$ threshold [GeV]','scan_recoil'),('SCAN_PL03_min_mbb_gt_','P0 | additional cut after PL03','Minimum mass threshold [GeV]','scan_min_mass_PL03'),('SCAN_PL03_HHCUT_gt_','P0 | joint resonance score thresholds after PL03',r'Both score differences [GeV$^2$]','scan_HHCUT'),('SCAN_PL00_abs_coschi_gt_','P0 | independent PL00 angular cuts',r'$|\cos\chi|$ threshold','scan_angle')]:study_curve(pattern,title,xlab,'figures/studies/'+name+'.pdf')
# alternative mass windows all seven
keys=['SCAN_PL02_mass_'+s for s in ['100_150','105_145','110_140','110_130','115_135','120_130']];fig,ax=plt.subplots(figsize=(5,2.77));fig.subplots_adjust(left=.14,right=.97,bottom=.33,top=.87);top(fig,'P0 | double-mass windows relative to PL02')
for i,s in enumerate(ids):ax.errorbar(range(6),[100*scan[(s,k)]['parent_efficiency'] for k in keys],yerr=[100*scan[(s,k)]['parent_efficiency_error'] for k in keys],c=colors[i],ls=ls[i],marker='o',ms=3,lw=1.1)
ax.set_xticks(range(6),[k.split('mass_')[1].replace('_','–') for k in keys],rotation=20);ax.set_ylabel('Parent retention [%]');ax.set_xlabel('Both masses in interval [GeV]');ax.set_ylim(-2,105);ax.grid(alpha=.15);fig.legend(handles=legend,loc='lower center',bbox_to_anchor=(.5,.005),ncol=4,frameon=False,fontsize=7.8);save(fig,'figures/studies/mass_windows.pdf','alternative mass windows','parent efficiency',selection='PL02')
for mode in ['rate','eff']:
 fig,ax=plt.subplots(figsize=(5,2.77));fig.subplots_adjust(left=.15,right=.98,bottom=.31,top=.87);top(fig,'P0 | common cutflow and additional HHCUT')
 for i,s in enumerate(ids):
  v=np.array([cf[(s,k)]['sigma_fb'] for k in base]);err=np.array([math.hypot(cf[(s,k)]['mc_error_fb'],cf[(s,k)]['integration_error_fb']) for k in base]);
  if mode=='eff':v=v/v[0]*100;err=np.array([cf[(s,k)]['efficiency_error']*100 for k in base])
  ax.errorbar(range(6),v,yerr=err,color=colors[i],ls=ls[i],lw=1.4 if i==0 else 1.05,marker='o',ms=3)
 ax.set_yscale('log');ax.set_ylabel('Selected cross section [fb]' if mode=='rate' else 'Cumulative retention [%]');ax.set_xticks(range(6),['PL00','PL01','PL01+PT','PL02','PL03','+HHCUT'],rotation=15);ax.axvspan(4.5,5.5,color='.5',alpha=.08);ax.grid(alpha=.15);fig.legend(handles=legend,loc='lower center',bbox_to_anchor=(.5,.01),ncol=4,frameon=False,fontsize=7.8);save(fig,f'figures/studies/cutflow_{mode}.pdf','cutflow',mode,selection='PL00-PL03 plus HHCUT')
for selection,parent,name in [('PL03','PL02','mass_rejection'),('STUDY_PL03_HHCUT','PL03','hhcut_rejection')]:
 fig,ax=plt.subplots(figsize=(4.9,2.7));fig.subplots_adjust(left=.28,right=.97,bottom=.18,top=.86);v=[100*(1-cf[(s,selection)]['sigma_fb']/cf[(s,parent)]['sigma_fb']) for s in ids];ax.barh(range(7),v,color=colors,alpha=.88);ax.set_yticks(range(7),names);ax.invert_yaxis();ax.set_xlim(0,106);ax.set_xlabel('Rejected fraction [%]');ax.set_title(f'P0 | {selection.replace("STUDY_PL03_","")} relative to {parent}')
 for i,x in enumerate(v):ax.text(x+1,i,f'{x:.2f}%',va='center',fontsize=8)
 save(fig,f'figures/studies/{name}.pdf','rejection','parent rejection',selection=parent)
# actual inclusive signal mass slice counts from stored count of O_Phi slice (one per event)
fig,ax=plt.subplots(figsize=(4.9,2.65));fig.subplots_adjust(left=.15,right=.98,bottom=.22,top=.88);vals=[sum(slices[f'R{i}_O_Phi']['groups']['SIG']['count']) for i in range(7)];ax.bar(range(7),np.array(vals)/1e3,color=colors[0]);ax.set_xticks(range(7),[f'{a}–{b}' for a,b in zip(d['massSlices'][:-1],d['massSlices'][1:])],rotation=20);ax.set_ylabel('MC events [thousands]');ax.set_xlabel(r'$m_{4b}$ interval [GeV]');ax.set_title('P0 PL00 | SM signal mass slices');save(fig,'figures/studies/mass_slice_counts.pdf','m4b','MC counts',['SIG'],note='Count from O_Phi in-range per slice; one entry per valid event.')
with (root/'FIGURE_PROVENANCE.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=reg[0].keys());w.writeheader();w.writerows(reg)
print('all figures',len(reg),flush=True)
