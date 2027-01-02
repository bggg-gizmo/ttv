from contextlib import nullcontext
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from tools import validate_native_chat as controller
from tools.release_evidence import EvidenceError,sha


class NativeControllerTests(unittest.TestCase):
    def test_default_preflight_starts_no_journal_and_blocks_existing_owner_worker(self):
        with tempfile.TemporaryDirectory() as folder:
            home=Path(folder);candidate=home/'candidate.exe';candidate.write_bytes(b'not executable')
            engine=home/'engines';(engine/'gguf/runtime').mkdir(parents=True);(engine/'gguf/runtime/llama-server.exe').write_bytes(b'not executable')
            relative='tools/validate_native_chat.py';root=Path(controller.__file__).resolve().parents[1]
            (home/'p0-build-inputs.json').write_text(json.dumps(dict(executable_sha256=sha(candidate),source_sha256={relative:sha(root/relative)})))
            args=SimpleNamespace(candidate=candidate,engines=engine,case_root=home/'not-created',run=False,model='7b',history='long',thinking='off',cancel_phase=None)
            with patch.object(controller,'ValidationLease',return_value=nullcontext()),patch.object(controller,'storage_ready',return_value={home.anchor:100*1024**2}),patch.object(controller,'process_rows',return_value=[]) as processes,patch.object(controller,'ExecutionJournal') as journal:
                result=controller.run(args);self.assertTrue(result['preflight_only']);self.assertFalse(result['inference_started']);self.assertEqual(result['starting_disk_free_bytes'],{home.anchor:100*1024**2})
                journal.assert_not_called();self.assertFalse(args.case_root.exists())
                processes.return_value=[dict(ProcessId=-333,Name='llama-server.exe')]
                with self.assertRaises(EvidenceError):controller.run(args)
                journal.assert_not_called()

    def test_success_flag_alone_cannot_satisfy_live_acceptance(self):
        args=SimpleNamespace(model='7b',history='long',thinking='off',cancel_phase='memory')
        with self.assertRaises(EvidenceError):controller.validate_receipt(dict(ok=True,frozen=True),args)

    def test_complete_contract_rejects_missing_worker_exit_or_pending_turn(self):
        args=SimpleNamespace(model='7b',history='long',thinking='off',cancel_phase='memory')
        receipt=dict(ok=True,frozen=True,model='coder-7b-unrestricted',history_kind='long',thinking=False,phone_disabled=True,
            idle_no_worker_or_listener=True,visible_final_answer=True,final_answer_chars=20,pending_turns=0,lock_released=True,
            context=2048,reply_tokens=512,auto_memory=True,handoffs=True,max_gui_tick_gap_seconds=.1,final_reasoning_chars=0,
            worker_exit_codes=[1,1],host_artifact_sha256='a'*64,memory_fragments=2,cancel_verified=True,cancel_elapsed_seconds=.3)
        controller.validate_receipt(receipt,args)
        for key,value in [('pending_turns',1),('worker_exit_codes',[1,None]),('thinking',True),('context',8192),('cancel_verified',False),('max_gui_tick_gap_seconds',3)]:
            with self.subTest(key=key),self.assertRaises(EvidenceError):controller.validate_receipt(dict(receipt,**{key:value}),args)
