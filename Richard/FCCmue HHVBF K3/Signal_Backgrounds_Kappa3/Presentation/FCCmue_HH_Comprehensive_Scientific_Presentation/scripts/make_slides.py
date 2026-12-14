"""Author AGH Beamer frames from verified scientific inputs and curated storyboard."""
from pathlib import Path
import json, csv, re, math, collections
root=Path(__file__).resolve().parents[1]; NAME=root.name;d=json.loads((root/'numerical_data/p0_payload.json').read_text());frames=json.loads((root/'numerical_data/scientific_preview_frames.json').read_text()); registry={x['id']:x for x in frames}; graphs=json.loads((root/'numerical_data/validated_diagrams.json').read_text()); ids=['SIG','A01','A02','A05','A06','A07','A08']; names=['SM HH','A01 FULL','A02 EW',r'A05 $Hb\bar b$','A06 HZ','A07 ZZ',r'A08 $Zb\bar b$']; rates={r['sample']:r for r in d['rates']}; cf={(r['group'].split('_')[0],r['selection']):r for r in d['cutflow']}; scan={(r['group'].split('_')[0],r['selection']):r for r in d['scan']}; audit=json.loads((root/'validation/input_verification.json').read_text()); fit=d['fit']; slides=[]; blocks=collections.OrderedDict(); part=''; category='main'; sec=''
def esc(x):return str(x).replace('&',r'\&').replace('%',r'\%').replace('_',r'\_').replace('#',r'\#').replace('κ',r'$\kappa$').replace('μ',r'$\mu$').replace('→',r'$\to$').replace('−','-').replace('–','--').replace('—','---')
def source(s):
 parts=s.split('$'); parts=[re.sub(r'(?<!\\)_',r'\\_',x) if i%2==0 else x for i,x in enumerate(parts)]; return r'\SourceLine{'+'$'.join(parts)+'}'+'\n'
def block(t,b,alert=False):return r'\begin{'+('alertblock' if alert else 'block')+'}{'+t+'}\n'+b+'\n'+r'\end{'+('alertblock' if alert else 'block')+'}\n'
def items(*xs):return r'\begin{itemize}'+'\n'+'\n'.join(r'\item '+x for x in xs)+'\n'+r'\end{itemize}'+'\n'
def plot(rel,h='.63'):
 return r'{\centering\includegraphics[width=.98\linewidth,height='+h+r'\textheight,keepaspectratio]{'+rel+r'}\par}'+'\n'
def graph(g,h='.51'):
 return r'{\centering\includegraphics[width=.98\linewidth,height='+h+r'\textheight,keepaspectratio]{diagrams/pdf/'+g+r'.pdf}\par}'+'\n'
def twographs(g1,g2,l1,l2):
 return r'\begin{columns}[T,onlytextwidth]\column{.49\textwidth}\centering\textbf{'+l1+r'}\par\medskip\includegraphics[width=\linewidth]{diagrams/pdf/'+g1+r'.pdf}\column{.49\textwidth}\centering\textbf{'+l2+r'}\par\medskip\includegraphics[width=\linewidth]{diagrams/pdf/'+g2+r'.pdf}\end{columns}'+'\n'
def table(headers,rows,align=None,fs=r'\footnotesize',sep=3.0):
 al=align or ('l'+'r'*(len(headers)-1));return r'{\centering '+fs+r'\setlength{\tabcolsep}{'+str(sep)+r'pt}\renewcommand{\arraystretch}{1.2}\begin{tabular}{'+al+r'}\toprule'+'\n'+' & '.join(headers)+r'\\\midrule'+'\n'+'\n'.join(' & '.join(map(str,row))+r'\\' for row in rows)+'\n'+r'\bottomrule\end{tabular}\par}'+'\n'
def slide(id,title,body,src='Project: recovered P0 collection; v1.2.1 / independent review v2.0.',note='',fs=r'\small'):
 global sec
 title=title.replace('–','--'); body=body.replace('–','--').replace('—','---')
 content=f'% {id} | {category}\n'+r'\begin{frame}[t,label='+id+']{'+title+'}\n'+fs+'\n'+body+'\n'+(source(src) if src else '')+r'\end{frame}'+'\n'
 blocks.setdefault(sec,[]).append(content); figpaths=re.findall(r'\{((?:figures|diagrams)/[^{}]+\.pdf)\}',body)
 slides.append({'id':id,'part':part,'category':category,'title':title,'source':src,'figure_files':';'.join(figpaths),'speaker_note':note})
def start(p,s,cat='main'):
 global part,sec,category;part=p;sec=s;category=cat;blocks.setdefault(sec,[]).append(r'\part{'+p+'}\n')
def pf(id,title,rel,msg,src='P0, PL00; full-resolution recovered histogram arrays. Bands: MC and integration errors.',note=''):
 slide(id,title,plot(rel)+r'\par\textbf{Physics message:} '+msg,src,note)
def gf(id,title,g,msg,extra='',src='Representative allowed tree-level graph; supplied UFO field-incidence validation.'):
 slide(id,title,graph(g)+r'\par '+msg+('\n'+extra if extra else '')+r'\par\medskip {\scriptsize\textcolor{fblue}{fermions}\quad\textcolor{fgold}{W/Z}\quad\textcolor{fhiggs}{H}\quad\textcolor{fphoton}{photon}\quad\textcolor{fgluon}{gluon}. Arrows show fermion flow.}',src)
