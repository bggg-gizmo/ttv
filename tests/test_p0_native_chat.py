"""Ordinary native Send/queue/Cancel with a harmless process, not model acceptance."""
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from ttv.models.gguf_session import current,wait_for_ready


class P0NativeChatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def window(self,folder):
        from ttv.ui.desktop import Studio
        self.env=patch.dict('os.environ',dict(APPDATA=str(folder/'settings'),LOCALAPPDATA=str(folder/'local'),
            TTV_OUTPUT_ROOT=str(folder/'outputs'),TTV_ENGINE_ROOT=str(folder/'engines')))
        self.env.start();self.addCleanup(self.env.stop)
        with patch('socket.socket.bind',side_effect=AssertionError('Idle native launch bound a listener')):
            owner=Studio(playback_device=False)
        self.addCleanup(owner.close)
        return owner

    def pump(self,predicate,timeout=5):
        end=time.monotonic()+timeout
        while not predicate() and time.monotonic()<end:
            self.app.processEvents();time.sleep(.01)
        self.assertTrue(predicate(),'Timed out waiting for native workflow')

    def test_global_display_sync_and_saved_per_model_controls_without_polling_reads(self):
        with tempfile.TemporaryDirectory() as folder:
            owner=self.window(Path(folder));chat=owner.chat_studio;persona=owner.persona_studio
            owner.agent_studio.reasoning_view.setPlainText('Synthetic model reasoning')
            chat.show_model_reasoning('Synthetic model reasoning');persona.show_model_reasoning('Synthetic model reasoning')
            chat.reasoning_toggle.setChecked(False)
            self.assertFalse(persona.reasoning_toggle.isChecked());self.assertFalse(owner.outputs_studio.reasoning_toggle.isChecked())
            self.assertTrue(owner.agent_studio.reasoning_panel.isHidden())
            owner.outputs_studio.reasoning_toggle.setChecked(True)
            self.assertTrue(chat.reasoning_toggle.isChecked());self.assertTrue(persona.reasoning_toggle.isChecked())
            self.assertFalse(owner.agent_studio.reasoning_panel.isHidden())
            with patch('ttv.voice.ttv_core.read_settings',side_effect=AssertionError('GUI polling accessed disk')):
                for i in range(100):
                    chat.show_model_reasoning('' if i%2 else 'synthetic reasoning')
                    owner.agent_studio.refresh_reasoning_visibility()
            chat.models.clear();chat.models.addItem('Synthetic 7B selection','coder-7b-unrestricted');chat.models.addItem('Synthetic 27B selection','qwen35-27b-uncensored-iq3xxs')
            for model,context,reply,thinking in [('coder-7b-unrestricted',2048,512,False),('qwen35-27b-uncensored-iq3xxs',3072,768,True)]:
                chat.models.setCurrentIndex(chat.models.findData(model));chat.context.setValue(context);chat.reply.setValue(reply)
                chat.thinking_toggle.setChecked(thinking);saved=chat.save();chat.card=chat.service.library.get(saved['id']);chat.show_card()
                self.assertEqual((chat.models.currentData(),chat.context.value(),chat.reply.value(),chat.thinking_toggle.isChecked()),(model,context,reply,thinking))
            self.assertFalse(owner.phone.is_on)
            latest=chat.service.library.save(dict(chat.card,summary='durable checkpoint',memory_checkpoint={'cursor':1,'offset':3},
                messages=[dict(role='user',content='synthetic active request',status='pending',turn_id='active-fixture')]))
            chat.summary.setPlainText('stale editor text');chat.job_id='synthetic-active-fixture'
            try:chat.save()
            finally:chat.job_id=None
            stored=chat.service.library.get(latest['id'])
            self.assertEqual(stored['summary'],'durable checkpoint')
            self.assertEqual(stored['memory_checkpoint'],{'cursor':1,'offset':3})
            self.assertEqual(stored['messages'][-1]['turn_id'],'active-fixture')

    def test_cancel_native_send_releases_owned_process_lock_and_recovers_request(self):
        with tempfile.TemporaryDirectory() as folder:
            owner=self.window(Path(folder));pane=owner.chat_studio
            pane.models.addItem('Synthetic installed choice','coder-7b-unrestricted');pane.models.setCurrentIndex(pane.models.count()-1)
            pane.context.setValue(2048);pane.reply.setValue(512);pane.auto_memory.setChecked(False)
            pane.message.setPlainText('Synthetic request must survive cancellation')
            children=[];started=threading.Event();calls=[]
            def complete(messages,model,progress,cancelled,**kwargs):
                calls.append(model)
                if len(calls)>1:return {'text':'Synthetic next-task result'}
                child=subprocess.Popen([sys.executable,'-c','import time; time.sleep(30)'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                children.append(child);session=current()
                session.acquire(('synthetic',2048),lambda:dict(process=child,port=0,token='fixture'))
                started.set()
                class Response:
                    status=503
                    def __enter__(self):return self
                    def __exit__(self,*_):pass
                wait_for_ready(child,0,'fixture',60,progress,cancelled,opener=lambda *a,**k:Response())
            beats=[];timer=QTimer();timer.timeout.connect(lambda:beats.append(time.monotonic()));timer.start(20)
            try:
                with patch('ttv.chat.persona_chat.complete',side_effect=complete):
                    pane.send();self.pump(started.is_set)
                    self.assertFalse(pane.models.isEnabled());self.assertFalse(pane.thinking_toggle.isEnabled())
                    self.pump(lambda:len(beats)>=4)
                    cancelled_at=time.monotonic();pane.cancel_button.click()
                    self.assertIn('Cancellation requested',pane.status.text())
                    self.pump(lambda:not pane.active)
                    self.assertLess(time.monotonic()-cancelled_at,3)
                    self.assertIsNotNone(children[0].poll())
                    card=pane.service.library.get(pane.card['id'])
                    self.assertEqual(card['messages'][-1]['status'],'interrupted')
                    self.assertEqual(pane.message.toPlainText(),'Synthetic request must survive cancellation')
                    self.assertFalse(owner.phone.is_on)
                    self.assertTrue(pane.models.isEnabled());self.assertTrue(pane.thinking_toggle.isEnabled())
                    pane.message.setPlainText('Synthetic next authorized task');pane.send();self.pump(lambda:not pane.active)
                    self.assertEqual(pane.service.library.get(pane.card['id'])['messages'][-1]['content'],'Synthetic next-task result')
                    self.assertEqual(calls,['coder-7b-unrestricted']*2)
            finally:
                timer.stop()
                for child in children:
                    if child.poll() is None:child.terminate();child.wait(5)
