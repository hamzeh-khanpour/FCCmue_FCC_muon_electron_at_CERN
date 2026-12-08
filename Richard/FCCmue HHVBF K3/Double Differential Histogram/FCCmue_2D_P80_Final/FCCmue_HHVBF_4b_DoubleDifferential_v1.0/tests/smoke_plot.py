"""Synthetic end-to-end rendering test; does not use FCC physics events."""
import sys,tempfile,subprocess,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'upstream/tests')]
from joint import *
from test_core import write_toy
from fccmue.common import write_json
with tempfile.TemporaryDirectory() as td:
    t=Path(td);d=t/'data';d.mkdir();records=[]
    for k in (1,2):
        j=next(z.copy() for z in grid() if z['energy']=='E1' and z['channel']=='CC' and z['pol']==80 and z['kappa3']==k);j['events']=200
        f=t/'toy.lhe.gz';write_toy(f,200,seed=100+k);a=analyze_joint(f,j,.04*(1 if k==1 else 1.05),.001)
        p=d/(j['id']+'.npz');np.savez_compressed(p,**a);records.append({'job':j,'file':p.name,'sha256':sha(p)})
    write_json(d/'manifest.json',{'status':'COMPLETE','joint_signature':signature(),'records':records})
    subprocess.run([sys.executable,str(ROOT/'plot2d.py'),'--data',str(d),'--out',str(t/'plots'),'--channels','CC','--selections','S0','--observables','cosTheta','--groups','richard'],check=True)
    pdfs=list((t/'plots').rglob('*.pdf'));pngs=list((t/'plots').rglob('*.png'));assert len(pdfs)==7 and len(pngs)==7,(len(pdfs),len(pngs));print('PASS: 7 PDFs, 7 PNGs, tables and diagnostics produced from toy events.')
