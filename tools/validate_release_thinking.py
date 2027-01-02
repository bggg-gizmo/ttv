"""Owner-invoked single-gate validation followed by evidence-only finalization.

No reconstruction, rebuild, model acquisition, commit or publication operation.
The native executable retains its existing memory guard and acceptance checks.
"""
from __future__ import annotations
import argparse
from contextlib import AbstractContextManager
import ctypes
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parents[1]/'src')]
from tools.release_evidence import EXE_SHA, EvidenceError, journals_read_only, read, require, resolve, sha, validate_native, validate_process
from tools.finalize_distribution_review import finalize, json_write, preserve
from ttv.core.execution_journal import ExecutionJournal

MUTEX_NAME=r'Local\BGGG-TTV-9c5aeda-release-validation'
DEADLINE=1500

class ValidationBusy(EvidenceError):pass

class ValidationLease(AbstractContextManager):
    """Windows named mutex; automatically released if the controller exits."""
    def __init__(self,name=MUTEX_NAME):self.name=name;self.handle=None;self.acquired=False
    def __enter__(self):
        if os.name!='nt':raise EvidenceError('The reference validation requires Windows x64')
        self.api=ctypes.WinDLL('kernel32',use_last_error=True)
        self.api.CreateMutexW.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_wchar_p];self.api.CreateMutexW.restype=ctypes.c_void_p
        self.api.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_uint32];self.api.WaitForSingleObject.restype=ctypes.c_uint32
        self.api.ReleaseMutex.argtypes=[ctypes.c_void_p];self.api.ReleaseMutex.restype=ctypes.c_int
        self.api.CloseHandle.argtypes=[ctypes.c_void_p];self.api.CloseHandle.restype=ctypes.c_int
        self.handle=self.api.CreateMutexW(None,False,self.name)
        if not self.handle:raise ctypes.WinError(ctypes.get_last_error())
        status=self.api.WaitForSingleObject(self.handle,0)
        if status not in (0,128):
            self.api.CloseHandle(self.handle);self.handle=None
            raise ValidationBusy('Another release-validation controller holds the validation mutex')
        self.acquired=True;return self
    def __exit__(self,*args):
        if self.handle:
            if self.acquired:self.api.ReleaseMutex(self.handle)
            self.api.CloseHandle(self.handle);self.handle=None

def powershell_query(script):
    env=os.environ.copy()
    env['PSModulePath']=str(Path(env.get('SystemRoot','C:/Windows'))/'System32/WindowsPowerShell/v1.0/Modules')+';'+env.get('PSModulePath','')
    done=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,text=True,env=env,timeout=30)
    require(done.returncode==0,'Unable to establish process state; refusing concurrent validation')
    return json.loads(done.stdout.lstrip('\ufeff').strip() or '[]')

def active_validations(rows,exclude):
    active=[]
    for row in rows:
        if row['ProcessId'] in exclude:continue
        name=row.get('Name','').lower();command=row.get('CommandLine') or ''
        if name=='llama-server.exe' or (name=='bggremlin-ttv.exe' and '--ttv-' in command) or (
            name in ('python.exe','pythonw.exe') and any(n in command for n in
            ('validate_release_thinking.py','validate_native_chat.py','capture-thinking-exit.py','validate-reconstruction.py'))):
            active.append(dict(pid=row['ProcessId'],name=row['Name']))
    return active

def process_rows():
    data=powershell_query("@(Get-CimInstance Win32_Process -Filter \"Name = 'python.exe' OR Name = 'pythonw.exe' OR Name = 'BGGremlin-TTV.exe' OR Name = 'llama-server.exe'\" | Select-Object ProcessId,ParentProcessId,Name,ExecutablePath,CommandLine) | ConvertTo-Json -Compress")
    return data if isinstance(data,list) else [data]

def storage_ready(paths):
    for drive in {Path(p).anchor for p in paths}:
        require(shutil.disk_usage(drive).free>=2*1024**3+16*1024**2,'At least 2 GiB plus small receipt headroom must remain free: '+drive)

def cleanup_owned_backend(record,install):
    """After timeout/interruption, close only surviving children of this QA EXE."""
    if not record or not record.get('child_pid'):return
    prefix=str((install/'app/engines/gguf').resolve()).lower()+'\\'
    for row in process_rows():
        executable=(row.get('ExecutablePath') or '').lower()
        if row.get('ParentProcessId')==record['child_pid'] and row.get('Name','').lower()=='llama-server.exe' and executable.startswith(prefix):
            # No global taskkill: the parent PID and exact isolated backend path
            # must both match the just-completed, genuinely recorded operation.
            subprocess.run(['taskkill.exe','/PID',str(row['ProcessId']),'/T','/F'],capture_output=True,timeout=15,check=True)

