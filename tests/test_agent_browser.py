import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from local_agents import WorkspaceBroker
from harness_browser_registry import BrowserToolRegistry,BROWSER_TOOLS

class AgentBrowserTests(unittest.TestCase):
    def test_grants_and_revoke_are_independent_of_model_prose(self):
        with tempfile.TemporaryDirectory() as directory:
            broker=WorkspaceBroker(directory)
            with self.assertRaises(PermissionError):broker.call('mcp__harnessman_browser__read',{},mode='yolo')
            with patch('browser_backend.ManagedBrowser') as factory:
                broker=WorkspaceBroker(directory,['browser']);factory.return_value.call.return_value='Actual adapter response fixture'
                self.assertIn('response fixture',broker.call('mcp__harnessman_browser__read',{},mode='task'))
                broker.revoke();factory.return_value.close.assert_called_once()
                with self.assertRaises(PermissionError):broker.call('mcp__harnessman_browser__read',{},mode='yolo')
    def test_upstream_registry_validates_and_dispatches_real_tool_arguments(self):
        class Hands:
            def __init__(self):self.calls=[]
            def execute(self,action,detail):self.calls.append((action,detail));return 'fixture response'
        hands=Hands();registry=BrowserToolRegistry(hands)
        self.assertEqual(set(registry.tool_names()),set(BROWSER_TOOLS))
        self.assertFalse(registry.call('mcp__harnessman_browser__click',{'selector':''}).ok)
        self.assertTrue(registry.call('mcp__harnessman_browser__fill',{'selector':'#query','text':'hello'}).ok)
        self.assertEqual(hands.calls,[('fill','#query\nhello')])
    def test_agent_receives_browser_schema_only_under_browser_grant(self):
        from local_agents import AgentLibrary
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);library=AgentLibrary(root/'agents');agent=library.save(dict(model='selected',mode='task'))
            with patch('persona_chat.complete',return_value='{"answer":"done"}') as complete:
                library.run(agent,'Task',WorkspaceBroker(root,['browser']),lambda *_:None,lambda:False)
            self.assertIn('mcp__harnessman_browser__navigate',complete.call_args.args[0][0]['content'])
