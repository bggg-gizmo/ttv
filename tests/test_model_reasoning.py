import tempfile
import unittest
from unittest.mock import patch
from ttv.chat.persona_chat import PersonaLibrary
from ttv.chat.model_stream import fields


class ModelReasoningTests(unittest.TestCase):
    def test_agent_provider_reasoning_is_separate_and_survives_interruption(self):
        from pathlib import Path
        from ttv.agents.local_agents import AgentLibrary,WorkspaceBroker
        import json
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);workspace=root/'work';workspace.mkdir();library=AgentLibrary(root/'agents')
            agent=library.save(dict(model='selected',mode='task'));received=[]
            def interrupted(*args,**kwargs):
                kwargs['on_reasoning']('PROVIDER_FIELD_FIXTURE');raise InterruptedError('cancel')
            with patch('ttv.chat.persona_chat.complete',side_effect=interrupted):
                with self.assertRaises(InterruptedError):library.run(agent,'Task',WorkspaceBroker(workspace),lambda *_:None,lambda:False,on_reasoning=received.append)
            record=json.loads(next((root/'agents/tasks').glob('*.json')).read_text())
            self.assertEqual(record['status'],'interrupted');self.assertEqual(received,['PROVIDER_FIELD_FIXTURE'])
            self.assertEqual(record['events'][0]['kind'],'model_reasoning');self.assertNotIn('answer',record)
    def test_native_display_toggle_does_not_change_answer(self):
        from pathlib import Path
        from types import SimpleNamespace
        from PySide6.QtWidgets import QApplication,QWidget
        from ttv.ui.native_studios import ChatPane
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            owner=QWidget();owner.local_studio=SimpleNamespace(root=Path(folder),library=PersonaLibrary(Path(folder)/'personas'),catalogue=lambda:{'models':[]})
            with patch('ttv.voice.ttv_core.read_settings',return_value={'show_model_reasoning':True}),patch('ttv.voice.ttv_core.save_settings'):
                pane=ChatPane(owner)
                pane.show_model_reasoning('PROVIDER_FIELD_FIXTURE');self.assertFalse(pane.reasoning_panel.isHidden())
                with patch('ttv.voice.ttv_core.read_settings',side_effect=AssertionError('Polling read settings')):
                    pane.reasoning_toggle.setChecked(False)
                    pane.show_model_reasoning('PROVIDER_FIELD_FIXTURE');self.assertTrue(pane.reasoning_panel.isHidden())
            self.assertEqual(pane.stream_reply.toPlainText(),'')
            pane.timer.stop();pane.draft_timer.stop();pane.close();owner.close()
    def test_only_explicit_provider_fields_are_separated(self):
        self.assertEqual(fields({'content':'Answer'}),('Answer',''))
        self.assertEqual(fields({'reasoning_content':'PROVIDER_FIELD_FIXTURE'}),('','PROVIDER_FIELD_FIXTURE'))
        with self.assertRaises(ValueError):fields({'reasoning':{'unknown':'structure'}})
    def test_supplied_reasoning_persists_separately_from_answer(self):
        with tempfile.TemporaryDirectory() as folder:
            library=PersonaLibrary(folder);card=library.save({'name':'Test','mode':'chat','messages':[]});received=[]
            def model(*args,**kwargs):
                kwargs['on_reasoning']('PROVIDER_FIELD_FIXTURE')
                return {'text':'Final answer','reasoning':'PROVIDER_FIELD_FIXTURE'}
            with patch('ttv.chat.persona_chat.complete',side_effect=model),patch('ttv.models.studio_models.catalogue',return_value=[]):
                result=library.chat(card['id'],'Request','chosen',lambda *_:None,lambda:False,on_reasoning=received.append)
            message=result['messages'][-1];self.assertEqual(message['content'],'Final answer')
            self.assertEqual(message['model_reasoning'],'PROVIDER_FIELD_FIXTURE');self.assertEqual(received,['PROVIDER_FIELD_FIXTURE'])
            self.assertEqual(library.get(card['id'])['messages'][-1],message)
    def test_interrupted_reasoning_only_response_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            library=PersonaLibrary(folder);card=library.save({'name':'Test','mode':'chat','messages':[]})
            def interrupted(*args,**kwargs):
                kwargs['on_reasoning']('PROVIDER_PARTIAL_FIXTURE');raise InterruptedError('stop')
            with patch('ttv.chat.persona_chat.complete',side_effect=interrupted),patch('ttv.models.studio_models.catalogue',return_value=[]):
                with self.assertRaises(InterruptedError):library.chat(card['id'],'Request','chosen',lambda *_:None,lambda:False)
            message=library.get(card['id'])['messages'][-1]
            self.assertEqual(message['content'],'');self.assertTrue(message['partial']);self.assertEqual(message['model_reasoning'],'PROVIDER_PARTIAL_FIXTURE')

    def test_standalone_thinking_commands_save_default_without_inference(self):
        with tempfile.TemporaryDirectory() as folder:
            library=PersonaLibrary(folder);card=library.save({'name':'Test','mode':'chat','messages':[]})
            with patch('ttv.chat.persona_chat.complete') as model:
                result=library.chat(card['id'],'/no_think','coder-7b-unrestricted',lambda *_:None,lambda:False)
                self.assertFalse(result['thinking_enabled']);self.assertEqual(result['messages'],[])
                result=library.chat(card['id'],'/think','coder-7b-unrestricted',lambda *_:None,lambda:False)
                self.assertTrue(result['thinking_enabled']);model.assert_not_called()

    def test_saved_off_preference_reaches_real_completion_adapter(self):
        with tempfile.TemporaryDirectory() as folder:
            library=PersonaLibrary(folder);card=library.save({'name':'Test','mode':'chat','messages':[],'thinking_enabled':False})
            with patch('ttv.chat.persona_chat.complete',return_value={'text':'Final answer','reasoning':''}) as model,patch('ttv.models.studio_models.catalogue',return_value=[]):
                result=library.chat(card['id'],'Question','coder-7b-unrestricted',lambda *_:None,lambda:False)
            self.assertFalse(model.call_args.kwargs['thinking_enabled'])
            self.assertEqual(result['messages'][-1]['content'],'Final answer')