def resume_completed_proofs(state,exe):
    """Recover a controller interruption from an already-finished real journal.

    Never starts a process or converts native success into an inferred exit code.
    Original receipts and journals remain untouched.
    """
    for folder in sorted(state.glob('27b-thinking-exit-proof-*')):
        request_path=folder/'request.json';proof_path=folder/'process-execution.json'
        if not request_path.is_file() or proof_path.exists():continue
        request=read(request_path)
        require(request.get('executable_sha256')==EXE_SHA and request.get('timeout_seconds')==DEADLINE,'Interrupted request identity differs')
        native=Path(request.get('native_destination',str(folder)))/'gguf-startup-verification.json'
        rows=journals_read_only(folder/'execution-journal')
        if not rows or not native.is_file():continue
        argv=[str(exe),'--ttv-gguf-startup-check',str(native.parent),'qwen35-27b-uncensored-iq3xxs']
        expected=hashlib.sha256(json.dumps(argv).encode()).hexdigest()
        completed=[r for r in rows if r.get('finished') and type(r.get('exit_code')) is int and r.get('command_sha256')==expected]
        if not completed:continue
        require(len(completed)==1,'Ambiguous interrupted execution; refusing inferred completion')
        retained=folder/'gguf-startup-verification.json'
        if retained.exists():require(sha(retained)==sha(native),'Preserved receipt differs; refusing overwrite')
        else:shutil.copy2(native,retained)
        json_write(proof_path,dict(operation=completed[0],executable_sha256=EXE_SHA,timeout_seconds=DEADLINE,
                                  receipt_sha256=sha(retained),recovered_from_existing_journal=True))

def run(root,owner,stage,preflight_only=False):
    root=Path(root).resolve();owner=Path(owner).resolve();stage=Path(stage).resolve()
    state=root/'.private/release-9c5aeda';install=root.parent/'ttv-distribution-9c5aeda-isolated';exe=install/'app/BGGremlin-TTV.exe'
    with ValidationLease():
        active=active_validations(process_rows(),{os.getpid(),os.getppid()})
        require(not active,'Existing validation/inference is active; no new process started: '+repr(active))
        storage_ready([root,owner,stage])
        require(sha(exe)==EXE_SHA and sha(owner)==EXE_SHA,'Exact verified executable identities are required')
        if not preflight_only:resume_completed_proofs(state,exe)
        existing=resolve(root)
        other=set(existing['selected'])-{'27b-thinking'}
        require(other=={'selector-7b','selector-27b','7b-thinking','7b-no-think','27b-no-think'},'Another gate is missing; this command will not run unrelated checks')
        if preflight_only:
            return dict(ok=True,preflight_only=True,inference_started=False,outstanding='27b-thinking' not in existing['selected'],deadline_seconds=DEADLINE,publication_allowed=False)
        if '27b-thinking' in existing['selected']:
            return finalize(root,owner,stage)
        name='27b-thinking-exit-proof-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
        destination=state/name;destination.mkdir()
        # Native verification watches its receipt drive and executable drive.
        # Put the live receipt on the portable drive so its unchanged guard
        # continuously checks BOTH C: and G:, not C: twice. The small evidence
        # file is copied back after exit; runtimes/models are never copied.
        native_destination=stage.parent/'validation'/name
        native_destination.mkdir(parents=True)
        native_receipt=native_destination/'gguf-startup-verification.json'
        receipt=destination/'gguf-startup-verification.json'
        command=[str(exe),'--ttv-gguf-startup-check',str(native_destination),'qwen35-27b-uncensored-iq3xxs']
        request=dict(gate='27b-thinking',directory=name,executable_sha256=EXE_SHA,timeout_seconds=DEADLINE,
                     native_destination=str(native_destination),
                     purpose='Owner-invoked thinking-only real exit capture; original native memory guard and all criteria unchanged')
        json_write(destination/'request.json',request)
        preserve(state,[state/'thinking-exit-proof-pointer.json'])
        json_write(state/'thinking-exit-proof-pointer.json',request)
        previous={k:os.environ.get(k) for k in ('TTV_DATA_ROOT','TTV_OUTPUT_ROOT','HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE')}
        os.environ.update(TTV_DATA_ROOT=str(native_destination/'profile'),TTV_OUTPUT_ROOT=str(native_destination/'outputs'),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
        journal=ExecutionJournal(destination/'execution-journal');operation=None
        try:
            print('Running only 27B thinking. Native memory guard remains enabled; process deadline is 1500 seconds.',flush=True)
            operation=journal.run('M87','27b-thinking-real-exit-proof',command,cwd=root,timeout=DEADLINE,artifacts=[native_receipt])
        finally:
            try:
                if operation is None:
                    rows=journal.records();operation=rows[-1] if rows else None
                if native_receipt.is_file():shutil.copy2(native_receipt,receipt)
                proof=dict(operation=operation,executable_sha256=EXE_SHA,timeout_seconds=DEADLINE,
                           receipt_sha256=sha(receipt) if receipt.is_file() else None)
                json_write(destination/'process-execution.json',proof)
                cleanup_owned_backend(operation,install)
            finally:
                for k,value in previous.items():
                    if value is None:os.environ.pop(k,None)
                    else:os.environ[k]=value
        require(receipt.is_file(),'Native receipt missing; execution evidence preserved, no finalization performed')
        validate_native('27b-thinking',read(receipt))
        validate_process(proof,sha(receipt),command)
        storage_ready([root,owner,stage])
        result=finalize(root,owner,stage)
        result['standalone_validation_directory']=name
        return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--owner',type=Path,default=Path('G:/TTV/app/BGGremlin-TTV.exe'))
    parser.add_argument('--stage',type=Path,default=Path('G:/TTV/release-candidates/9c5aeda/release-files'))
    parser.add_argument('--preflight-only',action='store_true');args=parser.parse_args()
    try:
        result=run(args.root,args.owner,args.stage,args.preflight_only)
        print(json.dumps({k:v for k,v in result.items() if k not in ('assets','selected_evidence','integrity','generated_document_hashes')},indent=2))
        return 0 if result['ok'] else 2
    except (EvidenceError,OSError,subprocess.SubprocessError) as error:
        print(json.dumps(dict(ok=False,error=str(error),published=False,inference_retried=False)),flush=True);return 2

if __name__=='__main__':raise SystemExit(main())