# Front matter (not part of S01-S60).
start('FCC--$\mu e$','front','front')
blocks[sec].append(r'\begin{frame}\titlepage\end{frame}'+'\n');slides.append({'id':'TITLE','part':part,'category':'front','title':'Higgs-Pair Production and Higgs Self-Coupling','source':'AGH original theme','figure_files':'','speaker_note':''})
slide('AGENDA','Scientific discussion: P0, E1, 1 TeV',block('Theory and motivation',r'Higgs potential, experimental limits, four CC production diagrams, the HHVBF Lagrangian and the historical $\kappa_3$ ambiguity.')+block('Physics results',r'Four background families; CC and NC processes; validated inclusive CC rates; original-bin differential distributions at PL00.')+block('Selection and outlook',r'All-sample rejection studies, common cutflows, HHCUT, A05 overlap and the next coupling-dependent analysis.'),'HTML scientific preview, S01--S60; final PDF is a curated vector conversion.')
slide('NAV','Presentation navigation',r"""\begin{columns}[T,onlytextwidth]\column{.48\textwidth}
\hyperlink{S01}{\beamergotobutton{I. Motivation}}\par\medskip
\hyperlink{S06}{\beamergotobutton{II. Collider and signal}}\par\medskip
\hyperlink{S10}{\beamergotobutton{III. Theory and diagrams}}\par\medskip
\hyperlink{S16}{\beamergotobutton{IV. Coupling scan}}\par\medskip
\hyperlink{S20}{\beamergotobutton{V. Background families}}\par\medskip
\hyperlink{S24}{\beamergotobutton{VI. CC backgrounds}}\column{.48\textwidth}
\hyperlink{S30}{\beamergotobutton{VII. NC backgrounds}}\par\medskip
\hyperlink{S36}{\beamergotobutton{VIII. Cross sections}}\par\medskip
\hyperlink{S39}{\beamergotobutton{IX. Inclusive distributions}}\par\medskip
\hyperlink{S51}{\beamergotobutton{X. Angles and correlations}}\par\medskip
\hyperlink{S55}{\beamergotobutton{XI. Selections}}\par\medskip
\hyperlink{S58}{\beamergotobutton{XII. Conclusions}}\end{columns}\medskip
\hyperlink{B01}{\beamergotobutton{Scientific backup}}\qquad\hyperlink{REF1}{\beamergotobutton{References}}
""",'Click a section to jump directly to it; the original HTML is also supplied in the package.')
# Part I
start('I. Motivation','introduction')
slide('S01','Why measure the Higgs self-coupling?',block('The scalar potential',r'The Higgs mass determines the local curvature at the electroweak vacuum. The cubic and quartic interactions probe additional information about the potential.')+block('Direct access through Higgs pairs',r'HH production involves the trilinear interaction in a coherent amplitude, alongside gauge-Higgs interactions. An inclusive measurement alone can leave a coupling ambiguity.')+block('Our aim',r'Use the $\mu^+e^-$ VBF channel, its $4b$ final state, and mass-dependent angular information to investigate the ambiguity.',True),'Theory; Cao et al., PRD 109 (2024) 073005; Han et al., PRD 103 (2021) 013002.')
slide('S02','From the doublet potential to physical Higgs interactions',r'''\begin{block}{Electroweak symmetry breaking}
\[V(\Phi)=-\mu^2\Phi^\dagger\Phi+\lambda(\Phi^\dagger\Phi)^2,\quad
\Phi=\frac1{\sqrt2}\binom{0}{v+h}.\]
\[v^2=\mu^2/\lambda,\qquad m_H^2=2\lambda v^2.\]
\[\boxed{V(h)=\tfrac12 m_H^2h^2+\tfrac{m_H^2}{2v}h^3+\tfrac{m_H^2}{8v^2}h^4+\mathrm{const.}}\]
\end{block}
\begin{block}{Physical cubic coupling}
\[V\supset \frac{\lambda_{HHH}}{3!}h^3,\qquad \lambda_{HHH}^{\rm SM}=\frac{3m_H^2}{v}\simeq190.5\ \mathrm{GeV}.\]
\end{block}''','SM tree-level potential; $m_H=125$ GeV, $v\simeq246$ GeV.')
slide('S03','The coupling-modifier framework',plot('figures/studies/potential.pdf','.51')+r'''\[\kappa_3\equiv\kappa_\lambda=\lambda_{HHH}/\lambda_{HHH}^{\rm SM},\qquad
\kappa_V=\kappa_{2V}=1.\]
\textbf{Interpretation:} the curves illustrate a local cubic deformation at fixed mass and quartic term. This is not a global vacuum-stability calculation.''','Analytic illustration; HHVBF anomalous-coupling model.')
slide('S04','ATLAS and CMS: matched Run-2 constraints',plot('figures/studies/lhc_limits.pdf','.61')+r'\textbf{Joint observed 95\% CL:} $-0.71<\kappa_\lambda<6.1$, $0.73<\kappa_{2V}<1.3$. One modifier varied at a time.','ATLAS + CMS, PRL 137, 131803 (2026), Table I; 13 TeV, 126--140 fb$^{-1}$.')
slide('S04b','Numerical experimental limits and interpretation',table(['Experiment',r'$\kappa_\lambda$ obs.',r'$\kappa_\lambda$ exp.',r'$\mu_{HH}$ obs./exp.'],[['ATLAS','$[-1.3,7.2]$','$[-1.7,7.2]$','2.9 / 2.4'],['CMS','$[-1.4,6.6]$','$[-2.2,8.0]$','3.5 / 2.6'],['Joint','$[-0.71,6.1]$','$[-1.3,6.7]$','2.5 / 1.7']])+table(['Experiment',r'$\kappa_{2V}$ obs.',r'$\kappa_{2V}$ exp.'],[['ATLAS','$[0.57,1.5]$','$[0.41,1.7]$'],['CMS','$[0.66,1.4]$','$[0.63,1.4]$'],['Joint','$[0.73,1.3]$','$[0.66,1.4]$']])+r'{\footnotesize Expected coupling intervals assume SM HH; expected rate limits assume no HH. Separate 2026 CMS Run-3 $bb\tau\tau$ channel (HIG-25-008) is not part of this combination.}','PRL 137, 131803 (25 Sep 2026), Table I; CMS-PAS-HIG-25-008 (6 Aug 2026).')
slide('S05','Why a future muon--electron collider?',block('Complementary production',r'At a high-energy $\mu^+e^-$ collider, electroweak VBF provides a complementary way to investigate Higgs interactions. The FCC-$\mu e$ concept targets the 1--2 TeV range.')+r'''\begin{center}
\begin{tikzpicture}[node distance=8mm,>=Stealth, every node/.style={align=center,font=\small}]
\node[draw=AGHgreen,rounded corners,fill=AGHgreen!8] (a) {$\sigma_{HH}(\kappa_3)$\\Inclusive ambiguity};
\node[draw=courseblue,rounded corners,below left=of a,xshift=7mm] (b) {$d\sigma/dm_{HH}$\\Mass spectrum};
\node[draw=courseblue,rounded corners,below right=of a,xshift=-7mm] (c) {$d^2\sigma/(dm_{HH}\,dO_\Phi)$\\Mass--angle structure};
\draw[->,thick] (a)--(b);\draw[->,thick](a)--(c);
\end{tikzpicture}\end{center}
\textbf{Goal:} test equal-rate coupling hypotheses with differential information, not infer sensitivity from a single SM benchmark.''','K. Piotrzkowski, arXiv:2610.40451; Cao et al. 2312.07272; Han et al. 2008.12204.')
# Part II
start('II. Collider and signal','signal')
slide('S06','FCC--$\mu e$ E1: asymmetric beam configuration',r'''\begin{center}\begin{tikzpicture}[>=Stealth,x=1cm,y=1cm]
\draw[->,fblue,line width=2.2pt] (-4.2,0)--(-.25,0);
\draw[->,fhiggs,line width=4pt] (4.2,0)--(.25,0);
\fill[fgold] (0,0) circle(.11);\node[above=6mm] at (-2.4,0) {$e^-\quad125\,\mathrm{GeV}$};
\node[above=6mm] at (2.4,0) {$\mu^+\quad2000\,\mathrm{GeV}$};
\node[below=4mm] at(0,0){Interaction point};\draw[->](-3.8,-1.2)--(-2.2,-1.2) node[right]{$+z$};
\end{tikzpicture}\end{center}
\[s=(p_e+p_\mu)^2\simeq4E_eE_\mu,\qquad\boxed{\sqrt{s}=1000\ \mathrm{GeV}}.\]
'''+block('Analysis benchmark',r'Both beams unpolarized (P0). The electron defines $+z$. The current numerical comparison uses seven million parton-level events.'),'Signal v1.3 physics.json, E1 cards.')
slide('S07','Laboratory--centre-of-mass boost and acceptance',r'''\[y_{\rm CM}=\frac12\ln\frac{E_e}{E_\mu}=-\ln4=-1.3863.\]
\begin{center}\begin{tikzpicture}[>=Stealth,x=.9cm,y=1cm]
\node[anchor=east] at(-4,1){Lab};\draw[->,fblue,thick](-3.7,1)--(-.18,1);\draw[->,fhiggs,line width=3pt](3.7,1)--(.18,1);\fill(0,1)circle(.07);\node[above]at(-2,1){125 GeV};\node[above]at(2,1){2 TeV};
\node[anchor=east]at(-4,-.5){CM};\draw[->,fblue,line width=2pt](-3.7,-.5)--(-.18,-.5);\draw[->,fhiggs,line width=2pt](3.7,-.5)--(.18,-.5);\fill(0,-.5)circle(.07);\node[above]at(-2,-.5){500 GeV};\node[above]at(2,-.5){500 GeV};
\draw[->,AGHred,thick](1.1,-1.3)--(-1.1,-1.3)node[midway,below]{CM moves towards negative $z$ in lab};
\end{tikzpicture}\end{center}
The negative longitudinal boost motivates inspection of $y$ and $\eta$ distributions. They differ for massive bottoms; symmetric detector acceptance is not assumed to be optimal.''','Ultrarelativistic beam approximation; electron-positive-z convention.')
gf('S08','Charged-current Higgs-pair signal and signature','CC_s',r'$e^-\mu^+\to\nu_e\bar\nu_\mu HH\to\nu_e\bar\nu_\mu b\bar b b\bar b.$',r'At exclusive LO, $\mathbf p_{T,4b}=-\mathbf p_{T,\nu\nu}$. Current objects are four bottom partons; the future experimental signature is four tagged jets plus missing momentum.','Signal process card; representative trilinear topology.')
slide('S09','Monte Carlo campaign and numerical scope',table(['Setting','Current value'],[['Generator','MadGraph5\_aMC@NLO 3.7.3'],['Model','HHVBF UFO, FCCmue restriction'],['Gauge / masses','Unitary; $m_H=125$, $m_b=4.7$ GeV'],['Signal decay','MadSpin, spinmode none'],['Couplings','$C_V=C_{2V}=C_3=1$ (SM)'],['External signal BR',r'$\mathrm{BR}(H\to b\bar b)=0.582$'],['P0 samples',r'7 groups $\times$ 10 chunks $\times$ 100k'],['Principal distributions','LO, PL00, no additional kinematic cuts']],align='ll',fs=r'\small')+r'\textbf{Scope:} no showering, clustering, smearing, tagging or detector acceptance model.','Signal v1.3 configuration; recovered v1.2.1 metadata.')
# Part III
start('III. Signal theory','theory')
gf('S10','Signal diagram 1: the trilinear contribution','CC_s_stable',r'$W^-W^+\to H^*\to HH$, with amplitude $\kappa_V\kappa_3\mathcal M_s$.',r'For on-shell outgoing Higgs bosons, $m_{HH}\geq 2m_H$. The virtual Higgs diagram disappears when $\kappa_3=0$.','Restricted-model signal: HHVBF UFO vertices; historical four-topology audit.')
gf('S11','Signal diagram 2: the WWHH contact interaction','CC_q_stable',r'$W^-W^+\to HH$ directly through the quartic gauge-Higgs vertex.',r'$i(2m_W^2/v^2)\kappa_{2V}g_{\mu\nu}$. This amplitude remains when $\kappa_3=0$.','Restricted-model signal; HHVBF UFO.')
gf('S12','Signal diagram 3: t-channel W exchange','CC_t_stable',r'Two $WWH$ vertices and an internal W propagator; amplitude $\kappa_V^2\mathcal M_t$.',r'Outgoing momenta are labelled $p_3,p_4$ to distinguish the two exchange topologies.','Restricted-model signal; HHVBF UFO.')
gf('S12b','Signal diagram 4: u-channel W exchange','CC_u_stable',r'The identical outgoing Higgs momenta are interchanged; amplitude $\kappa_V^2\mathcal M_u$.',r'The exchange diagrams must be combined coherently, not treated as independent physical rates.','Restricted-model signal; HHVBF UFO.')
slide('S13','HHVBF effective Lagrangian',r'''\begin{block}{HEFT-inspired anomalous-coupling parameterization}
\[\begin{aligned}
\mathcal L\supset{}&\left(m_W^2 W^+_\mu W^{-\mu}+\frac{m_Z^2}{2}Z_\mu Z^\mu\right)
\left(1+2\kappa_V\frac{h}{v}+\kappa_{2V}\frac{h^2}{v^2}\right)\\
&-\kappa_3\frac{m_H^2}{2v}h^3 .
\end{aligned}\]
\end{block}
\begin{block}{Implemented slice}
\[\kappa_V=\kappa_{2V}=1,\qquad \kappa_3\ \text{varied}.\]
The relevant physical-field interactions are modified independently. This is not a complete dimension-six SMEFT calculation.
\end{block}''','HHVBF UFO (parameters.py, couplings.py, vertices.py); MODEL_AUDIT.md.')
slide('S14','Feynman rules and actual model parameters',r'''\begin{center}\begin{tikzpicture}[x=1cm,y=1cm,font=\footnotesize]
\draw[vector](-.8,1)--(0,0);\draw[vector](-.8,-1)--(0,0);\draw[scalar](0,0)--(1.1,0);\fill(0,0)circle(1.4pt);\node at(0,-1.35){$HVV$};
\begin{scope}[xshift=3.5cm]\draw[vector](-.8,1)--(0,0);\draw[vector](-.8,-1)--(0,0);\draw[scalar](0,0)--(.9,1);\draw[scalar](0,0)--(.9,-1);\fill(0,0)circle(1.4pt);\node at(0,-1.35){$HHVV$};\end{scope}
\begin{scope}[xshift=7cm]\draw[scalar](-1.0,0)--(0,0);\draw[scalar](0,0)--(.9,1);\draw[scalar](0,0)--(.9,-1);\fill(0,0)circle(1.4pt);\node at(0,-1.35){$HHH$};\end{scope}
\end{tikzpicture}\end{center}
\[i\frac{2m_V^2}{v}\kappa_Vg_{\mu\nu}\qquad
 i\frac{2m_V^2}{v^2}\kappa_{2V}g_{\mu\nu}\qquad
 -i\frac{3m_H^2}{v}\kappa_3\]
'''+table(['UFO parameter','SLHA block','Modifier'],[['CV','NEW 1',r'$\kappa_V$'],['C2V','NEW 2',r'$\kappa_{2V}$'],['C3','NEW 3',r'$\kappa_3$']])+r'{\footnotesize The same neutral and charged gauge-Higgs factors apply for $V=Z,W$. Coupling-order restrictions are not numerical parameter assignments.}','Actual supplied UFO; GC\_89 $=-6i C_3\lambda v$.')
slide('S15','Coherent amplitude and destructive interference',r'''\[\mathcal M=\kappa_V\kappa_3\mathcal M_s+\kappa_{2V}\mathcal M_q+\kappa_V^2(\mathcal M_t+\mathcal M_u).\]
At fixed gauge-Higgs couplings, define $\mathcal M_0=\mathcal M_q+\mathcal M_t+\mathcal M_u$:
\[|\mathcal M|^2=|\mathcal M_0|^2+2\kappa_3\mathrm{Re}(\mathcal M_0\mathcal M_s^*)+\kappa_3^2|\mathcal M_s|^2.\]
\begin{alertblock}{Integrated cross section}
\[\boxed{\sigma_{HH}(\kappa_3)=A+B\kappa_3+C\kappa_3^2}\]
$A,C\geq0$, $B^2\leq4AC$. The observed negative $B$ gives destructive interference. $\kappa_3=0$ does not remove all HH amplitudes.
\end{alertblock}''','LO fixed-coupling amplitude decomposition; historical numerical fit.')
# Part IV
start('IV. Coupling scan','kappa_scan')
pf('S16','Historical 23-point cross-section scan','figures/studies/scan_full.pdf',r'The stable-HH rate has a quadratic coupling dependence over $-10\leq\kappa_3\leq10$. The historical scan used 30k events per integration point.','Historical P0 E1 scan_points.csv; weighted fit; green shading is the matched LHC interval.')
slide('S17','Near-SM destructive-interference minimum',plot('figures/studies/scan_zoom.pdf','.57')+r'''\[\sigma_{HH}=0.244822-0.251957\kappa_3+0.0813403\kappa_3^2\quad[\mathrm{fb}].\]
\[\kappa_3^{\min}=-\frac B{2C}=1.548782,\qquad \sigma_{\min}=0.0497086\ \mathrm{fb}.\]
''','Historical integration fit: $\chi^2/\mathrm{dof}=13.38/20$; integration errors only.')
slide('S18','Two distinct couplings, one fitted inclusive rate',plot('figures/studies/scan_4b.pdf','.57')+r'''\[\boxed{\kappa_3=1\quad\text{or}\quad\kappa_3=-B/C-1\simeq2.097564.}\]
The historical stable-HH fitted SM rate is 0.074205 fb. The displayed four-bottom curve applies the external factor $0.582^2$; it is not an independent 4b integration.''','Historical P0 scan. Current million-event SM anchor is shown later, separately.')
slide('S19','Differential strategy beyond the total rate',block('Bin-level model',r'\[\sigma_i(\kappa_3)=A_i+B_i\kappa_3+C_i\kappa_3^2.\] Here $i$ denotes an invariant-mass bin, angular bin or multidimensional bin.')+block('Next test',r'Compare the templates $\{\sigma_i(1)\}$ and $\{\sigma_i(2.0976)\}$, using matched backgrounds and covariance. Determine whether the total-rate ambiguity survives the differential information.')+block('Present limitation',r'Only the SM differential collection is validated in this talk. A coupling-dependent shape fit and a physical sensitivity are not yet established.',True),'Cao et al.; Han et al.; current signal campaign inventory.')
# Part V
start('V. Background families','backgrounds_overview')
slide('S20','Four Standard Model background families',r'''\begin{center}\begin{tikzpicture}[x=1cm,y=1cm,>=Stealth,box/.style={draw,rounded corners,align=center,text width=4.6cm,minimum height=1.65cm,font=\small}]
\node[draw=AGHgreen,fill=AGHgreen!9,rounded corners,align=center] (top) at(0,1.8){Target: $4b$ plus missing momentum};
\node[box,draw=fblue] (a) at(-2.65,.2){\textbf{CC genuine 4b}\\$\nu_e\bar\nu_\mu b\bar b b\bar b$\\Numerical comparison complete};
\node[box,draw=fhiggs] (b) at(2.65,.2){\textbf{NC genuine 4b}\\$e^-\mu^+b\bar b b\bar b$\\Rates pending};
\node[box,draw=AGHred] (c) at(-2.65,-1.8){\textbf{Reducible flavour}\\$b\bar b c\bar c$, $b\bar b jj$\\Future tagging model};
\node[box,draw=fgold] (d) at(2.65,-1.8){\textbf{Mixed current}\\$\nu_e\mu^+d\bar u b\bar b$ (example)\\Discovery required};
\draw[->](top)--(a);\draw[->](top)--(b);\draw[->](top.west) -| (-5.45,-1.8)--(c.west);\draw[->](top.east) -| (5.45,-1.8)--(d.east);
\end{tikzpicture}\end{center}
'''+r'Only the genuine CC four-bottom comparison has the complete validated numerical results used here.','Four supplied background-generation packages; process categories, not additive background rates.')
slide('S21','Irreducible versus observationally similar final states',block('CC',r'The dedicated HH signal and A01 share the complete external state. Resonant, nonresonant and interference terms must be treated consistently.')+block('NC',r'Four genuine bottoms, but the outgoing electron and antimuon are charged. Their loss in very forward regions can create apparent missing momentum.')+block('Reducible and mixed currents',r'Different partonic content or charged-lepton final states enter a future experimental selection through acceptance and identification. No detector efficiencies have been applied.'),'Native process cards; LO external-state reasoning.')
gf('S22','Reducible flavour: representative gluon splitting','CC_reducible',r'$e^-\mu^+\to\nu_e\bar\nu_\mu b\bar b c\bar c$ through a quark-exchange and gluon-splitting topology.',r'Four tags would require charm misidentification or another reconstruction mechanism. Native flavour discovery is pending.','Representative tree graph; no numerical reducible rate established.')
gf('S23','Mixed current: representative W--photon mechanism','Mixed_Wgamma',r'$e^-\mu^+\to\nu_e\mu^+d\bar u b\bar b.$',r'The hadronic system carries charge $-1$. A neutral genuine $4b$ system alone would violate charge conservation for this external state.','Representative allowed graph; native mixed-current production pending.')
# Part VI
start('VI. CC backgrounds','backgrounds_cc')
slide('S24','A01: full coherent CC four-bottom prediction',r'''\[e^-\mu^+\to\nu_e\bar\nu_\mu b\bar b b\bar b.\]
\[\boxed{|\mathcal M_{\rm EW}+\mathcal M_{\rm QCD}|^2=|\mathcal M_{\rm EW}|^2+|\mathcal M_{\rm QCD}|^2+2\mathrm{Re}(\mathcal M_{\rm EW}\mathcal M_{\rm QCD}^*)}.\]
'''+table(['ID','Coupling restrictions','Status'],[['A01',r'\texttt{QCD<=2 QED<=6}','Retained'],['A02',r'\texttt{QCD==0 QED==6}','Retained'],['A03',r'\texttt{QCD==2 QED==4}','Excluded'],['A04','Squared-order interference / difference','Excluded']],align='lll')+r'\textbf{A01 includes HH.} A02 is electroweak, not photon-only. The decomposition is physical only with matched definitions and inputs.','A01--A04 native sm-full process cards; v1.1 sample policy.')
gf('S25','A02 electroweak continuum: virtual photon splitting','CC_EW',r'An allowed $WW\to b\bar b$ fermion-exchange kernel, with $\gamma^*\to b\bar b$.',r'Virtual photons and weak bosons contribute to the EW amplitude; resonant Higgs and Z diagrams are also present.','Representative tree-level A01/A02 topology.')
gf('S26','QCD-induced continuum and interference','CC_QCD',r'An additional virtual gluon splits into $b\bar b$. Low invariant mass and collinear configurations motivate the continuum study.',r'A03 and A04 are omitted as separate samples. A01 still includes their amplitudes; FULL$-$EW is not pure QCD without interference.','Representative A01/A03 topology; standalone A03/A04 not in current collection.')
gf('S27','A05: possible HH-like content in Higgs-associated production','CC_Hbb',r'The hard process $\nu_e\bar\nu_\mu Hb\bar b$ permits an HH$^*$ topology; the associated pair may arise from the second Higgs.',r'No diagram-exclusion condition establishes a disjoint sample. A separate bottom-line H-radiation example is in the appendix.','A05 process card; representative graph. Exact resonance composition unresolved.')
gf('S28','A06: HZ resonance production','CC_HZ',r'$W^-W^+\to Z^*\to HZ$, followed by both bosons decaying to bottom pairs.',r'A physical Z peak occurs near 91.2 GeV. A double-Higgs mass requirement targets this different resonance hypothesis.','A06 process card; representative allowed graph.')
gf('S28b','A07: double-Z resonance production','CC_ZZ',r'An allowed $WWZZ$ contact topology followed by $Z Z\to4b$.',r'This is a resonance-rich diagnostic sample, not the complete electroweak amplitude.','A07 process card; representative allowed graph.')
gf('S29','A08: Z-associated bottom-pair production','CC_Zbb',r'$W^-W^+\to Z\gamma^*$ with $Z\to b\bar b$ and $\gamma^*\to b\bar b$.',r'The sample can include other Z-rich and continuum structures. Native decay-chain and resonance overlap must be audited.','A08 process card; representative allowed graph.')
# Part VII
start('VII. NC backgrounds','backgrounds_nc')
slide('S30','N01: inclusive neutral-current four-bottom production',r'''\[\boxed{e^-\mu^+\to e^-\mu^+b\bar b b\bar b.}\]
'''+table(['ID','Hard-process class','Status'],[['N01','Coherent inclusive 4b','Pending'],['N02','EW 4b','Pending'],['N03','QCD 4b','Pending'],['N04','EW--QCD interference','Pending'],['N05--N08','H/Z resonance-rich samples','Pending'],['NV01/NV02','Stable/decayed HH anchors','Pending']],align='lll')+r'The native NC package is prepared, but no validated new production cross sections or efficiencies are present in the recovered collection.','NC background package v1.0, exact cards in appendix and tables/process_cards.json.')
gf('S31','Photon-mediated NC continua','NC_gammagamma',r'The $\gamma\gamma$ fermion-exchange kernel and virtual-photon splitting illustrate forward and low-mass enhancements.',r'The NC EW amplitude also permits $\gamma Z$, $Z\gamma$ and $ZZ$ graphs (appendix). N02 is not a photon-only rate.','Representative N01/N02 topology; no new numerical rate.')
gf('S32','NC QCD continuum','NC_QCD',r'Neutral-boson exchange followed by gluon splitting to the second bottom pair.',r'N01 is coherent EW+QCD, whereas N03 is the QCD-order contribution. N04 requires consistent interference bookkeeping.','Representative N01/N03 topology; rates pending.')
gf('S33','Neutral-current Higgs-pair production','NC_s',r'$ZZ\to H^*\to HH$ is the trilinear topology in the restricted ZZ-fusion sector.',r'The corresponding contact and t/u exchange diagrams appear in the appendix. These four graphs are not claimed to be an exhaustive native sm-full NC inventory.','Restricted ZZ-fusion topology; NC validation anchors NV01/NV02 pending.')
gf('S33b','NC Higgs-associated bottom-pair production','NC_Hbb',r'An allowed $ZZ\to HH^*$ topology in $e^-\mu^+Hb\bar b$.',r'The accompanying pair can be Higgs-like; this illustrates the same overlap issue that must be resolved for A05.','N05 process card; representative graph, rates pending.')
gf('S34','NC HZ: neutral exchange and lepton radiation','NC_HZ',r'Allowed neutral-current lepton radiation together with ZZ fusion producing a Higgs.',r'One cannot replace W by Z indiscriminately: no tree-level neutral triple-gauge vertex is assumed.','Representative N06 topology.')
gf('S34b','NC ZZ: two neutral-boson emissions','NC_ZZ',r'Neutral exchange between the lepton lines, with two radiated Z bosons decaying to bottoms.',r'NC Z-associated production is illustrated separately in the appendix.','Representative N07 topology.')
slide('S35','Forward charged leptons and momentum transfer',r'''\begin{center}\begin{tikzpicture}[>=Stealth,x=1cm,y=1cm]
\draw[dashed,gray](-4,0)--(4,0);\draw[fermion](-4,0)--(-1,0);\draw[fermion](-1,0)--(3.6,.8);\draw[photon](-1,0)--(.3,-1.25);
\draw[gray] (.2,0) arc(0:10:1.2);\node[above]at(-3,0){$e^-(E_e)$};\node[above]at(2.4,.65){$e^-(E'_e)$};\node[right]at(.35,-1.2){$\gamma^*/Z^*$};\node at(1,.17){$\theta_e$};\fill(-1,0)circle(1.4pt);
\end{tikzpicture}\end{center}
\[Q_e^2=-(p_e-p'_e)^2\simeq2E_eE'_e(1-\cos\theta_e),\quad Q_\mu^2=-(p_\mu-p'_\mu)^2.\]
At low $Q^2$, photon-pole behaviour, finite lepton masses and generation regularization require scrutiny. A charged lepton outside acceptance may produce apparent missing momentum. No NC veto efficiency is available yet.''','Massless scattering illustration; no generated NC event or detector prediction.')
# Part VIII
start('VIII. Cross sections','cross_sections')
slide('S36','Stable HH to four bottoms: physical normalization',block('External narrow-width signal normalization',r'''\[\sigma_{HH\to4b}=\sigma_{HH}\,[\mathrm{BR}(H\to b\bar b)]^2.\]
\[\mathrm{BR}=0.582,\qquad \mathrm{BR}^2=0.338724.\]
\[\sigma_{HH}^{\rm SM}=0.07428404\ \mathrm{fb},\qquad \boxed{\sigma_{HH\to4b}^{\rm SM}=0.02516179\ \mathrm{fb}}.\]''')+block('Important distinction',r'Native direct 4b samples use their own generator rates. No second branching factor is applied. External signal normalization and native coherent predictions require physical matching.',True),'Recovered cross_sections.csv, signal v1.3 normalization protocol.')
rows=[[n,f"{rates[s]['sigma_fb']:.8f}",f"{rates[s]['error_fb']:.3e}",f"{rates[s]['events']:,}"] for s,n in zip(ids,names)]
slide('S37','Validated inclusive P0 cross sections',table(['Sample',r'$\sigma$ [fb]',r'$\delta_{\rm int}$ [fb]','MC events'],rows,fs=r'\small',sep=4)+r'\textbf{Physics message:} the inclusive A01 rate is about 31 times the independently normalized HH signal rate. These are overlapping reference predictions, not a total-background sum.','Recovered v1.2.1 cross_sections.csv; seven million P0 events.')
pf('S37b','Inclusive rate hierarchy','figures/studies/rates.pdf',r'Native four-bottom templates span different resonance and continuum contributions. The hierarchy motivates reconstruction and rejection studies.','Recovered cross_sections.csv, P0; integration errors shown.')
slide('S38','NC cross sections: status and comparison with CC',table(['Sample','P0 rate [fb]','Status'],[['CC HH','$0.02516179$','Validated'],['N01 FULL','--','Not established'],['N02 EW','--','Not established'],['N03 QCD','--','Not established'],['N04 interference','--','Not established'],[r'N05 $Hb\bar b$','--','Not established'],['N06 HZ','--','Not established'],['N07 ZZ','--','Not established'],[r'N08 $Zb\bar b$','--','Not established']],align='lll',fs=r'\small')+r'No invented NC rates are used. The production framework and process cards are ready; native validation and numerical analysis remain next tasks.','Current recovered CC collection and NC package inventory.')
# Part IX
start('IX. Inclusive distributions','distributions')
pf('S39','Low-mass continuum: minimum opposite-charge pair mass','figures/gallery/min_mbb.pdf',r'$m_{b\bar b}^{\min}=\min_{i,j}\sqrt{(p_{b_i}+p_{\bar b_j})^2}$. A01 is strongly enhanced at low mass; all four opposite-charge combinations enter.')
pf('S40','Collinear continuum: minimum pair separation','figures/gallery/min_dr.pdf',r'$\Delta R_{\min}=\min_{i<j}\sqrt{(\Delta\eta)^2+(\Delta\phi)^2}$. All six pairs enter, not only the two Higgs candidates.')
slide('S40b','Angular separation in the laboratory',r"""\begin{columns}[T,onlytextwidth]\column{.48\textwidth}\centering
\begin{tikzpicture}[scale=1.5,>=Stealth]
\draw[->](-.25,0)--(2,0)node[right]{$\eta$};\draw[->](0,-.15)--(0,1.8)node[above]{$\phi$};
\fill[fblue](.5,.5)circle(.035)node[below left]{$b_i$};\fill[fhiggs](1.1,1.15)circle(.035)node[above right]{$b_j$};
\draw[dashed,gray](.5,.5)circle(.4);\draw[dashed](.5,.5)--(1.1,.5)node[midway,below]{$\Delta\eta$}--(1.1,1.15)node[midway,right]{$\Delta\phi$};\draw[very thick,AGHred](.5,.5)--(1.1,1.15)node[midway,above left]{$\Delta R$};\node[font=\scriptsize]at(.5,.04){$R=0.4$};
\end{tikzpicture}\column{.48\textwidth}
\[\Delta R_{ij}=\sqrt{(\Delta\eta)^2+(\Delta\phi)^2}.\]
Take the shortest periodic azimuthal difference. Minimize over all six distinct pairs. The $R=0.4$ circle illustrates the later resolution requirement, not jet clustering.
\end{columns}""",'Analytic geometry; schematic positions, not a sampled event.')
pf('S41','Ordered bottom momenta: leading and second parton','figures/panels/bottom_pt12.pdf',r'Bottoms are ordered by transverse momentum, not laboratory energy. The leading partons do not necessarily expose the soft continuum as clearly as the fourth parton.')
pf('S41b','Ordered bottom momenta: third and softest parton','figures/panels/bottom_pt34.pdf',r'The softest-bottom spectrum motivates the common all-bottom $p_T$ threshold. A01 is concentrated at smaller $p_{T,b_4}$.')
pf('S42','Asymmetric laboratory acceptance','figures/panels/acceptance.pdf',r'The beam asymmetry shifts the laboratory pseudorapidity distribution. The broad $|\eta_b|<5$ cut alone retains almost all samples.')
pf('S43','Correlated continuum observables: mass and separation','figures/panels/2D_min_mbb__min_dr.pdf',r'Absolute density per physical bin area. Low masses and close pairs are correlated. Independent rejection efficiencies must not be multiplied.','P0 PL00 original 2D bins, common log colour scale. White: zero observed weight.')
slide('S44','Reconstructing the two Higgs candidates',r'''\begin{center}\begin{tikzpicture}[x=1cm,y=1cm, dot/.style={circle,draw=fblue,thick,minimum size=6mm,inner sep=0pt,font=\small}]
\node[dot](a)at(0,1.5){$b_1$};\node[dot](b)at(0,0){$b_2$};\node[dot](c)at(2.7,1.5){$\bar b_1$};\node[dot](d)at(2.7,0){$\bar b_2$};\draw[fhiggs,very thick](a)--(c);\draw[fnu,very thick](b)--(d);\node at(1.35,2.1){Pairing A};
\begin{scope}[xshift=5.6cm]\node[dot](a)at(0,1.5){$b_1$};\node[dot](b)at(0,0){$b_2$};\node[dot](c)at(2.7,1.5){$\bar b_1$};\node[dot](d)at(2.7,0){$\bar b_2$};\draw[fhiggs,very thick](a)--(d);\draw[fnu,very thick](b)--(c);\node at(1.35,2.1){Pairing B};\end{scope}
\end{tikzpicture}\end{center}
\[D_{HH}(\mathcal P)=(m_a-m_H)^2+(m_b-m_H)^2,\qquad D_{HH}=\min_{\mathcal P=A,B}D_{HH}(\mathcal P).\]
Choose the minimum before applying mass cuts. Order the two reconstructed candidates by laboratory energy, with deterministic tie handling. The algorithm uses bottom charge at parton level.''','Actual v1.2.1 reconstruction convention; illustrative pairing geometry.')
pf('S45','Reconstructed Higgs and Z mass structures','figures/panels/resonance_mass.pdf',r'The centered bin includes 125 GeV without splitting the on-shell signal. Z-rich samples peak near 91.2 GeV. The narrow signal peak is not detector resolution.')
pf('S46','The resonance mass plane: HH versus A01','figures/panels/2D_m1__m2.pdf',r'The two-dimensional distribution reveals HH, Z-rich and continuum populations. Dashed box indicates the future 110--130 GeV mass windows.','P0 PL00 original 2D bins; unit-area density; shared logarithmic scale.')
pf('S46b','The resonance mass plane: HZ versus ZZ','figures/panels/2D_mass_Z.pdf',r'HZ populates off-diagonal mass combinations, while ZZ populates the double-Z region. Reconstruction can also produce wrong-pair combinations.','P0 PL00 original 2D bins; unit-area density; shared logarithmic scale.')
pf('S47','Four-bottom invariant mass and the HH threshold','figures/gallery/m4b.pdf',r'$m_{4b}=\sqrt{(\sum_i p_i)^2}\geq250$ GeV for the on-shell dedicated signal. The other reference populations extend below that threshold.')
pf('S48','Higgs-candidate production kinematics','figures/panels/Hkin_pt.pdf',r'The two Higgs candidates are ordered by laboratory energy, so their $p_T$ distributions are not the leading and subleading $p_T$ spectra.')
pf('S48b','Global event activity and asymmetric rapidity','figures/panels/global.pdf',r'$H_T=\sum_i p_{T,i}$ measures scalar activity; $y_{4b}$ characterizes the longitudinal production boost.')
pf('S49','Missing momentum and recoil consistency','figures/panels/recoil.pdf',r'At exclusive LO, $p_T^{\rm miss}=p_{T,4b}$ and $m_{\rm recoil}=m_{\nu\nu}$. Stored histogram closures are exact; a raw-event audit remains separate.')
slide('S50','Competing resonance hypotheses',r'''\begin{block}{Use both opposite-charge pairings}
\[D_{HH}=\min_{\mathcal P}[(m_a-m_H)^2+(m_b-m_H)^2],\]
\[D_{ZZ}=\min_{\mathcal P}[(m_a-m_Z)^2+(m_b-m_Z)^2],\]
\[D_{HZ}=\min_{\mathcal P,\,H/Z\,\mathrm{assignment}}[(m_a-m_H)^2+(m_b-m_Z)^2].\]
\end{block}
\begin{alertblock}{Joint resonance preference (study)}
\[D_{HZ}-D_{HH}>0,\qquad D_{ZZ}-D_{HH}>0.\]
The scores are separate minima. The two conditions must be applied jointly to events, not multiplied as marginal efficiencies.
\end{alertblock}''','v1.2.1 reconstruction and HHCUT implementation.')
pf('S50b','Inclusive competing-resonance score plane','figures/panels/2D_DHZ_minus_DHH__DZZ_minus_DHH.pdf',r'The positive--positive quadrant favors HH. The signal is concentrated there; the A01 distribution also contains HH-like contributions.','P0 PL00; original score bins; focused range, full in-range normalization; white: zero weight.')
# Part X
start('X. Angular observables','angles')
slide('S51','From laboratory to the four-bottom rest frame',r'''\begin{block}{Reference direction and boost}
\[P_{4b}=(E_{4b},\bm P_{4b}),\quad \hat{\bm F}=\frac{\bm P_{4b}}{|\bm P_{4b}|},\quad\bm\beta=\frac{\bm P_{4b}}{E_{4b}},\quad\gamma=(1-\beta^2)^{-1/2}.\]
\[E_i^*=\gamma(E_i-\bm\beta\cdot\bm p_i),\]
\[\bm p_i^*=\bm p_i+\left[\frac{\gamma-1}{\beta^2}(\bm\beta\cdot\bm p_i)-\gamma E_i\right]\bm\beta.\]
\end{block}
\begin{block}{Rest-frame geometry}
$\sum_i\bm p_i^*=0$. Keep the laboratory flight direction as reference under the rotation-free boost. Degenerate axes are undefined and must be masked.
\end{block}''','Actual v1.2.1 rotation-free Lorentz-boost convention.')
slide('S52','Decay planes, raw and normalized angular observables',r'''\begin{columns}[T,onlytextwidth]\column{.47\textwidth}\centering
\begin{tikzpicture}[scale=.63,>=Stealth]
% Two planes share the candidate flight axis (schematic projection).
\fill[fblue!12](-3,-.25)--(2.6,-.25)--(3.4,1.9)--(-2.2,1.9)--cycle;
\fill[fnu!12](-3,-.25)--(2.6,-.25)--(2.0,-2.0)--(-3.6,-2.0)--cycle;
\draw[gray,dashed](-3.2,0)--(3.2,0);
\draw[->,fblue,thick](0,0)--(2.3,1.7)node[above]{$\bm p_1^*$};\draw[->,fblue,thick](0,0)--(2.6,-.25)node[below right]{$\bm p_2^*$};
\draw[->,fnu,thick](0,0)--(-2.4,-1.8)node[below]{$\bm p_3^*$};\draw[->,fnu,thick](0,0)--(-2.7,.1)node[above left]{$\bm p_4^*$};
\draw[->,fblue,very thick](0,0)--(-.3,2.45)node[left]{$\hat{\bm n}_{12}$};\draw[->,fnu,very thick](0,0)--(.7,-2.5)node[right]{$\hat{\bm n}_{34}$};
\draw[->,AGHred,very thick](0,0)--(1.25,2.6)node[above]{$\hat{\bm F}$};\fill(0,0)circle(2pt);
\end{tikzpicture}\par{\scriptsize Schematic projection; not a sampled event.}
\column{.51\textwidth}
\[\hat{\bm u}_i=\bm p_i^*/|\bm p_i^*|,\]
\[\bm q_{12}=\hat{\bm u}_1\times\hat{\bm u}_2,\quad \bm q_{34}=\hat{\bm u}_3\times\hat{\bm u}_4,\]
\[\hat{\bm n}_{ij}=\bm q_{ij}/|\bm q_{ij}|.\]
\end{columns}
\[O_\Phi=\bm q_{12}\cdot\bm q_{34},\quad O_\Theta=\bm q_{12}\cdot\hat{\bm F},\quad\cos\Theta=\hat{\bm n}_{12}\cdot\hat{\bm F}.\]
\[|\cos\chi|=\left|\frac{\bm p_1^*+\bm p_2^*}{|\bm p_1^*+\bm p_2^*|}\cdot\hat{\bm F}\right|.\]''','Actual analysis angular conventions; conceptual geometry.')
pf('S53','Inclusive raw angular observables','figures/panels/angular_raw.pdf',r'$O_\Phi=|\bm q_{12}||\bm q_{34}|\cos\Phi$ and $O_\Theta=|\bm q_{12}|\cos\Theta$. Raw observables include opening-angle information.')
pf('S53b','Inclusive normalized polar and Higgs flight angles','figures/panels/angular_norm.pdf',r'Normalized angles and Higgs flight direction retain geometric information distinct from raw cross products.')
pf('S54','Mass-dependent azimuthal structure','figures/panels/2D_m4b__O_Phi.pdf',r'The shape evolves with $m_{4b}$. Equal inclusive rates need not imply equal mass--angle templates. Only SM results are shown.','P0 PL00 original 2D bins; unit-area density, common log colour scale.')
pf('S54b','Mass-dependent raw polar structure','figures/panels/2D_m4b__O_Theta.pdf',r'Opening-angle information remains in the raw polar observable, motivating a future coupling-dependent comparison.','P0 PL00 original 2D bins; unit-area density.')
pf('S54c','Mass-dependent normalized polar structure','figures/panels/2D_m4b__cosTheta.pdf',r'Compare the normalized decay-plane normal relative to the lab flight axis in different invariant-mass regions.','P0 PL00 original 2D bins; unit-area density.')
pf('S54d','Mass-dependent Higgs flight direction','figures/panels/2D_m4b__abs_coschi.pdf',r'Production geometry varies with invariant mass. Do not equate SM shape discrimination with self-coupling sensitivity.','P0 PL00 original 2D bins; unit-area density.')
pf('S54e','Mass-sliced azimuthal shapes near threshold','figures/panels/slice_O_Phi_low.pdf',r'Normalize inside each specified mass interval. A05 is difficult to separate from HH in Higgs-like regions.','P0 PL00; original 250--300 and 300--400 GeV slices, all errors from stored arrays.')
# Part XI
start('XI. Selections and cutflows','selections')
slide('S55','Selection definitions: nominal chain versus study cuts',table(['Selection','Additional requirement'],[['PL00',r'Exactly two $b$, two $\bar b$; no added kinematic cuts'],['PL01',r'All $|\eta_b|<5$'],['PL01\_PT',r'All $p_{T,b}>20$ GeV'],['PL02',r'All six $\Delta R_{ij}>0.4$'],['PL03','Both $110<m_i<130$ GeV'],['HHCUT study',r'$D_{HZ}>D_{HH}$ and $D_{ZZ}>D_{HH}$']],align='ll',fs=r'\small')+block('Separate branches',r'PL\_REF = PL01 plus both mass windows (no additional $p_T$ or $\Delta R$ cuts). HHCUT is studied after PL02 and after PL03; not part of nominal PL03.'),'Actual stored common and study selection definitions.')
pf('S56','All-sample minimum-mass threshold scan','figures/studies/scan_min_mass.pdf',r'For $m_{b\bar b}^{\min}>20$ GeV, HH retains 98.14\% and A01 retains 52.09\%. Genuine massive resonance samples respond differently.','P0 candidate_cut_scan.csv; independent masks relative to PL00.')
pf('S56b','All-sample soft-bottom threshold scan','figures/studies/scan_softpt.pdf',r'At 20 GeV, HH retains 79.31\% while A01 retains 32.50\%. The gain must be judged with the other correlated cuts.','P0 candidate scan, parent PL00; MC parent-efficiency errors.')
pf('S56c','All-sample resolved-parton threshold scan','figures/studies/scan_min_dr.pdf',r'The independent $\Delta R_{\min}>0.4$ requirement retains 96.17\% of HH and 74.28\% of A01.','P0 candidate scan, parent PL00.')
pf('S56d','Double-Higgs mass windows: Z-resonance suppression','figures/studies/mass_rejection.pdf',r'Relative to PL02, the mass windows reject 97.82\% of HZ, 98.78\% of ZZ and 98.49\% of $Zb\bar b$. All observed idealized signal events are retained.','P0 cutflow, parent PL02; no realistic detector-mass efficiency implied.')
pf('S56e','Joint HHCUT: additional resonance rejection','figures/studies/hhcut_rejection.pdf',r'After PL03, HHCUT rejects 50.62\% of HZ, 82.73\% of ZZ and 68.31\% of $Zb\bar b$, but only 1.69\% of A05.','P0 joint event-level mask relative to PL03.')
pf('S56f','Selection correlations: minimum mass after PL03','figures/studies/scan_min_mass_PL03.pdf',r'For the 30 GeV additional threshold, HH retains 97.868\% and A01 retains 97.973\%. Strong inclusive discrimination need not survive the other cuts.','P0 candidate scan, parent PL03.')
# Cutflow native tables: every number from verified records.
base=['PL00','PL01','PL01_PT','PL02','PL03','STUDY_PL03_HHCUT'];head=['Sample','PL00','PL01','+PT','PL02','PL03','+HHCUT']
def cftab(field,fmt):return table(head,[[n]+[fmt(cf[(s,k)][field]) for k in base] for s,n in zip(ids,names)],fs=r'\footnotesize',sep=2.6)
slide('S57','Complete P0 cutflow: selected cross sections [fb]',cftab('sigma_fb',lambda v:f'{v:.6f}')+block('Physics message',r'After PL03, SM HH is $0.01923367$ fb (76.44\% retained). A01 is $0.02853927$ fb (96.34\% rejected). HHCUT reduces A01 to $0.02678686$ fb.')+r'{\footnotesize +HHCUT is a separate study. Appendix: counts, errors and relative efficiencies. The overlapping reference samples are not a signal-free background.}','Recovered P0 cutflow.csv; all stages verified.')
pf('S57b','Complete selection evolution: absolute cross sections','figures/studies/cutflow_rate.pdf',r'The complete baseline suppresses much of the low-mass inclusive population. The mass-window stage is especially important for Z-rich samples. Shaded final step is optional HHCUT.','P0 cutflow; independent MC and integration errors combined in quadrature.')
pf('S57c','Complete selection evolution: cumulative retention','figures/studies/cutflow_eff.pdf',r'Signal retention and reference suppression are computed relative to each sample-specific inclusive rate. No physical S/B is inferred.','P0 cutflow; covariance-aware cumulative efficiency errors.')
# Part XII
start('XII. Conclusions','conclusions')
slide('S58','The unresolved A05 overlap',plot('figures/panels/2D_mass_overlap.pdf','.46')+r'''\[\frac{\sigma_{\rm A05}^{\rm PL03}}{\sigma_{\rm A01}^{\rm PL03}}=\frac{0.052391}{0.028539}\simeq1.836.\]
The selected A05 rate exceeds FULL. The HH-like population motivates a native width, BR, resonance and decay-chain audit; the exact origin is not established.''','P0 PL00 mass plane; selected rates quoted from PL03 separately; review v2.0.')
slide('S59','Numerical reproducibility and statistical limitations',table(['Current independent presentation checks','Result'],[['P0 unique input chunks / events','70 / 7,000,000'],['Inclusive + mass-sliced arrays compared','784 + 441'],['Maximum preview array discrepancy','0.0'],['Maximum inclusive integral discrepancy',r'$6.03\times10^{-13}$ fb'],['Occupied P0 inclusive bin instances','107,292'],[r'Occupied bins with $N_{\rm eff}<25$','17,918 (16.70\%)'],['Earlier two-polarization legacy regression','73,290 arrays, difference 0']],align='lr',fs=r'\small')+r'\textbf{Limitations:} sparse bins are not precise predictions. This audit confirms numerical closure, not native signal/background matching or full raw-event convergence.','Current input_verification.json; prior independent review v2.0.')
slide('S60','Scientific roadmap and collaboration questions',block('Established',r'Complete P0 SM numerical comparison, inclusive differential distributions, baseline reconstruction, continuum and Z-resonance rejection studies.')+block('Immediate priorities',items('Resolve A05 resonance overlap and native normalization.','Validate NC generation and forward charged-lepton rejection.','Extend reducible and mixed-current flavour discovery.','Analyze the additional $\kappa_3$ signal benchmarks.'))+block('Physics objective',r'Construct matched differential coupling templates and test the equal-inclusive-rate ambiguity before a final optimized selection or detector-level sensitivity.',True),'Project scientific roadmap; current results are LO parton level.')
# Backup: diagram completeness, source tables and supplementary distributions.
start('Backup. Diagrams','backup_diagrams','backup')
for i,(a,b,la,lb) in enumerate([('CC_s','CC_q','Trilinear','Contact'),('CC_t','CC_u','t-channel','u-channel')],1):
 slide(f'B{i:02d}','CC HH decay topologies: '+la+' / '+lb,twographs(a,b,la,lb)+r'\medskip Both Higgs bosons decay to $b\bar b$. This is a decay-augmented illustration of the restricted production diagrams, not an exhaustive direct 4b matrix element.','HHVBF signal and decay definitions; vector diagrams.')
