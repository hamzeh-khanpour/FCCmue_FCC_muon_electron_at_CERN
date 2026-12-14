"""Draw original preview topologies from graph data and validate against supplied UFO vertices.
The graph checks establish allowed field incidence and charge, not a fresh MG inventory.
"""
from pathlib import Path
import json, csv, re, copy, subprocess, tempfile, math
import fitz
root=Path(__file__).resolve().parents[1]; graphs=json.loads((root/'numerical_data/diagrams.json').read_text())
ferm={'e','mu','ve','vm','b','t','u','d','c'};Q={'e':-1,'mu':-1,'ve':0,'vm':0,'b':-1/3,'t':2/3,'u':2/3,'d':-1/3,'c':2/3,'W-':-1,'W+':1,'Z':0,'H':0,'ph':0,'g':0}
def conj(f):return f[1:] if f.startswith('~') else '~'+f if f in ferm else {'W-':'W+','W+':'W-'}.get(f,f)
def ch(f):return -Q[f[1:]] if f.startswith('~') else Q[f]
def ufo(f):
 return {'e':'e__minus__','~e':'e__plus__','mu':'mu__minus__','~mu':'mu__plus__','W-':'W__minus__','W+':'W__plus__','ph':'a'}.get(f,f[1:]+'__tilde__' if f.startswith('~') else f)
vertices=(root/'references/vertices.py').read_text();allowed={tuple(sorted(re.findall(r'P\.([\w]+)',v))) for v in re.findall(r'particles\s*=\s*\[([^]]+)\]',vertices)}
# Add explicit Yukawa-radiation examples, distinct from HH* graphs, with H decay.
for current,source in [('CC','CC_EW'),('NC','NC_γγ')]:
 g=copy.deepcopy(next(g for g in graphs if g['id']==source));g['id']=current+'_Hbb_radiation';g['title']='Higgs radiation from a bottom line';g['description']='Allowed Yukawa radiation example, distinct from the HH* production topology. Not an exclusive contribution.';g['cards']=['A05' if current=='CC' else 'N05'];g['evidence']='Representative tree-level Yukawa radiation; not exhaustive.'
 for e in g['edges']:
  if e['a']=='rad' and e['b']=='split':e.update(field='H',kind='scalar',label='H')
  if 'split' in [e['a'],e['b']] and e['field']=='b':e['optional']=True
 g['parents']=[{'node':'split','label':'H','optional':True}];g.pop('vertices',None);graphs.append(g)
# Correct diagram-to-card membership of representative continuum graphs.
for g in graphs:
 if g['id'] in ['CC_EW','CC_EW-Z']:g['cards']=['A01','A02']
 if g['id']=='CC_QCD':g['cards']=['A01','A03']
 if g['id'] in ['NC_γγ','NC_γZ','NC_Zγ','NC_ZZ continuum']:g['cards']=['N01','N02']
 if g['id']=='NC_QCD':g['cards']=['N01','N03']
 if g['id'].startswith('NC_') and g['id'].split('_')[-1] in ['s','q','t','u']:g['evidence']='Four corresponding restricted ZZ-fusion topologies; not an exhaustive native sm-full NC HH inventory.'
# validate actual field incidence, not the precomputed registry alone
records=[]; variants=[]
for g in graphs:
 for stable in ([False,True] if g['id'] in [f'{c}_{k}' for c in ['CC','NC'] for k in ['s','q','t','u']] else [False]):
  es=[e for e in g['edges'] if not(stable and e['optional'])];used=set(e['a'] for e in es)|set(e['b'] for e in es); counts=[]; external=[];nw=0;nqcd=0
  for n in used:
   fs=[e['field'] for e in es if e['b']==n]+[conj(e['field']) for e in es if e['a']==n]
   if len(fs)==1:external+=fs;continue
   assert tuple(sorted(map(ufo,fs))) in allowed,(g['id'],n,fs)
   assert abs(sum(map(ch,fs)))<1e-10,(g['id'],n,fs)
   counts.append({'node':n,'fields':fs});nqcd+=int('g' in fs);nw+=(len(fs)-2) if 'g' not in fs else 0
  assert abs(sum(map(ch,external)))<1e-10
  # Tree condition with the full graph, including each external endpoint
  assert len(es)==len(used)-1,(g['id'],len(es),len(used))
  gid=g['id'].replace('γ','gamma').replace(' ','_')+('_stable' if stable else '')
  records.append({'diagram_id':gid,'original_id':g['id'],'current':g['current'],'cards':';'.join(g['cards']),'vertices_checked':len(counts),'tree_connected':True,'charge_and_UFO_incidence':'PASS','amplitude_QED_order':nw,'amplitude_QCD_order':nqcd,'all_incoming_external_fields':' '.join(sorted(external)),'scope':g['evidence']})
  variants.append((gid,g,stable,es,used))
