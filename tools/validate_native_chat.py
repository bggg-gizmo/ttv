"""Owner-controlled issue #13 gate. Default is preflight; --run starts models.

Never stops owner jobs, retries failed gates, rebuilds or publishes anything.
"""
from pathlib import Path
import argparse
import datetime
import json
import os
import subprocess
import sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parents[1]/'src')]
from tools.validate_release_thinking import ValidationLease,active_validations,process_rows
from ttv.models.gguf_session import check_inference_storage as storage_ready
from tools.release_evidence import read,sha,require,EvidenceError
from tools.finalize_distribution_review import json_write
from ttv.core.execution_journal import ExecutionJournal

MODELS={'7b':'coder-7b-unrestricted','27b':'qwen35-27b-uncensored-iq3xxs'}


def validate_receipt(receipt,args):
    require(receipt.get('ok') is True and receipt.get('frozen') is True,'Native frozen gate did not pass')
    require(receipt.get('model')==MODELS[args.model] and receipt.get('history_kind')==args.history and receipt.get('thinking') is (args.thinking=='on'),'Native model/history/thinking profile differs')
    require(receipt.get('phone_disabled') is True and receipt.get('idle_no_worker_or_listener') is True,'Idle/offline lifecycle was not verified')
    require(receipt.get('visible_final_answer') is True and receipt.get('final_answer_chars',0)>0,'No visible final answer')
    require(receipt.get('pending_turns')==0 and receipt.get('lock_released') is True,'Pending turn or inference lock remains')
    require(receipt.get('context')==2048 and receipt.get('reply_tokens')==512 and receipt.get('auto_memory') is True and receipt.get('handoffs') is True,'Saved conversation configuration differs')
    require(receipt.get('max_gui_tick_gap_seconds',999)<2,'GUI responsiveness not verified')
    require(bool(receipt.get('final_reasoning_chars'))==bool(args.thinking=='on' and args.model=='27b'),'Reasoning policy mismatch')
    exits=receipt.get('worker_exit_codes',[])
    require(len(exits)==(2 if args.cancel_phase else 1) and all(type(x) is int for x in exits),'Owned worker exit evidence incomplete')
    require(len(receipt.get('host_artifact_sha256',''))==64,'Host artifact evidence missing')
    if args.history=='long':require(receipt.get('memory_fragments',0)>0,'No durable automatic memory')
    if args.cancel_phase:require(receipt.get('cancel_verified') is True and receipt.get('cancel_elapsed_seconds',999)<10,'Cancel did not pass')


def cleanup_validation_workers(operation,case,candidate,engines):
    """Only exact recorded children of this journaled validation process."""
    owned_path=case/'owned-workers.json'
    if not owned_path.exists():return []
    owned=read(owned_path)
    require(owned['host_pid']==operation['child_pid'],'Worker record belongs to a different host; no process stopped')
    ids={r['pid'] for r in owned['workers']};stopped=[]
    expected=(engines/'gguf/runtime/llama-server.exe').resolve()
    for row in process_rows():
        if row.get('ProcessId') in ids and row.get('ParentProcessId')==operation['child_pid'] and Path(row.get('ExecutablePath') or '').resolve()==expected:
            subprocess.run(['taskkill.exe','/PID',str(row['ProcessId']),'/T','/F'],check=True,capture_output=True,timeout=15)
            stopped.append(row['ProcessId'])
    return stopped