gf('B03','EW continuum: virtual Z splitting','CC_EW-Z',r'Additional $Z^*\to b\bar b$ on the quark line. Unlike the photon, the Z propagator can also generate a resonance region.','', 'Representative A01/A02 tree graph.')
gf('B04','Higgs-associated production: bottom-line radiation','CC_Hbb_radiation',r'An allowed $Hbb$ Yukawa radiation example, distinct from the $HH^*$ graph. The A05 card admits both kinds of contributions.','', 'Representative A05 hard production plus H decay; not exclusive.')
slide('B05','NC HH: contact and exchange contributions',twographs('NC_q','NC_t','Contact $ZZHH$','t-channel $Z$ exchange')+r'\medskip Two corresponding restricted fusion topologies. The u-channel interchanges the Higgs momenta.','Restricted NC fusion illustration; not a fresh native diagram inventory.')
gf('B06','NC HH: u-channel Z exchange','NC_u',r'Identical outgoing Higgs momentum interchange. The restricted fusion sector has four corresponding production topologies.','', 'Representative restricted NC topology.')
slide('B07','NC continuum: mixed photon and Z mediators',twographs('NC_gammaZ','NC_Zgamma',r'$\gamma Z$',r'$Z\gamma$')+r'\medskip Both mediator combinations are allowed; the identity of the radiated neutral boson depends on the chosen representative graph.','Representative N01/N02 examples.')
gf('B08','NC continuum: ZZ-mediated fermion exchange','NC_ZZ_continuum',r'Two Z bosons attach to a fermion line, with additional neutral-boson splitting. This does not require a nonexistent neutral gauge self-vertex.','', 'Representative N01/N02 topology.')
gf('B09','NC Z-associated and Higgs-associated radiation','NC_Zbb',r'Lepton-line Z radiation and a virtual photon decaying to a bottom pair. N08 remains a prepared resonance-rich category.','', 'Representative N08 topology.')
gf('B10','NC Higgs radiation from a bottom line','NC_Hbb_radiation',r'Yukawa radiation of an on-shell H followed by H decay. This is distinct from the $ZZ\to HH^*$ example.','', 'Representative N05 topology.')
# Exact process cards: typeset in narrow line-broken table, no raw underscores outside escapes.
start('Backup. Configuration','backup_cards','backup')
for bid,cur in [('B11','A'),('B12','N')]:
 rows=[]
 for id in [cur+f'{i:02d}' for i in range(1,9)]:
  card=d['cards'][id].splitlines()[1].split(' > ')[1]; # strip common prefix for readability
  pre='ve vm~ ' if cur=='A' else 'e- mu+ ';card=card.removeprefix(pre)
  if ', (' in card:
   card=card.replace(', (',r'\newline(')
  card=card.replace('~',r'\textasciitilde{}').replace('<=',r'$\leq$').replace('^2',r'$^2$')
  rows.append([id,r'\texttt{'+card+'}'])
 body=r'\begin{center}\footnotesize\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.12}\begin{tabular}{lp{.84\linewidth}}\toprule ID & Suffix following the '+('neutrinos' if cur=='A' else 'charged leptons')+r'\\\midrule'+'\n'+'\n'.join(' & '.join(r)+r'\\' for r in rows)+r'\bottomrule\end{tabular}\end{center}'
 slide(bid,('CC' if cur=='A' else 'NC')+' native hard-process cards',body+r'{\scriptsize All use \texttt{sm-full}; exact machine-readable strings are included in the package. A04/N04 are candidate squared-order interference definitions, not verified independent rates.}', 'Actual generation package cards; displayed line breaks only.',fs=r'\footnotesize')
