"""Execute already journal-enqueued native edits sequentially; never retry silently."""
import argparse,ctypes,json,os,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;os.chdir(ROOT);sys.path.insert(0,str(ROOT));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from ttv.core.execution_journal import ExecutionJournal,now

parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--queue',type=Path,required=True);parser.add_argument('--status',type=Path,required=True)
args=parser.parse_args();journal=ExecutionJournal('.private/development-journal')
state=dict(worker_pid=os.getpid(),finished=False,jobs=[])
def save():
    from ttv.agents.local_agents import atomic
    state['updated']=now();atomic(args.status,state)
awake=ctypes.windll.kernel32.SetThreadExecutionState if os.name=='nt' else None
if awake:awake(0x80000001)
try:
    save()
    for spec in json.loads(args.queue.read_text(encoding='utf-8'))['jobs']:
        existing=next(r for r in journal.records() if r['id']==spec['journal_id'])
        if existing['state']!='QUEUED':state['jobs'].append(dict(journal_id=existing['id'],state=existing['state'],not_restarted=True));save();continue
        report=Path(spec['verification'])/'instruction-edit-verification.json'
        item=dict(journal_id=existing['id'],state='RUNNING',output=spec['output']);state['jobs'].append(item);save()
        result=journal.run('M24',spec['tag'],spec['argv'],cwd=ROOT,timeout=14400,artifacts=[report],queued_id=existing['id'])
        proof=json.loads(report.read_text(encoding='utf-8')) if report.exists() else {}
        item['state']='SUCCEEDED' if result['state']=='SUCCEEDED' and proof.get('ok') else 'FAILED'
        if item['state']=='SUCCEEDED':
            if proof.get('submitted_prompt'):Path(spec['output']).with_suffix('.prompt.txt').write_text(proof['submitted_prompt']+'\n',encoding='utf-8')
            preview=ROOT/'.private/previews'/Path(spec['output']).name;preview.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(spec['output'],preview);item.update(preview=str(preview),owner_acceptance_pending=True)
        save()
    state['finished']=True;save()
finally:
    if awake:awake(0x80000000)
