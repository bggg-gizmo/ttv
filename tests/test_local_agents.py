from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from ttv.agents.local_agents import AgentLibrary,WorkspaceBroker


class LocalAgentTests(unittest.TestCase):
    def test_operator_instructions_are_applied_and_cloned(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);library=AgentLibrary(root/'state');workspace=root/'work';workspace.mkdir()
            agent=library.save(dict(model='selected',mode='task'))
            library.instruction_paths(agent['id'])['soul.md'].write_text('Use the operator phrase: blue comet',encoding='utf-8')
            clone=library.clone(agent)
            self.assertIn('blue comet',library.instruction_paths(clone['id'])['soul.md'].read_text())
            with patch('ttv.chat.persona_chat.complete',return_value='{"answer":"done"}') as model:
                library.run(clone,'Hello',WorkspaceBroker(workspace),lambda *_:None,lambda:False)
            self.assertIn('blue comet',model.call_args.args[0][0]['content'])
    def test_workspace_grants_traversal_edit_and_revocation(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);workspace=root/'workspace';workspace.mkdir();state=root/'private';state.mkdir()
            broker=WorkspaceBroker(workspace,['read','write'],protected=[state])
            for path in ('../outside.txt','C:\\outside.txt','x:stream'):
                with self.assertRaises(PermissionError):broker.call('write_file',{'path':path,'content':'bad'},mode='task')
            broker.call('write_file',{'path':'index.html','content':'<html>Actual file</html>'},mode='task')
            with self.assertRaises(PermissionError):broker.call('write_file',{'path':'index.html','content':'overwrite'},mode='task')
            with self.assertRaises(PermissionError):broker.call('run_script',{},mode='yolo')
            broker.revoke()
            with self.assertRaises(PermissionError):broker.call('read_file',{'path':'index.html'},mode='yolo')
            self.assertIn('Actual file',(workspace/'index.html').read_text())

    def test_ask_approval_cannot_bypass_grants_and_rechecks_revocation(self):
        with tempfile.TemporaryDirectory() as folder:
            broker=WorkspaceBroker(folder,[])
            with self.assertRaises(PermissionError):broker.call('write_file',{'path':'a','content':'b'},approve=lambda *_:True)
            broker=WorkspaceBroker(folder,['write'])
            def approve(*_):broker.revoke();return True
            with self.assertRaises(PermissionError):broker.call('write_file',{'path':'a','content':'b'},approve=approve)
            self.assertFalse((Path(folder)/'a').exists())

    def test_agent_dispatch_writes_real_file_and_persists_task(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);workspace=root/'workspace';workspace.mkdir()
            library=AgentLibrary(root/'state')
            agent=library.save(dict(name='Coder',model='selected-model',mode='task'))
            answers=['{"tool":"write_file","arguments":{"path":"index.html","content":"<html>Agent output</html>"}}','{"answer":"Saved index.html"}']
            with patch('ttv.chat.persona_chat.complete',side_effect=answers) as model:
                result=library.run(agent,'Make a website',WorkspaceBroker(workspace,['write']),lambda *_:None,lambda:False)
            self.assertEqual(result['status'],'answered')
            self.assertFalse(result['verified'])
            self.assertEqual(model.call_args_list[0].args[1],'selected-model')
            self.assertIn('Agent output',(workspace/'index.html').read_text())
            self.assertTrue((root/'state/tasks'/(result['id']+'.json')).is_file())

    def test_independent_check_rejects_model_completion_claim(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);workspace=root/'workspace';workspace.mkdir()
            library=AgentLibrary(root/'state');agent=library.save(dict(model='selected',mode='task'))
            with patch('ttv.chat.persona_chat.complete',return_value='{"answer":"I created everything successfully"}'):
                result=library.run(agent,'Create a website',WorkspaceBroker(workspace,['read']),lambda *_:None,lambda:False,
                                   expectations=[dict(path='missing.html',contains='<html')])
            self.assertFalse(result['verified']);self.assertEqual(result['status'],'verification_failed')