# More physics plots. Keep all plotted observable families represented.
start('Backup. Distributions','backup_distributions','backup')
backplots=[('B13','Minimum all-six-pair mass and all-six-pair separation','continuum_all',r'All-six-pair mass is different from the opposite-charge minimum; all separations contain six entries per event.'),('B14','Maximum opposite-charge mass and all opposite-charge masses','pair_mass',r'Four opposite-charge mass entries per event; multiplicities matter for absolute histograms.'),('B15','Fine Higgs mass bins and the 125 GeV boundary','mass_original',r'Original fine mass binning splits the on-shell peak around the boundary. Centered masses avoid interpreting roundoff as a physical double peak.'),('B16','Additional mass-reconstruction observables','mass_extra',r'Mean mass and maximum deviation complement the two individual masses.'),('B17','Mass asymmetry and pairing ambiguity','pairing_extra',r'Pairing-score gap and mass asymmetry diagnose near-degenerate reconstruction hypotheses.'),('B18','Higgs-candidate rapidities','Hkin_y',r'Laboratory rapidity of the energy-ordered candidates; asymmetric beams induce the negative boost.'),('B19','Candidate separation and momentum asymmetry','Hkin_other',r'Rapidity separation and relative transverse-momentum imbalance.'),('B20','Candidate transverse topology','HHsep',r'Candidate separation and azimuthal difference describe global topology.'),('B21','Leading and second bottom energies','energy12',r'Ordering follows transverse momentum. These are laboratory energy distributions.'),('B22','Third and fourth bottom energies','energy34',r'Energy spectra complement soft transverse-momentum information.'),('B23','Individual bottom acceptance','eta34',r'Third and fourth transverse-momentum-ordered bottoms.'),('B24','Global recoil energy and neutrino rapidity','recoil_extra',r'Neutrino-system recoil observables characterize genuine CC kinematics.'),('B25','Resonance-score distributions','scores',r'Separately minimized HH and HZ scores. A05 has a prominent HH-like population.'),('B26','Competing-resonance score differences','score_diffs',r'Positive differences favor the HH hypothesis; the joint mask is evaluated event by event.'),('B27','Scalar decay: two helicity angles','helicity',r'The nearly flat SM spectra are consistent with isotropic scalar decays in the stated rest frames.'),('B28','Additional signed and normalized angles','angular_extra',r'The signed plane angle retains orientation; $\cos\Phi$ is normalized.')]
for bid,title,key,msg in backplots:pf(bid,title,'figures/panels/'+key+'.pdf',msg)
pf('B28a','Centered first reconstructed mass: shape and absolute density','figures/gallery/m1_centered.pdf',r'Centered one-GeV bins include the on-shell 125 GeV value; normalization uses the complete stored in-range interval.')
pf('B28b','Centered second reconstructed mass: shape and absolute density','figures/gallery/m2_centered.pdf',r'Use both candidate masses to identify Z-like and Higgs-like populations.')
pf('B28c','ZZ distance and closest Z-mass hypothesis','figures/panels/DZZ_Z.pdf',r'Z proximity complements the HH score; the HHCUT evaluates competing assignments jointly.')
pf('B28d','Additional signed angular observables','figures/panels/signed_angles.pdf',r'Keep signed quantities distinct from the absolute angular distributions.')
pf('B28e','Second signed helicity angle and absolute azimuthal observable','figures/panels/signed_angles2.pdf',r'These supplemental observables use the same event reconstruction and masks.')
pf('B29','Correlation: softest-bottom pT versus minimum mass','figures/panels/2D_pt_b4__min_mbb.pdf',r'Correlated continuum-sensitive variables; no assumption of independent efficiencies.','P0 PL00 original physical 2D bins; unit-area density.')
pf('B30','Correlation: softest-bottom pT versus minimum separation','figures/panels/2D_pt_b4__min_dr.pdf',r'Joint kinematics expose soft and collinear structures.','P0 PL00; unit-area density.')
slide('B31','Additional angular definitions and helicity axes',r'''\[\cos\Phi=\hat{\bm n}_{12}\cdot\hat{\bm n}_{34},\quad
\phi_{\rm planes}=\operatorname{atan2}\left(\hat{\bm H}_1^*\cdot(\hat{\bm n}_{12}\times\hat{\bm n}_{34}),\hat{\bm n}_{12}\cdot\hat{\bm n}_{34}\right).\]
For each Higgs candidate, boost from the lab to the four-bottom rest frame and then to the candidate rest frame. The helicity axis is the candidate flight direction in the four-bottom rest frame, retained by the rotation-free second boost.
\[\cos\theta_i^*=\hat{\bm p}_{b_i}^{**}\cdot\hat{\bm H}_i^*,\qquad |\cos\theta_i^*|\leq1.\]
'''+block('Undefined configurations',r'Zero plane-normal magnitude or zero candidate flight vector makes the corresponding normalized observable undefined. Retain the analysis masks; do not insert physical zeros.'),'Analysis physics.py / extensions.py conventions.')
pf('B32','Inclusive SM mass-slice statistics','figures/studies/mass_slice_counts.pdf',r'Almost half of the signal is in the 250--400 GeV interval. These are simulated events, not expected experimental counts.','P0 PL00 actual stored mass-slice counts.')
pf('B33','Mass-sliced polar shapes near threshold','figures/panels/slice_O_Theta_low.pdf',r'The polar shape changes between the 250--300 and 300--400 GeV intervals.','P0 PL00; normalization within named slice.')
pf('B34','Mass-sliced Higgs flight angles','figures/panels/slice_abs_coschi_high.pdf',r'Mass-dependent angular information should be investigated across the full coupling scan.','P0 PL00; normalization within named 400--500 and 500--650 GeV slices.')
start('Backup. Selections','backup_selections','backup')
for bid,title,k,msg,parent in [('B35','Acceptance threshold scan','scan_eta','The current broad acceptance is not itself a strong rejection tool.','PL00'),('B36','Lower four-bottom invariant-mass thresholds','scan_m4b','Preserve the low-HH-mass region until coupling dependence is established.','PL00'),('B37','Missing transverse momentum thresholds','scan_ptmiss','At 20 GeV the relative signal retention is worse than for A01; not automatically beneficial.','PL00'),('B38','Recoil-mass thresholds','scan_recoil','A physically motivated variable need not improve the SM versus FULL comparison.','PL00'),('B39','Alternative double-mass windows','mass_windows','On-shell signal behaviour is idealized; tighter windows require realistic resolution studies.','PL02'),('B40','Joint resonance-distance thresholds','scan_HHCUT','More aggressive joint resonance preferences reduce reference populations and can also reduce signal.','PL03'),('B41','Candidate angular thresholds','scan_angle','The response to angular thresholds should be reassessed for the non-SM coupling templates.','PL00')]:pf(bid,title,'figures/studies/'+k+'.pdf',msg,'P0 candidate_cut_scan.csv, parent '+parent+'.')
slide('B42','P0 event-count cutflow (Monte Carlo)',cftab('selected',lambda v:f'{int(v):,}')+r'\textbf{Note:} these are simulated event counts, not expected experimental yields. Event weights are used to form physical cross sections.','P0 cutflow.csv; parent masks verified.')
slide('B43','P0 cumulative efficiencies [percent]',cftab('efficiency',lambda v:f'{100*v:.3f}')+r'Cumulative efficiencies are normalized to the corresponding PL00 cross section. The final HHCUT column is an additional study.','P0 cutflow.csv; weighted efficiencies.')
relative=[]
for s,n in zip(ids,names):
 relative.append([n,'100.0']+[f"{100*cf[(s,b)]['sigma_fb']/cf[(s,a)]['sigma_fb']:.3f}" for a,b in zip(base[:-1],base[1:])])
