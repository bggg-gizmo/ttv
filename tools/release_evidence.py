"""Reconcile real release evidence without creating retrospective executions.

Reading this module never runs an application, provisions a model or publishes.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import sqlite3

SOURCE = '9c5aeda57bb6ddad1d4753afd6b5fe03052a6089'
EXE_SHA = '20155deb720af9c12418a87eeb145e543ae3b8b6452b79820105f98d90594b47'
GATES = ('selector-7b','selector-27b','7b-thinking','7b-no-think','27b-thinking','27b-no-think')
PINS = {
 '27b-thinking-retry-20261231-183223/gguf-startup-verification.json':'b8dc63ed0b7119d7a1a7fad6e16f5c5c01c18238e1cad9b2e3eb2d1a69d1263e',
 '27b-no-think-retry-20261231-184843/gguf-startup-verification.json':'73216816c15a8cbbe15601f6206d2e1f9cca5f66f5373165a761281526e4f1f7',
 '27b-no-think-retry-20261231-184843/process-execution.json':'48b3c7e18e610dbd167e50aea280a5bda0867fa9ef57b322002fde5faecd8798',
}

class EvidenceError(ValueError): pass

def read(path): return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''): h.update(block)
    return h.hexdigest()

def require(condition, message):
    if not condition: raise EvidenceError(message)

def zero_exit(value): return type(value) is int and value == 0

def journals_read_only(directory):
    path=Path(directory)/'journal.sqlite3'
    if not path.is_file() or path.stat().st_size==0: return []
    db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='operations'").fetchone()
        return [json.loads(row[0]) for row in db.execute('SELECT record FROM operations')] if exists else []
    finally: db.close()

def validate_native(tag, data):
    model='qwen35-27b-uncensored-iq3xxs' if '27b' in tag else 'coder-7b-unrestricted'
    require(data.get('ok') is True and data.get('frozen') is True and data.get('state')=='complete',tag+': native gate incomplete')
    require(data.get('model')==model,tag+': wrong model')
    if tag.startswith('selector'):
        checks=data.get('checks',[])
        require(len(checks)==3 and all(x.get('selected')==model for x in checks),tag+': selector mismatch')
        require(data.get('phone_off') is True and data.get('agent_permissions_off') is True,tag+': permissions changed')
        return
    disabled=tag.endswith('no-think')
    require(data.get('thinking_disabled_requested') is disabled,tag+': mode mismatch')
    require(data.get('cancel_reason') is None and data.get('elapsed_seconds',1501)<=1500,tag+': cancelled or deadline exceeded')
    require(data.get('context_tokens')==(2048 if '27b' in tag else 8192),tag+': context changed')
    require(data.get('shards')==(7 if '27b' in tag else 3),tag+': shard count changed')
    require(data.get('model_bytes')==(11186387808 if '27b' in tag else 4683081440),tag+': model bytes changed')
    if '27b' in tag:
        require(data.get('cpu_launch_flags')==['--batch-size','32','--ubatch-size','32','--no-repack'],tag+': CPU memory profile changed')
    require(data.get('same_owned_process') is True and data.get('owned_process_closed') is True and data.get('startup_log_present') is True,tag+': lifecycle incomplete')
    for key in ('fresh_process','hot_reused','native_saved_reply'):
        value=data.get(key,{})
        require(value.get('nonempty') is True and value.get('expected_word') is True,tag+': missing final answer')
    native=data['native_saved_reply'];rendered=data.get('native_rendered_delivery',{})
    require(native.get('same_owned_process') is True and native.get('thinking_enabled') is not disabled,tag+': saved controls/reuse mismatch')
    require(rendered.get('answer_visible') is True and rendered.get('reasoning_separate') is True and rendered.get('selected_model')==model,tag+': native rendering mismatch')
    counts=[data.get(k,{}).get('reasoning_chars',0) for k in ('fresh_process_stream','hot_reused_stream')]+[native.get('reasoning_chars',0)]
    if disabled or tag.startswith('7b-'):
        require(all(x==0 for x in counts) and rendered.get('reasoning_visible') is False,tag+': unexpected reasoning')
    else:
        require(all(x>0 for x in counts) and rendered.get('reasoning_visible') is True,tag+': model reasoning missing')

def validate_process(proof, receipt_sha, expected_args, executable_sha=EXE_SHA):
    require(proof.get('executable_sha256')==executable_sha,'Execution executable hash mismatch')
    require(proof.get('receipt_sha256')==receipt_sha,'Execution receipt hash mismatch')
    require(proof.get('timeout_seconds')==1500,'Execution deadline changed')
    if 'operation' in proof:
        operation=proof['operation']
        require(isinstance(operation,dict),'No recorded execution operation')
        require(operation.get('state')=='SUCCEEDED' and zero_exit(operation.get('exit_code')) and operation.get('finished'),'No observed successful process completion')
        require(operation.get('failure') is None,'Execution recorded a failure')
        expected=hashlib.sha256(json.dumps(expected_args).encode()).hexdigest()
        require(operation.get('command_sha256')==expected,'Execution command mismatch')
        require(any(a.get('sha256')==receipt_sha for a in operation.get('artifacts',[])),'Journal does not bind this receipt')
        return dict(kind='observed_journal_execution',operation_id=operation['id'],exit_code=operation['exit_code'])
    require(proof.get('arguments')==expected_args,'External execution arguments mismatch')
    require(zero_exit(proof.get('returncode')) and proof.get('timed_out') is False and proof.get('ok') is True,'No observed successful external process completion')
    require(proof.get('native_ok') is True and proof.get('backend_closed') is True,'External native completion missing')
    return dict(kind='external_process_capture',operation_id=None,exit_code=proof['returncode'])

def resolve(root):
    root=Path(root);state=root/'.private/release-9c5aeda'
    exe=root.parent/'ttv-distribution-9c5aeda-isolated/app/BGGremlin-TTV.exe'
    require(sha(exe)==EXE_SHA,'Reconstructed EXE hash mismatch')
    original=read(state/'validation.json')
    require(original.get('executable_sha256')==EXE_SHA,'Original reconstruction executable identity differs')
    records={r['id']:r for r in journals_read_only(root/'.private/development-journal')}
    for name,pin in PINS.items(): require(sha(state/name)==pin,'Supplied retry hash changed: '+name)
    attempts=[];selected={};blockers=[]
    def inspect(tag,path,proof=None,native_destination=None,proof_path=None,journal_path=None):
        path=Path(path);digest=sha(path);data=read(path)
        entry=dict(gate=tag,receipt=str(path.relative_to(state)).replace('\\','/'),sha256=digest,native_passed=False,process_status='UNKNOWN',eligible=False)
        entry['native_state']=data.get('state');entry['cancel_reason']=data.get('cancel_reason')
        entry['error']=data.get('error');entry['elapsed_seconds']=data.get('elapsed_seconds')
        entry['starting_available_bytes']=data.get('starting_available_bytes');entry['minimum_available_bytes']=data.get('minimum_available_bytes')
        if proof:
            if proof_path:
                entry['process_evidence']=dict(path=str(Path(proof_path).relative_to(state)).replace('\\','/'),sha256=sha(proof_path))
            if journal_path:
                entry['journal_path']=str(Path(journal_path).relative_to(root)).replace('\\','/')
            operation=proof.get('operation')
            entry['observed_execution']=(dict(kind='journal',operation_id=operation.get('id'),state=operation.get('state'),exit_code=operation.get('exit_code')) if operation else
                                         dict(kind='external',exit_code=proof.get('returncode'),timed_out=proof.get('timed_out')))
            if type(entry['observed_execution']['exit_code']) is int and entry['observed_execution']['exit_code']!=0:
                entry['process_status']='OBSERVED_NONZERO_EXIT'
        try:
            validate_native(tag,data);entry['native_passed']=True
            args=[str(exe),'--ttv-gguf-startup-check',str(native_destination or path.parent),data['model']]
            if tag.startswith('selector'):args+=['--selectors-only']
            if tag.endswith('no-think'):args+=['--no-think']
            require(proof is not None,'Actual process completion was not captured')
            entry['process']=validate_process(proof,digest,args);entry.update(process_status='EXIT_ZERO_OBSERVED',eligible=True)
        except EvidenceError as error: entry['limitation']=str(error)
        attempts.append(entry)
        if entry['eligible']: selected[tag]=dict(receipt=data,provenance=entry)
    for tag in GATES:
        path=state/tag/'gguf-startup-verification.json'
        if not path.exists():continue
        identifier=original.get('journal_ids',{}).get('reconstructed-'+tag)
        record=records.get(identifier)
        proof=dict(executable_sha256=EXE_SHA,receipt_sha256=sha(path),timeout_seconds=1500,operation=record) if record else None
        inspect(tag,path,proof,journal_path=root/'.private/development-journal/journal.sqlite3' if record else None)
    inspect('27b-thinking',state/'27b-thinking-retry-20261231-183223/gguf-startup-verification.json')
    path=state/'27b-no-think-retry-20261231-184843/gguf-startup-verification.json'
    external=path.parent/'process-execution.json'
    proof=read(external);inspect('27b-no-think',path,proof,proof_path=external)
    pending=[]
    for folder in sorted(state.glob('27b-thinking-exit-proof-*')):
        if not folder.is_dir():continue
        path=folder/'gguf-startup-verification.json';execution=folder/'process-execution.json'
        if path.exists() and execution.exists():
            proof=read(execution)
            rows=journals_read_only(folder/'execution-journal')
            require(any(row==proof.get('operation') for row in rows),'Exit proof does not match the real execution journal')
            request=read(folder/'request.json') if (folder/'request.json').exists() else {}
            native_destination=request.get('native_destination')
            if native_destination:
                native=Path(native_destination)/'gguf-startup-verification.json'
                require(native.is_file() and sha(native)==sha(path),'Live receipt and retained evidence copy differ')
            inspect('27b-thinking',path,proof,native_destination,execution,folder/'execution-journal/journal.sqlite3')
        else:pending.append(folder.name)
    for tag in GATES:
        if tag not in selected:
            latest=next((a for a in reversed(attempts) if a['gate']==tag),{})
            detail=latest.get('cancel_reason') or latest.get('limitation') or 'no completed attempt'
            blockers.append(tag+': no complete native-plus-process evidence; latest result: '+detail)
    if '27b-thinking' not in selected and pending:blockers.append('Thinking exit proof pending; do not start another run: '+', '.join(pending))
    layout_path=state/'all-studios-final/packaged-studio-verification.json'
    layout=read(layout_path)
    require(layout.get('ok') is True and layout.get('frozen') is True and len(layout.get('tabs',[]))==18,'Existing 18-studio layout gate invalid')
    return dict(ok=not blockers,source_commit=SOURCE,executable_sha256=EXE_SHA,selected=selected,attempts=attempts,
                blockers=blockers,pending_executions=pending,layout=layout,layout_sha256=sha(layout_path),original_validation_sha256=sha(state/'validation.json'))
