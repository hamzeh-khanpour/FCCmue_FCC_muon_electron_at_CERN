"""Read-only discovery, immutable Condor batches, receipt-checked collection."""
import argparse, json, os, re, shutil, sys, tarfile, traceback
from pathlib import Path
from joint import *
from fccmue.common import jobdir, xurl, valid_tag, write_json
from fccmue.workflow import analysis_dir

GROUPS={'pilot':[1,2], 'richard':[-1,0,1,1.5,2,5,10], 'near':[.8,.9,1,1.1,1.2], 'all':cfg('physics')['kappa3']}

def receipt_for(parent,job,source,kind):
    good=[]
    for path in sorted((parent/'attempts').glob('*/receipt.json')):
        try:
            r=json.loads(path.read_text()); name='job_output.tar' if kind=='production' else 'analysis.json'
            data=path.parent/name
            if (r['status']!='PASS' or r['kind']!=kind or r['job']!=job or r['project_namespace']!=project_namespace(source)
                or r['production_signature']!=production_signature() or not data.is_file()): continue
            if kind=='production':
                if r['result']['job']!=job or r['result']['status']!='PASS' or r['result']['decayed']['events']!=job['events'] or r['result']['stable']['events']!=job['events'] or data.stat().st_size!=r['payload_bytes']: continue
            elif r['analysis_signature']!=analysis_signature(): continue
            good.append((path,data,r))
        except (OSError,ValueError,KeyError,TypeError) as e:
            print('Ignoring malformed receipt',path,str(e),file=sys.stderr)
    if len(good)>1:
        choice=parent/'accepted_attempt.json'
        if choice.is_file(): good=[x for x in good if str(x[0])==json.loads(choice.read_text())['receipt']]
        if len(good)!=1: raise ValueError('Ambiguous successful attempts: '+job['id']+' '+kind)
    return good[0] if good else None

def discover(source,energy,pols,group,include_supp=False,allow_no_old=False):
    source=Path(os.path.abspath(source)); targets=[j for j in grid() if j['energy']==energy and j['pol'] in pols and j['kappa3'] in GROUPS[group]]
    entries=[]; missing=[]; optional=[]
    def get(j):
        found=receipt_for(jobdir(source,j),j,source,'production')
        if not found: return None,'missing production receipt'
        _,path,r=found
        old=receipt_for(analysis_dir(source,j),j,source,'analysis')
        if old and old[2]['production_payload_sha256']!=r['payload_sha256']: raise ValueError('Old analysis refers to another production archive: '+j['id'])
        if not old and not allow_no_old and j['campaign']=='production': return None,'missing original analysis receipt'
        return {'job':j,'input':str(path),'payload_sha256':r['payload_sha256'],'payload_bytes':r['payload_bytes'],'result':r['result'],
                'old_input':str(old[1]) if old else None,'old_sha256':old[2]['analysis_sha256'] if old else None},None
    for j in targets:
        entry,reason=get(j)
        if entry: entries.append(entry)
        else: missing.append({'job':j['id'],'reason':reason})
    if include_supp:
        # Only the two fit points, not unrelated endpoints. Require complete CC/NC pair.
        from collections import defaultdict
        candidates=defaultdict(list)
        for j in grid('supplementary'):
            if j['energy']==energy and j['pol'] in pols and j['kappa3'] not in cfg('physics')['supplementary']:
                candidates[(j['pol'],j['kappa3'])].append(j)
        for key,jobs in sorted(candidates.items()):
            results=[get(j) for j in jobs]
            if all(x[0] for x in results) and len(jobs)==2: entries.extend(x[0] for x in results)
            else: optional.append({'pol':key[0],'kappa3':key[1],'status':'not available as complete CC/NC pair'})
    return {'source':str(source),'expected_baseline':len(targets),'available':len(entries),'missing':missing,'optional_missing':optional,'entries':entries}

def safe(s):
    s=str(s)
    if re.search(r'[\s,;"\x27$]',s): raise ValueError('Unsupported Condor path: '+s)
    return s