slide('B44','P0 relative step efficiencies [percent]',table(head,relative,fs=r'\footnotesize',sep=2.6)+r'Each step uses its actual preceding parent. The ratios are not independent; covariance-aware uncertainty columns are in the packaged cutflow table.','P0 cutflow.csv and parent-relative errors.')
slide('B45','P0 cross-section MC statistical errors [fb]',cftab('mc_error_fb',lambda v:f'{v:.2e}')+r'Finite-sample MC component of the cross-section uncertainty; values are not detector or theory-systematic errors.','P0 cutflow.csv. Full-precision numerical sidecars included.')
slide('B46','P0 cross-section integration errors [fb]',cftab('integration_error_fb',lambda v:f'{v:.2e}')+r'Integration component; preserve the distinction from finite-sample selection errors and correlated ratios.','P0 cutflow.csv. Full-precision numerical sidecars included.')
slide('B47','Alternative baseline branches and HHCUT',table(['Sample','PL\_REF [fb]','PL02+HHCUT [fb]','PL03+HHCUT [fb]'],[[n]+[f"{cf[(s,k)]['sigma_fb']:.6f}" for k in ['PL_REF','STUDY_PL02_HHCUT','STUDY_PL03_HHCUT']] for s,n in zip(ids,names)],fs=r'\footnotesize',sep=3)+r'PL\_REF uses acceptance and mass windows, not the full resolved baseline. The HHCUT variants have different parents.','P0 cutflow.csv; named alternative branches.')
start('Backup. Fit and references','backup_fit','backup')
h=sorted(d['historical'],key=lambda x:x['kappa3']);
for j,rs in enumerate([h[:12],h[12:]],1):
 slide('B'+str(47+j),'Historical P0 integration points ('+str(j)+'/2)',table([r'$\kappa_3$',r'$\sigma_{HH}$ [fb]',r'$\delta_{\rm int}$ [fb]'],[[f"{r['kappa3']:g}",f"{r['sigma_fb']:.7g}",f"{r['sigma_mc_err_fb']:.5g}"] for r in rs],fs=r'\footnotesize',sep=9)+r'30,000 events per historical point. These are not the million-event differential samples.','Original E1 historical signal scan_points.csv.')
