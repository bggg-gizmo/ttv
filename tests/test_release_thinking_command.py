"""Standalone-controller tests. All model execution is mocked; no inference."""
from contextlib import ExitStack, nullcontext
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import uuid

from tools import validate_release_thinking as command
from tools.release_evidence import EXE_SHA, EvidenceError, GATES, read, sha
from tests.test_release_evidence import native_fixture
from ttv.core.execution_journal import ExecutionJournal


class ThinkingCommandTests(unittest.TestCase):
    def test_concurrency_filter_blocks_only_relevant_processes(self):
        rows=[dict(ProcessId=1,Name='python.exe',CommandLine='validate_release_thinking.py'),
              dict(ProcessId=2,Name='llama-server.exe',CommandLine=''),
              dict(ProcessId=3,Name='BGGremlin-TTV.exe',CommandLine='--ttv-gguf-startup-check'),
              dict(ProcessId=4,Name='python.exe',CommandLine='capture-thinking-exit.py'),
              dict(ProcessId=5,Name='python.exe',CommandLine='validate-reconstruction.py'),
              dict(ProcessId=6,Name='BGGremlin-TTV.exe',CommandLine='normal desktop'),
              dict(ProcessId=7,Name='python.exe',CommandLine='unrelated.py')]
        self.assertEqual([r['pid'] for r in command.active_validations(rows,{1})],[2,3,4,5])

    def test_named_mutex_excludes_a_second_controller_process(self):
        name='Local\\BGGG-TTV-test-'+uuid.uuid4().hex
        code=('from tools.validate_release_thinking import ValidationLease,ValidationBusy\n'
              'import sys\ntry:\n with ValidationLease(sys.argv[1]): pass\n'
              'except ValidationBusy: sys.exit(23)\n')
        with command.ValidationLease(name):
            result=subprocess.run([sys.executable,'-c',code,name],capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,23,result.stderr)
        with command.ValidationLease(name):
            pass

    def test_storage_reserve_includes_small_receipt_headroom(self):
        with patch.object(command.shutil,'disk_usage') as usage:
            usage.return_value.free=2*1024**3
            with self.assertRaises(EvidenceError):command.storage_ready([Path.cwd()])
            usage.return_value.free=2*1024**3+16*1024**2
            command.storage_ready([Path.cwd()])

    def test_recovery_uses_recorded_exit_and_preserves_journal_without_reexecution(self):
        with tempfile.TemporaryDirectory() as folder:
            state=Path(folder);attempt=state/'27b-thinking-exit-proof-fixture';attempt.mkdir()
            native=state/'portable-validation';native.mkdir();receipt=native/'gguf-startup-verification.json'
            receipt.write_text(json.dumps(native_fixture()))
            exe=state/'not-an-executable'
            (attempt/'request.json').write_text(json.dumps(dict(executable_sha256=EXE_SHA,timeout_seconds=1500,native_destination=str(native))))
            argv=[str(exe),'--ttv-gguf-startup-check',str(native),'qwen35-27b-uncensored-iq3xxs']
            journal=ExecutionJournal(attempt/'execution-journal')
            record=journal.start('fixture','non-executing test fixture',argv)
            record.update(state='FAILED',finished='fixture',exit_code=1,failure=None)
            journal.save(record)
            original=(attempt/'execution-journal/journal.sqlite3').read_bytes()
            with patch.object(command.subprocess,'Popen') as popen:
                command.resume_completed_proofs(state,exe)
                command.resume_completed_proofs(state,exe)
                popen.assert_not_called()
            proof=read(attempt/'process-execution.json')
            self.assertEqual(proof['operation'],record)
            self.assertEqual(proof['operation']['exit_code'],1)
            self.assertTrue(proof['recovered_from_existing_journal'])
            self.assertEqual(original,(attempt/'execution-journal/journal.sqlite3').read_bytes())
            self.assertEqual(sha(receipt),sha(attempt/'gguf-startup-verification.json'))

    def test_recovery_never_invents_exit_for_empty_journal(self):
        with tempfile.TemporaryDirectory() as folder:
            state=Path(folder);attempt=state/'27b-thinking-exit-proof-fixture';attempt.mkdir()
            (attempt/'request.json').write_text(json.dumps(dict(executable_sha256=EXE_SHA,timeout_seconds=1500)))
            (attempt/'gguf-startup-verification.json').write_text(json.dumps(native_fixture()))
            journal=attempt/'execution-journal';journal.mkdir();db=journal/'journal.sqlite3';db.write_bytes(b'')
            command.resume_completed_proofs(state,state/'not-an-executable')
            self.assertFalse((attempt/'process-execution.json').exists())
            self.assertEqual(db.read_bytes(),b'')

    def fixture(self,home,*,native_ok=True,exit_code=0,already_passed=False,cleanup_error=False):
        root=home/'repo';state=root/'.private/release-9c5aeda';state.mkdir(parents=True)
        owner=home/'owner/BGGremlin-TTV.exe';owner.parent.mkdir();owner.write_bytes(b'not executable')
        exe=home/'ttv-distribution-9c5aeda-isolated/app/BGGremlin-TTV.exe'
        exe.parent.mkdir(parents=True);exe.write_bytes(b'not executable')
        stage=home/'portable/release-files';stage.mkdir(parents=True)
        (state/'thinking-exit-proof-pointer.json').write_text('{"preserved":"earlier attempt"}')
        selected={tag:{} for tag in GATES if already_passed or tag!='27b-thinking'}
        evidence=dict(selected=selected,ok=already_passed)
        native=native_fixture()
        if not native_ok:
            native.update(ok=False,state='failed',cancel_reason='sustained low available physical memory')

        class FixtureJournal:
            """Only writes small test JSON. Never executes its argv."""
            def __init__(self,path):self.path=path
            def run(self,*args,**kwargs):
                receipt=kwargs['artifacts'][0]
                receipt.write_text(json.dumps(native))
                return dict(id='mock-only',state='SUCCEEDED' if exit_code==0 else 'FAILED',
                            exit_code=exit_code,finished='fixture',failure=None,child_pid=123,
                            command_sha256=hashlib.sha256(json.dumps(args[2]).encode()).hexdigest(),
                            artifacts=[dict(sha256=sha(receipt))])

        stack=ExitStack()
        stack.enter_context(patch.object(command,'ValidationLease',return_value=nullcontext()))
        rows=stack.enter_context(patch.object(command,'process_rows',return_value=[]))
        stack.enter_context(patch.object(command,'storage_ready'))
        stack.enter_context(patch.object(command,'resolve',return_value=evidence))
        real_sha=sha
        stack.enter_context(patch.object(command,'sha',side_effect=lambda p: EXE_SHA if Path(p) in (owner,exe) else real_sha(p)))
        runner=stack.enter_context(patch.object(command,'ExecutionJournal',side_effect=FixtureJournal))
        finalize=stack.enter_context(patch.object(command,'finalize',return_value=dict(ok=True,published=False)))
        cleanup=stack.enter_context(patch.object(command,'cleanup_owned_backend',side_effect=OSError('fixture cleanup error') if cleanup_error else None))
        return stack,root,owner,stage,runner,finalize,rows,cleanup

    def test_preflight_never_creates_a_journal_or_executes(self):
        with tempfile.TemporaryDirectory() as folder:
            stack,root,owner,stage,runner,finalize,*_=self.fixture(Path(folder))
            with stack:
                result=command.run(root,owner,stage,preflight_only=True)
                self.assertTrue(result['ok']);self.assertFalse(result['inference_started'])
                self.assertEqual(result['deadline_seconds'],1500)
                runner.assert_not_called();finalize.assert_not_called()

    def test_complete_gate_is_not_repeated(self):
        with tempfile.TemporaryDirectory() as folder:
            stack,root,owner,stage,runner,finalize,*_=self.fixture(Path(folder),already_passed=True)
            with stack:
                self.assertTrue(command.run(root,owner,stage)['ok'])
                runner.assert_not_called();finalize.assert_called_once_with(root,owner,stage)

    def test_active_inference_prevents_a_new_journal(self):
        with tempfile.TemporaryDirectory() as folder:
            stack,root,owner,stage,runner,finalize,rows,_=self.fixture(Path(folder))
            with stack:
                rows.return_value=[dict(ProcessId=-10,Name='llama-server.exe')]
                with self.assertRaises(EvidenceError):command.run(root,owner,stage)
                runner.assert_not_called();finalize.assert_not_called()

    def test_success_alone_triggers_finalization_and_preserves_actual_command(self):
        with tempfile.TemporaryDirectory() as folder:
            stack,root,owner,stage,runner,finalize,*_=self.fixture(Path(folder))
            with stack:
                result=command.run(root,owner,stage)
                self.assertTrue(result['ok']);finalize.assert_called_once_with(root,owner,stage)
                path=root/'.private/release-9c5aeda'/result['standalone_validation_directory']
                proof=read(path/'process-execution.json');request=read(path/'request.json')
                self.assertEqual(proof['operation']['exit_code'],0)
                self.assertEqual(proof['timeout_seconds'],1500)
                self.assertEqual(proof['receipt_sha256'],sha(path/'gguf-startup-verification.json'))
                self.assertTrue(Path(request['native_destination']).is_relative_to(stage.parent/'validation'))
                self.assertEqual(sha(Path(request['native_destination'])/'gguf-startup-verification.json'),proof['receipt_sha256'])
                history=list((root/'.private/release-9c5aeda/history').glob('*--thinking-exit-proof-pointer.json'))
                self.assertEqual(len(history),1)
                self.assertEqual(read(history[0]),dict(preserved='earlier attempt'))

    def test_exit_one_never_finalizes_even_with_passing_native_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            stack,root,owner,stage,runner,finalize,*_=self.fixture(Path(folder),exit_code=1)
            with stack:
                with self.assertRaises(EvidenceError):command.run(root,owner,stage)
                finalize.assert_not_called()
                path=next((root/'.private/release-9c5aeda').glob('27b-thinking-exit-proof-*'))
                self.assertEqual(read(path/'process-execution.json')['operation']['exit_code'],1)
                self.assertTrue(read(path/'gguf-startup-verification.json')['ok'])

    def test_native_memory_cancellation_never_finalizes_even_with_exit_zero(self):
        with tempfile.TemporaryDirectory() as folder:
            stack,root,owner,stage,runner,finalize,*_=self.fixture(Path(folder),native_ok=False)
            with stack:
                with self.assertRaises(EvidenceError):command.run(root,owner,stage)
                finalize.assert_not_called()

    def test_environment_restored_even_if_owned_process_cleanup_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            stack,root,owner,stage,runner,finalize,*_=self.fixture(Path(folder),cleanup_error=True)
            with stack,patch.dict(os.environ,{'TTV_DATA_ROOT':'preserved-original'}):
                with self.assertRaises(OSError):command.run(root,owner,stage)
                self.assertEqual(os.environ['TTV_DATA_ROOT'],'preserved-original')
                finalize.assert_not_called()