def prepare(args):
    report=discover(args.source,args.energy,args.pols,args.group,args.supplementary,args.allow_no_old)
    print(json.dumps({k:v for k,v in report.items() if k!='entries'},indent=2))
    if report['missing']: raise ValueError('Baseline inputs incomplete; no batch prepared')
    if not report['entries']: raise ValueError('No inputs')
    tag=valid_tag(args.tag); sd=Path(args.work).resolve()/tag; dest=Path(args.destination).resolve()/tag
    if not str(dest).startswith('/eos/'): raise ValueError('Destination must be CERN EOS')
    if dest.is_relative_to(Path(report['source'])) or Path(report['source']).is_relative_to(dest): raise ValueError('Use a separate EOS root outside original campaign')
    for p in (sd,dest,ROOT): safe(p)
    if dest.exists() or sd.exists(): raise ValueError('Existing batch tag; choose a fresh tag')
    sd.mkdir(parents=True); (sd/'logs').mkdir(); dest.mkdir(parents=True)
    manifest={**report,'tag':tag,'destination':str(dest),'joint_signature':signature(),'source_production_signature':production_signature()}
    write_json(sd/'jobs.json',manifest,exclusive=True)
    with tarfile.open(sd/'bundle.tar.gz','w:gz') as t:
        for f in ('joint.py','workflow2d.py','plot2d.py','upstream'):
            t.add(ROOT/f,arcname=f,filter=lambda m:None if '__pycache__' in Path(m.name).parts else m)
    rows=['universe = vanilla',f'executable = {safe(ROOT/"worker.sh")}',f'initialdir = {safe(sd)}',
          'arguments = $(jobid) $(oldflag)','should_transfer_files = YES','when_to_transfer_output = ON_EXIT',
          f'transfer_input_files = {sd}/bundle.tar.gz,{sd}/jobs.json,$(inputs)',
          'transfer_output_files = joint.npz,joint_receipt.json',
          'output_destination = $(destination)/$(ClusterId).$(ProcId)/','MY.XRDCP_CREATE_DIR = True',
          'output = logs/$(jobid).$(ClusterId).$(ProcId).out','error = logs/$(jobid).$(ClusterId).$(ProcId).err','log = logs/$(jobid).$(ClusterId).$(ProcId).log',
          '+FCCmueKind = "double-differential"',f'+FCCmue2DTag = "{tag}"','+FCCmueJobId = "$(jobid)"',
          'request_cpus = 1','request_memory = 2GB','request_disk = 4GB','+JobFlavour = "workday"','max_materialize = 24',
          'queue jobid,oldflag,inputs,destination from (']
    # Queue columns separated by whitespace. Commas in transfer list would split fields;
    # use a separate old-file macro with a leading comma constructed by queue variable.
    rows[-1]='queue jobid,oldflag,inputfile,oldfile,destination from ('
    rows[rows.index(f'transfer_input_files = {sd}/bundle.tar.gz,{sd}/jobs.json,$(inputs)')]=f'transfer_input_files = {sd}/bundle.tar.gz,{sd}/jobs.json,$(inputfile),$(oldfile)'
    # For no old analysis transfer a small local placeholder named no_old.json.
    (sd/'no_old.json').write_text('{}\n')
    for e in report['entries']:
        j=e['job']; inp=safe(xurl(e['input'])); old=safe(xurl(e['old_input'])) if e['old_input'] else safe(sd/'no_old.json')
        rows.append(f'{j["id"]} {int(bool(e["old_input"]))} {inp} {old} {safe(xurl(dest/j["id"]))}')
    rows.append(')'); (sd/'jobs.sub').write_text('\n'.join(rows)+'\n')
    shutil.copy2(sd/'jobs.json',dest/'jobs.json')
    print('Prepared, not submitted:',sd/'jobs.sub')