slide('B50','Historical weighted-fit covariance',r'''\[\sigma(\kappa_3)=A+B\kappa_3+C\kappa_3^2,\qquad \chi^2/\mathrm{dof}=13.38/20.\]
\[\mathrm{Cov}(A,B,C)=10^{-8}\begin{pmatrix}1.31711&-1.18512&0.200616\\-1.18512&1.33188&-0.297316\\0.200616&-0.297316&0.0952131\end{pmatrix}\mathrm{fb}^2.\]
\[\kappa_3^{\min}=1.548782\pm0.000390,\qquad\kappa_3^{\rm alt}=2.097564\pm0.000781.\]
Uncertainties are propagation of the historical integration-fit covariance, not experimental precision. The new SM production anchor is independently normalized.''','Weighted fit recomputed from all 23 integration points; exact covariance in payload.')
# Reference slides and closing (separate from main or backup counts).
start('References','references','references')
slide('REF1','Scientific references: experiments and collider concept',r'''\begin{thebibliography}{9}\footnotesize
\bibitem{combo} ATLAS and CMS Collaborations, Combination of searches for Higgs boson pair production at 13 TeV, \emph{Phys. Rev. Lett.} \textbf{137}, 131803 (2026), \href{https://doi.org/10.1103/27s7-2frt}{doi:10.1103/27s7-2frt}, arXiv:2602.23991.
\bibitem{atlas} ATLAS Collaboration, HH combination, \emph{Phys. Rev. Lett.} \textbf{133}, 101801 (2024), \href{https://doi.org/10.1103/PhysRevLett.133.101801}{doi:10.1103/PhysRevLett.133.101801}.
\bibitem{cms} CMS-PAS-HIG-25-008, nonresonant HH in $bb\tau\tau$, 6 Aug 2026 (separate Run-3 result).
\bibitem{fcc} K. Piotrzkowski, FCC-$\mu e$: High Energy, High Luminosity Muon-Electron Collider \& Neutrino Factory at CERN, \href{https://arxiv.org/abs/2610.40451}{arXiv:2610.40451} (2026).
\end{thebibliography}''','Original publications; matched Run-2 table independently checked from publisher-version text.')
slide('REF2','Scientific references: theory and project provenance',r'''\begin{thebibliography}{9}\footnotesize
\bibitem{cao} Q.-H. Cao, K. Cheng, Y. Liu, X.-R. Wang, Measuring $hhWW$ coupling at lepton colliders, \emph{Phys. Rev. D} \textbf{109}, 073005 (2024), \href{https://doi.org/10.1103/PhysRevD.109.073005}{DOI}, arXiv:2312.07272.
\bibitem{han} T. Han, D. Liu, I. Low, X. Wang, Electroweak couplings of the Higgs boson at a multi-TeV muon collider, \emph{Phys. Rev. D} \textbf{103}, 013002 (2021), \href{https://doi.org/10.1103/PhysRevD.103.013002}{DOI}, arXiv:2008.12204.
\end{thebibliography}
\begin{block}{Internal sources}
Recovered SM collection 71003c13...; v1.2.1 analysis; HHVBF UFO model audit; signal v1.3; four background packages; independent review v2.0; interactive HTML preview.
\end{block}''','All numerical figures trace to the packaged P0 payload; detailed provenance registers included.')
blocks[sec].append(r'\begin{frame}[plain]\begin{tikzpicture}[remember picture,overlay]\node[inner sep=0pt] at (current page.center){\includegraphics[width=0.85\paperwidth,height=0.85\paperheight,keepaspectratio]{Thank_You_2.jpg}};\end{tikzpicture}\end{frame}'+'\n');slides.append({'id':'THANKS','part':part,'category':'closing','title':'Thank you','source':'Original supplied Thank_You_2.jpg','figure_files':'Thank_You_2.jpg','speaker_note':''})
# preamble uses original theme and native beamer structure
preamble=r'''\documentclass[aspectratio=1610,english]{beamer}
\usepackage[english]{babel}
\usepackage[T1]{fontenc}\usepackage[utf8]{inputenc}\usepackage{lmodern}
\usepackage{amsmath,amssymb,amsfonts,bm,mathtools}
\usepackage{booktabs,array,graphicx,adjustbox}
\usepackage{ragged2e,etoolbox,xpatch,tikz,pgfplots}
\pgfplotsset{compat=1.18}
\usetikzlibrary{arrows.meta,positioning,shapes.geometric,calc,patterns,angles,quotes}
\let\justify\justifying
\makeatletter\beamer@onlytextwidthtrue\makeatother
\definecolor{links}{HTML}{2A1B81}\definecolor{AGHgreen}{HTML}{0B7A53}
\definecolor{AGHred}{HTML}{A71930}\definecolor{courseblue}{RGB}{39,35,125}
\usetheme[parttitle=rightfooter]{AGH}
\AtBeginSection{}\AtBeginSubsection{}\AtBeginPart{}
\setbeameroption{hide notes}
\setbeamertemplate{navigation symbols}{}
\input{diagrams/tikz/styles.tex}
\author[Hamzeh Khanpour]{Hamzeh Khanpour}
\institute[AGH]{Faculty of Physics and Applied Computer Science\\AGH University of Krakow}
\title[FCC--$\mu e$: Higgs pairs]{Higgs-Pair Production and Higgs Self-Coupling at a Future Muon--Electron Collider}
\subtitle{Signal Dynamics, Standard Model Backgrounds and Differential Parton-Level Phenomenology}
\setbeamerfont{title}{size=\large}
\setbeamerfont{subtitle}{size=\footnotesize}
\setbeamerfont{author}{size=\normalsize}
\setbeamerfont{institute}{size=\footnotesize}
\setbeamerfont{date}{size=\footnotesize}
\date{P0 $\vert$ E1 $\vert$ $\sqrt{s}=1$ TeV}
\hypersetup{colorlinks,urlcolor=links,linkcolor=,pdfauthor={Hamzeh Khanpour},pdftitle={FCC-mue Higgs-pair phenomenology}}
\newcommand{\SourceLine}[1]{\par\vspace{2pt}{\fontsize{7}{8.5}\selectfont\color{AGHgreen}\textbf{Source:} #1\par}}
\setlength{\abovedisplayskip}{4pt}\setlength{\belowdisplayskip}{4pt}
\setlength{\parskip}{2pt}
\begin{document}
'''
for sec,b in blocks.items():(root/'sections'/f'{sec}.tex').write_text('\n'.join(b))
(root/(NAME+'.tex')).write_text(preamble+'\n'.join(r'\input{sections/'+k+'.tex}' for k in blocks)+'\n'+r'\end{document}'+'\n')
for i,r in enumerate(slides,1):r['logical_frame']=i
with (root/'SLIDE_INVENTORY.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=slides[0].keys());w.writeheader();w.writerows(slides)
assert {r['id'] for r in slides}>=set(registry); print('frames',len(slides),collections.Counter(r['category'] for r in slides));print('diagrams referenced',len({q for r in slides for q in r['figure_files'].split(';') if q.startswith('diagrams/')}))
