"""Lightweight live-gate contract and continuous guard fixtures; no models."""
import os
import json
from pathlib import Path
import tempfile
import socket
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from ttv.core.verification.native_chat_live import listeners,synthetic_history,verify_chat_export
from ttv.models.gguf_session import ResourceGuard,check_inference_storage,INFERENCE_DISK_FLOOR_BYTES


class LiveContractTests(unittest.TestCase):
    def test_native_chat_export_uses_eight_character_id_and_txt(self):
        card_id='bd778ad1d1664b798b83ff4bbb8d225d'
        answer='OK, synthetic reply.'
        with tempfile.TemporaryDirectory() as folder:
            artifact=Path(folder)/'TTV-chat-bd778ad1.json'
            artifact.write_text(json.dumps({'messages':[{'content':answer}]}),encoding='utf-8')
            companion=artifact.with_suffix('.txt');companion.write_text(answer,encoding='utf-8')
            self.assertEqual(verify_chat_export(folder,card_id,answer),(artifact,companion))
            with self.assertRaises(AssertionError):
                verify_chat_export(folder,card_id,'incorrect answer')

    def test_synthetic_history_matches_noncontent_case_metadata(self):
        history=synthetic_history()
        self.assertEqual(len(history),82)
        self.assertEqual(sum(len(m['content'].encode()) for m in history[64:]),63505)
        self.assertEqual(sum(m.get('status')=='pending' for m in history),6)
        self.assertTrue(all('Synthetic' in m['content'] for m in history))

    def test_listener_observation_identifies_only_selected_process(self):
        with socket.socket() as server:
            server.bind(('127.0.0.1',0));server.listen(1);port=server.getsockname()[1]
            rows=listeners({os.getpid()})
            self.assertTrue(any(r['address']=='127.0.0.1' and r['port']==port for r in rows))
            self.assertEqual(listeners({-999}),[])

    def test_low_memory_guard_survives_multiple_phases_and_is_not_transient_minimum(self):
        clock=[0.];worker=SimpleNamespace(pid=123,args=['C:/fixture.exe'])
        guard=ResourceGuard(worker,lambda:clock[0])
        with patch('ttv.models.gguf_resources.memory_status',return_value={'available_bytes':700*1024**2}),patch('shutil.disk_usage',return_value=SimpleNamespace(free=4*1024**3)):
            guard.check();clock[0]=9.;guard.check();clock[0]=11.
            with self.assertRaises(MemoryError):guard.check()
        guard=ResourceGuard(worker,lambda:clock[0]);clock[0]=0.
        with patch('shutil.disk_usage',return_value=SimpleNamespace(free=4*1024**3)),patch('ttv.models.gguf_resources.memory_status',side_effect=[{'available_bytes':700*1024**2},{'available_bytes':2*1024**3},{'available_bytes':700*1024**2}]):
            guard.check();clock[0]=8.;guard.check();clock[0]=20.;guard.check()
            self.assertIsNone(guard.reason)

    def test_inference_guard_stops_only_below_owner_floor(self):
        for free in (2*1024**3-1,512*1024**2,INFERENCE_DISK_FLOOR_BYTES):
            with self.subTest(free=free),patch('ttv.models.gguf_resources.memory_status',return_value={'available_bytes':2*1024**3}),patch('shutil.disk_usage',return_value=SimpleNamespace(free=free)):
                guard=ResourceGuard(SimpleNamespace(pid=123,args=['C:/fixture.exe']))
                guard.check();self.assertIsNone(guard.reason)
                self.assertTrue(guard.disk_free_bytes)
                self.assertTrue(all(v==free for v in guard.disk_free_bytes.values()))
        free=INFERENCE_DISK_FLOOR_BYTES-1
        guard=ResourceGuard(SimpleNamespace(pid=123,args=['C:/fixture.exe']))
        with patch('ttv.models.gguf_resources.memory_status',return_value={'available_bytes':2*1024**3}),patch('shutil.disk_usage',return_value=SimpleNamespace(free=free)):
            with self.assertRaisesRegex(OSError,str(free)+' free bytes'):guard.check()
            self.assertIn('100 MiB',guard.reason)

    def test_inference_preflight_uses_same_floor(self):
        from pathlib import Path
        drive=Path.home().anchor
        with patch('shutil.disk_usage',return_value=SimpleNamespace(free=INFERENCE_DISK_FLOOR_BYTES)):
            self.assertEqual(check_inference_storage([drive]),{drive:INFERENCE_DISK_FLOOR_BYTES})
        with patch('shutil.disk_usage',return_value=SimpleNamespace(free=INFERENCE_DISK_FLOOR_BYTES-1)):
            with self.assertRaises(OSError):check_inference_storage([drive])