def worker(jobid,oldflag):
    m=json.loads(Path('jobs.json').read_text()); entry=next(e for e in m['entries'] if e['job']['id']==jobid)
    receipt={'job':entry['job'],'joint_signature':signature(),'manifest_digest':digest_obj(m),'production_payload_sha256':entry['payload_sha256']}
    try:
        if m['joint_signature']!=signature() or m['source_production_signature']!=production_signature(): raise ValueError('Worker signature mismatch')
        run_archive(entry,'job_output.tar','analysis.json' if oldflag else None,'joint.npz')
        receipt.update(status='PASS',sha256=sha('joint.npz')); code=0
    except Exception as e:
        traceback.print_exc();receipt.update(status='FAIL',error=str(e));code=1
        np.savez_compressed('joint.npz',failure=np.array(str(e)))
    write_json('joint_receipt.json',receipt); return code

def collect(manifest,out):
    m=json.loads(Path(manifest).read_text()); dest=Path(m['destination']); accepted=[]; bad=[]
    if m['joint_signature']!=signature(): raise ValueError('Collector source signature mismatch')
    for e in m['entries']:
        j=e['job']; valid=[]
        for p in sorted((dest/j['id']).glob('*/joint_receipt.json')):
            try:
                r=json.loads(p.read_text()); f=p.parent/'joint.npz'
                if r['status']!='PASS' or r['job']!=j or r['joint_signature']!=signature() or r['manifest_digest']!=digest_obj(m) or r['production_payload_sha256']!=e['payload_sha256'] or sha(f)!=r['sha256']: continue
                a=read_npz(f); md=meta(a)
                if md['job']!=j or md['status']!='PASS' or md['total'][0]!=j['events'] or md['production_payload_sha256']!=e['payload_sha256'] or md['joint_signature']!=signature() or md['archived_analysis_sha256']!=e['old_sha256']: continue
                valid.append((f,r))
            except (OSError,KeyError,ValueError,TypeError) as exc: print(p,exc,file=sys.stderr)
        if len(valid)!=1: bad.append({'job':j['id'],'valid_attempts':len(valid)})
        else: accepted.append((j,valid[0]))
    print(json.dumps({'expected':len(m['entries']),'validated':len(accepted),'missing_or_duplicate':bad},indent=2))
    if bad: raise ValueError('Incomplete/duplicate batch; inspect receipts and Condor logs before collecting')
    out=Path(out);out.mkdir(parents=True,exist_ok=False);(out/'statistics').mkdir()
    records=[]
    for j,(f,r) in accepted:
        d=out/'statistics'/(j['id']+'.npz');shutil.copy2(f,d)
        records.append({'job':j,'file':str(d.relative_to(out)),'sha256':r['sha256'],'production_payload_sha256':r['production_payload_sha256']})
    write_json(out/'manifest.json',{'status':'COMPLETE','joint_signature':signature(),'source_manifest':m,'records':records})
    print('Collected:',out)

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    for cmd in ('inventory','prepare'):
        q=sub.add_parser(cmd);q.add_argument('--source',default=cfg('cern_paths')['eos']);q.add_argument('--energy',choices=['E1','E2'],default='E1');q.add_argument('--pols',nargs='+',type=int,choices=cfg('physics')['polarizations'],default=[80]);q.add_argument('--group',choices=GROUPS,default='all');q.add_argument('--supplementary',action='store_true');q.add_argument('--allow-no-old',action='store_true')
        if cmd=='prepare':
            q.add_argument('--tag',required=True);q.add_argument('--work',default=str(ROOT/'batches'));q.add_argument('--destination',default='/eos/user/h/hakhanpo/FCCmue_HHVBF_4b_DoubleDifferential_v1_0/batches')
    q=sub.add_parser('worker');q.add_argument('jobid');q.add_argument('oldflag',type=int,choices=[0,1]);q=sub.add_parser('collect');q.add_argument('--manifest',required=True);q.add_argument('--out',required=True)
    a=p.parse_args()
    if a.command=='inventory':
        r=discover(a.source,a.energy,a.pols,a.group,a.supplementary,a.allow_no_old);print(json.dumps({k:v for k,v in r.items() if k!='entries'},indent=2));return int(bool(r['missing']))
    if a.command=='prepare': prepare(a)
    if a.command=='worker': return worker(a.jobid,a.oldflag)
    if a.command=='collect': collect(a.manifest,a.out)
    return 0
if __name__=='__main__': sys.exit(main())