# Plotting convention: actual edge direction is fermion flow. Colour is not a charge convention.
styles=r'''\usetikzlibrary{decorations.pathmorphing,decorations.markings,arrows.meta,calc}
\definecolor{fblue}{HTML}{0072B2}\definecolor{fgold}{HTML}{B58924}\definecolor{fhiggs}{HTML}{8954B2}\definecolor{fphoton}{HTML}{148B87}\definecolor{fgluon}{HTML}{BF4D43}\definecolor{fnu}{HTML}{00885B}
\tikzset{fermion/.style={draw=fblue,line width=1.0pt,postaction={decorate},decoration={markings,mark=at position .53 with {\arrow{Stealth[length=2.1mm,width=1.55mm]}}}},vector/.style={draw=fgold,line width=.9pt,decorate,decoration={snake,amplitude=.85mm,segment length=3.2mm}},photon/.style={draw=fphoton,line width=.85pt,decorate,decoration={snake,amplitude=.7mm,segment length=2.4mm}},scalar/.style={draw=fhiggs,line width=1pt,dash pattern=on 3.2pt off 2pt},gluon/.style={draw=fgluon,line width=.8pt,decorate,decoration={coil,amplitude=1mm,segment length=2.4mm,aspect=.5}}}
'''
(root/'diagrams/tikz/styles.tex').write_text(styles)
labmap={'e⁻':r'e^-','μ⁺':r'\mu^+','νₑ':r'\nu_e','ν̄μ':r'\bar\nu_\mu','W⁻':r'W^-','W⁺':r'W^+','H*':r'H^*','γ':r'\gamma','γ*':r'\gamma^*','Z*':r'Z^*','g*':r'g^*','b̄':r'\bar b','c̄':r'\bar c','ū':r'\bar u','H (p₃)':r'H(p_3)','H (p₄)':r'H(p_4)'}
def lab(s):return '$'+labmap.get(s,s)+'$'
for gid,g,stable,es,used in variants:
 ns=g['nodes'];a=[];a.append(r'\begin{tikzpicture}[x=0.0145cm,y=-0.0095cm,font=\normalsize,line join=round,line cap=round]')
 for k in sorted(used):a.append(r'\coordinate ('+k+') at ('+str(ns[k]['x'])+','+str(ns[k]['y'])+');')
 for e in es:
  a.append(r'\draw['+e['kind']+'] ('+e['a']+') -- ('+e['b']+');')
 for e in es:
  if not e['label']:continue
  aa,bb=ns[e['a']],ns[e['b']];col={'fermion':'fblue','vector':'fgold','photon':'fphoton','scalar':'fhiggs','gluon':'fgluon'}[e['kind']]
  if e['field'] in ['ve','vm']:col='fnu'
  if aa['external'] or bb['external']:
   k=e['a'] if aa['external'] else e['b'];n=ns[k];anchor='south west' if n['x']<40 else 'west';offset='yshift=1pt' if n['x']<40 else 'xshift=2pt';a.append(r'\node[anchor='+anchor+','+offset+',text='+col+'] at ('+k+') {'+lab(e['label'])+'};')
  elif stable and any(p['node']==e['b'] and p['optional'] for p in g['parents']):a.append(r'\node[anchor=west,xshift=2pt,text='+col+'] at ('+e['b']+') {'+lab(e['label'])+'};')
  else:
   # Explicit offset on the lower lepton boson and vertical propagators.
   side='right=3pt' if abs(aa['x']-bb['x'])<30 else 'above=2pt' if min(aa['y'],bb['y'])<210 else 'below=2pt'
   if e['kind']=='fermion' and abs(aa['x']-bb['x'])<30:side='left=3pt'
   a.append(r'\path ('+e['a']+') -- ('+e['b']+') node[midway,'+side+',text='+col+',fill=white,inner sep=.65pt] {'+lab(e['label'])+'};')
 for k in sorted(used):
  if sum(e['a']==k or e['b']==k for e in es)>1:a.append(r'\fill ('+k+') circle[radius=1.25pt];')
 a.append(r'\end{tikzpicture}');(root/'diagrams/tikz'/f'{gid}.tex').write_text('\n'.join(a)+'\n')
# Compile one multipage standalone atlas, split into individual vector PDFs.
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);s=r'\documentclass[multi=tikzpicture,border=4pt]{standalone}'+'\n'+r'\usepackage{lmodern,amsmath,tikz}'+'\n'+styles+'\n'+r'\begin{document}'+'\n'
 for gid,*_ in variants:s+=(root/'diagrams/tikz'/f'{gid}.tex').read_text()+'\n'
 s+=r'\end{document}';(p/'atlas.tex').write_text(s);res=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','atlas.tex'],cwd=p,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(root/'validation/diagram_build.log').write_bytes(res.stdout);assert res.returncode==0,res.stdout[-2000:];doc=fitz.open(p/'atlas.pdf');assert len(doc)==len(variants)
 for i,(gid,*_) in enumerate(variants):
  new=fitz.open();new.insert_pdf(doc,from_page=i,to_page=i);new.save(root/'diagrams/pdf'/f'{gid}.pdf');new.close()
with (root/'DIAGRAM_VALIDATION.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=records[0].keys());w.writeheader();w.writerows(records)
(root/'numerical_data/validated_diagrams.json').write_text(json.dumps(graphs,ensure_ascii=False,indent=2));print('Compiled',len(variants),'vector diagrams; original topology views',len(graphs),'vertices checked',sum(r['vertices_checked'] for r in records))
