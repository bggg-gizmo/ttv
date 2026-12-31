import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from ttv.agents.local_agents import AgentControl,AgentLibrary,WorkspaceBroker


class AgentControlTests(unittest.TestCase):
    def test_command_grant_executes_real_program_and_reports_nonzero_exit(self):
        with tempfile.TemporaryDirectory() as folder:
            args=dict(argv=[sys.executable,'-c','from pathlib import Path; Path("actual.txt").write_text("created"); print("real stdout")'])
            broker=WorkspaceBroker(folder,['read'])
            with self.assertRaises(PermissionError):broker.call('run_command',args,mode='yolo')
            broker=WorkspaceBroker(folder,['execute','read'])
            output=json.loads(broker.call('run_command',args,mode='task'))
            self.assertEqual(output['exit_code'],0);self.assertIn('real stdout',output['output'])
            self.assertEqual((Path(folder)/'actual.txt').read_text(),'created')
            output=json.loads(broker.call('run_command',dict(argv=[sys.executable,'-c','raise SystemExit(7)']),mode='task'))
            self.assertEqual(output['exit_code'],7)
            broker.revoke()
            with self.assertRaises(PermissionError):broker.call('run_command',args,mode='yolo')

    def test_command_approval_cannot_bypass_revocation_or_bad_working_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            broker=WorkspaceBroker(folder,['execute'])
            args=dict(argv=[sys.executable,'-c','print(1)'],path='../outside')
            with self.assertRaises(PermissionError):broker.call('run_command',args,mode='task')
            def approve(*_):broker.revoke();return True
            with self.assertRaises(PermissionError):broker.call('run_command',dict(argv=[sys.executable,'-c','print(1)']),approve=approve)

    def test_pause_steering_and_stop_are_durable_and_wake_waiter(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'control.json';control=AgentControl(path);control.pause();control.steer('Keep the existing files')
            self.assertEqual(json.loads(path.read_text())['pending_notes'],['Keep the existing files'])
            self.assertEqual(AgentControl(path,restore=True).checkpoint(lambda:False),['Keep the existing files'])
            finished=threading.Event();result=[]
            def wait():
                try:control.checkpoint(lambda:False)
                except InterruptedError:result.append('stopped')
                finally:finished.set()
            worker=threading.Thread(target=wait);worker.start()
            self.assertFalse(finished.wait(.05));control.stop();self.assertTrue(finished.wait(2));worker.join()
            self.assertEqual(result,['stopped'])

    def test_new_instruction_defers_stale_tool_proposal(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);work=root/'work';work.mkdir();library=AgentLibrary(root/'state')
            agent=library.save(dict(model='chosen',mode='task'));control=AgentControl()
            replies=iter([{'tool':'write_file','arguments':{'path':'wrong.txt','content':'old'}},
                          {'tool':'write_file','arguments':{'path':'updated.txt','content':'new'}},{'answer':'Done'}])
            def model(*args,**kwargs):
                reply=next(replies)
                if reply.get('arguments',{}).get('path')=='wrong.txt':control.steer('Write updated.txt instead')
                return json.dumps(reply)
            with patch('ttv.chat.persona_chat.complete',side_effect=model):
                result=library.run(agent,'Create a file',WorkspaceBroker(work,['write']),lambda *_:None,lambda:False,control=control)
            self.assertFalse((work/'wrong.txt').exists());self.assertEqual((work/'updated.txt').read_text(),'new')
            self.assertTrue(any(e['kind']=='operator' for e in result['events']))

    def test_resume_uses_prior_actual_results_and_fresh_permissions(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);work=root/'work';work.mkdir();library=AgentLibrary(root/'state')
            agent=library.save(dict(model='chosen',mode='task'));broker=WorkspaceBroker(work,['write'])
            with patch('ttv.chat.persona_chat.complete',return_value='{"tool":"write_file","arguments":{"path":"kept.txt","content":"completed work"}}'):
                first=library.run(agent,'Create file',broker,lambda *_:None,lambda:False,rounds=1)
            self.assertTrue(broker.revoked);before=(work/'kept.txt').stat().st_mtime_ns
            with patch('ttv.chat.persona_chat.complete',return_value='{"answer":"Already created"}') as model:
                final=library.run(agent,'Resume',WorkspaceBroker(work,['read']),lambda *_:None,lambda:False,resume_id=first['id'],expectations=[dict(path='kept.txt',contains='completed')])
            self.assertEqual(final['id'],first['id']);self.assertTrue(final['verified'])
            self.assertIn('Actual tool result: Saved kept.txt',str(model.call_args.args[0]))
            self.assertEqual(before,(work/'kept.txt').stat().st_mtime_ns)

    def test_revocation_interrupts_running_command(self):
        with tempfile.TemporaryDirectory() as folder:
            broker=WorkspaceBroker(folder,['execute']);started=threading.Event();finished=threading.Event();errors=[]
            def run():
                try:
                    started.set();broker.call('run_command',dict(argv=[sys.executable,'-c','import time; time.sleep(20)']),mode='task')
                except (InterruptedError,PermissionError) as error:errors.append(type(error).__name__)
                finally:finished.set()
            worker=threading.Thread(target=run);worker.start();self.assertTrue(started.wait(1))
            # The new launch guard also covers revocation between validation and Popen.
            import time
            time.sleep(.15);broker.revoke();self.assertTrue(finished.wait(5));worker.join()
            self.assertTrue(errors)

    def test_native_agent_controls_start_without_grants_and_task_grants_clear(self):
        from PySide6.QtWidgets import QApplication,QWidget
        from types import SimpleNamespace
        from ttv.agents.agent_panel import AgentPane
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            owner=QWidget();owner.local_studio=SimpleNamespace(root=Path(folder),catalogue=lambda:{'models':[]})
            pane=AgentPane(owner)
            self.assertFalse(pane.execute.isChecked());self.assertFalse(pane.read.isChecked())
            pane.active_mode='task'
            for field in (pane.read,pane.write,pane.edit,pane.execute):field.setChecked(True)
            pane.release_task()
            self.assertTrue(all(not field.isChecked() for field in (pane.read,pane.write,pane.edit,pane.execute)))
            pane.timer.stop();pane.close();owner.close()

    def test_command_descendants_stop_with_the_owned_job(self):
        with tempfile.TemporaryDirectory() as folder:
            child='from pathlib import Path; import time; Path("child-ready").write_text("ready"); time.sleep(20)'
            parent='import subprocess,sys,time; subprocess.Popen([sys.executable,"-c",'+repr(child)+']); time.sleep(20)'
            broker=WorkspaceBroker(folder,['execute']);marker=Path(folder)/'child-ready'
            with self.assertRaises(InterruptedError):
                broker.call('run_command',dict(argv=[sys.executable,'-c',parent]),mode='task',cancelled=marker.exists)
            self.assertTrue(marker.exists())
            # Windows refuses TemporaryDirectory cleanup if a descendant still owns cwd.
