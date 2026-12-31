import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from ttv.agents.local_agents import AgentLibrary,WorkspaceBroker

class AgentTaskBudgetTests(unittest.TestCase):
    def test_owner_round_limit_can_exceed_old_hidden_twelve_round_cap(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);library=AgentLibrary(root/'agents');agent=library.save(dict(model='selected',mode='task',context_tokens=4096,max_tokens=512,task_minutes=2))
            with patch('ttv.chat.persona_chat.complete',return_value={'text':'{"tool":"list_files","arguments":{"path":"."}}','performance':{'total_seconds':1}}) as model:
                result=library.run(agent,'List the workspace',WorkspaceBroker(root,['read']),lambda *_:None,lambda:False,rounds=13)
            self.assertEqual(model.call_count,13);self.assertEqual(result['status'],'bounded');self.assertEqual(result['round_limit'],13)
            self.assertIn('Active operator task',model.call_args.args[0][0]['content']);self.assertEqual(model.call_args.kwargs['context_tokens'],4096)
            self.assertEqual(result['last_performance']['total_seconds'],1)
