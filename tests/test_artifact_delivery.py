import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from ttv.chat.artifact_delivery import request_plan,deliver
from ttv.chat.code_artifacts import safe_target
from ttv.chat.persona_chat import PersonaLibrary

class ArtifactDeliveryTests(unittest.TestCase):
    def test_complete_project_and_txt_companions(self):
        with tempfile.TemporaryDirectory() as root:
            folder=Path(root)/'result'
            plan=request_plan('Create src/main.py and config.json')
            result=deliver(plan,'```python src/main.py\nprint("Hello")\n```\n```json config.json\n{"ok": true}\n```',folder)
            self.assertEqual(result['status'],'saved')
            self.assertEqual(len(result['files']),4)
            self.assertEqual((folder/'src/main.py').read_bytes(),(folder/'src/main.py.txt').read_bytes())
            self.assertTrue(json.loads((folder/'config.json').read_text())['ok'])
    def test_partial_source_never_claims_delivery(self):
        with tempfile.TemporaryDirectory() as root:
            result=deliver(request_plan('Create a Python script'),'```python main.py\ndef unfinished(',Path(root)/'new')
            self.assertEqual(result['status'],'needs_continuation');self.assertEqual(result['files'],[])
    def test_actual_model_filename_comment_style(self):
        with tempfile.TemporaryDirectory() as root:
            text='```python\n# add.py\ndef add(a, b):\n    return a + b\n```\n```json\n# settings.json\n{"operation":"addition"}\n```'
            result=deliver(request_plan('Create add.py and settings.json'),text,Path(root)/'files')
            self.assertEqual(result['status'],'saved')
            self.assertEqual(json.loads((Path(root)/'files/settings.json').read_text())['operation'],'addition')
    def test_paths_cannot_escape_outputs(self):
        with tempfile.TemporaryDirectory() as root:
            for name in ('../outside.py','C:/outside.py','/outside.py','a/../../outside.py','aux.txt','x:stream.py'):
                with self.assertRaises(ValueError):safe_target(root,name)
    def test_continuation_delivers_full_original_file_request(self):
        with tempfile.TemporaryDirectory() as root:
            library=PersonaLibrary(Path(root)/'state');card=library.save(dict(mode='chat',name='Code',messages=[dict(role='user',content='Create hello.py'),dict(role='assistant',content='```python hello.py\nprint(')]))
            def save(plan,text):return deliver(plan,text,Path(root)/'files')
            with patch('ttv.chat.persona_chat.complete',return_value={'text':'"hello")\n```'}),patch('ttv.models.studio_models.catalogue',return_value=[]),patch('ttv.chat.artifact_delivery.for_reply',side_effect=save):
                result=library.chat(card['id'],'continue','selected',lambda *_:None,lambda:False)
            delivery=result['messages'][-1]['artifact_delivery'];self.assertEqual(delivery['status'],'saved')
            self.assertEqual((Path(root)/'files/hello.py').read_text(),'print("hello")\n')
            self.assertEqual(library.get(card['id'])['messages'][-1]['artifact_delivery'],delivery)
    def test_ordinary_discussion_does_not_export(self):
        self.assertIsNone(request_plan('What is a Python decorator?'))