def run(args):
    root=Path(__file__).resolve().parents[1];candidate=args.candidate.resolve();manifest=candidate.parent/'p0-build-inputs.json'
    require(candidate.is_file() and manifest.is_file(),'Candidate and p0-build-inputs.json are required')
    inputs=read(manifest);require(sha(candidate)==inputs['executable_sha256'],'Candidate hash differs')
    require(bool(inputs.get('source_sha256')) and all((root/p).is_file() and sha(root/p)==h for p,h in inputs['source_sha256'].items()),'Candidate source inputs differ; do not reuse stale acceptance')
    require((args.engines/'gguf/runtime/llama-server.exe').is_file(),'Installed CPU backend not found')
    with ValidationLease():
        active=active_validations(process_rows(),{os.getpid(),os.getppid()})
        require(not active,'Existing owner inference/validation is active; no new test started: '+repr(active))
        starting_disk_free_bytes=storage_ready([root,candidate,args.case_root,args.engines])
        if not args.run:
            return dict(ok=True,preflight_only=True,inference_started=False,model=MODELS[args.model],history=args.history,thinking=args.thinking,case_kind=args.cancel_phase or 'complete',starting_disk_free_bytes=starting_disk_free_bytes)
        stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
        case=args.case_root/(args.model+'-'+args.history+'-'+args.thinking+'-'+(args.cancel_phase or 'complete')+'-'+stamp)
        case.mkdir(parents=True)
        journal=ExecutionJournal(case/'execution-journal')
        command=[str(candidate),'--ttv-native-chat-check',str(case),MODELS[args.model]]
        if args.history=='long':command.append('--long-history')
        if args.thinking=='off':command.append('--no-think')
        if args.cancel_phase:command+=['--cancel-phase',args.cancel_phase]
        report=case/'native-chat-live.json'
        env_keys=('TTV_ENGINE_ROOT','TTV_DATA_ROOT','TTV_INFERENCE_LOCK','HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','QT_QPA_PLATFORM')
        previous={k:os.environ.get(k) for k in env_keys}
        # A dedicated synthetic profile shares no owner history. An existing
        # canonical lock may be supplied explicitly for coordinated validation.
        os.environ.update(TTV_ENGINE_ROOT=str(args.engines.resolve()),TTV_DATA_ROOT=str(case/'profile'),
                          TTV_INFERENCE_LOCK=str(args.shared_lock or case/'inference.lock'),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
        os.environ.pop('QT_QPA_PLATFORM',None) # visible native GUI, not an offscreen smoke test
        request=dict(candidate_sha256=inputs['executable_sha256'],model=MODELS[args.model],history=args.history,
                     thinking=args.thinking,cancel_phase=args.cancel_phase,context=2048,reply_tokens=512,
                     auto_memory=True,handoffs=True,memory_batches_per_turn=2,timeout_seconds=5400,starting_disk_free_bytes=starting_disk_free_bytes,
                     objective='Ordinary native Send/live polling/Cancel with synthetic equivalent state; distinct from prior short-prompt QA')
        json_write(case/'request.json',request)
        operation=None
        try:
            print('Starting one owner-authorized native live gate. No owner job will be stopped or restarted.',flush=True)
            operation=journal.run('ISSUE-13','native-live-'+args.model,command,cwd=candidate.parent,timeout=5400,artifacts=[report])
            cleaned=cleanup_validation_workers(operation,case,candidate,args.engines)
            receipt=read(report) if report.exists() else {}
            native_errors=None
            try:validate_receipt(receipt,args)
            except EvidenceError as error:native_errors=str(error)
            result=dict(ok=operation['state']=='SUCCEEDED' and operation['exit_code']==0 and receipt.get('ok') is True and not cleaned,
                        operation=operation,candidate_sha256=inputs['executable_sha256'],receipt_sha256=sha(report) if report.exists() else None,
                        unexpected_owned_workers_cleaned=cleaned,owner_processes_stopped=False,case=str(case),published=False)
            if native_errors:result.update(ok=False,native_acceptance_error=native_errors)
            json_write(case/'execution-result.json',result)
            if not result['ok']:return result # retain failure; never auto-retry
            resumed=case/'native-chat-resume.json'
            resume=journal.run('ISSUE-13','native-restart-preferences',command[:4]+['--resume-only']+(['--no-think'] if args.thinking=='off' else [])+(['--long-history'] if args.history=='long' else []),
                               cwd=candidate.parent,timeout=120,artifacts=[resumed])
            result['resume_operation']=resume
            result['ok']=resume['state']=='SUCCEEDED' and resume['exit_code']==0 and read(resumed).get('ok') is True
            result['resume_receipt_sha256']=sha(resumed);json_write(case/'execution-result.json',result)
            return result
        finally:
            if operation is None:
                rows=journal.records()
                if rows:
                    operation=rows[-1]
                    cleanup_validation_workers(operation,case,candidate,args.engines)
            for key,value in previous.items():
                if value is None:os.environ.pop(key,None)
                else:os.environ[key]=value


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate',required=True,type=Path)
    parser.add_argument('--model',choices=MODELS,default='7b')
    parser.add_argument('--history',choices=('fresh','long'),default='fresh')
    parser.add_argument('--thinking',choices=('on','off'),default='off')
    parser.add_argument('--cancel-phase',choices=('loading','memory','generation'))
    parser.add_argument('--engines',type=Path,default=Path('G:/TTV/app/engines'))
    parser.add_argument('--case-root',type=Path,default=Path('G:/TTV/testing/P0-native-chat'))
    parser.add_argument('--shared-lock',type=Path)
    parser.add_argument('--run',action='store_true',help='Explicit owner authorization to run this one heavy gate')
    args=parser.parse_args()
    if args.cancel_phase=='memory' and args.history!='long':parser.error('Memory cancellation requires --history long')
    try:result=run(args)
    except (EvidenceError,OSError,ValueError,subprocess.SubprocessError) as error:
        print(json.dumps(dict(ok=False,error=str(error),inference_retried=False,published=False)));return 2
    print(json.dumps(result,indent=2));return 0 if result['ok'] else 1


if __name__=='__main__':raise SystemExit(main())
