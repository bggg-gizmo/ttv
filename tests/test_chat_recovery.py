from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from ttv.chat.persona_chat import PersonaLibrary


class ChatRecoveryTests(unittest.TestCase):
    def test_user_turn_is_committed_before_dispatch_and_partial_survives_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            library=PersonaLibrary(Path(folder))
            card=library.save(dict(name='Test',mode='chat',messages=[]))
            def fail(messages,model,*args,**kwargs):
                stored=PersonaLibrary(Path(folder)).get(card['id'])
                self.assertEqual(stored['messages'][-1]['content'],'Keep this request')
                kwargs['on_chunk']('Partial response')
                raise InterruptedError('cancelled')
            with patch('ttv.chat.persona_chat.complete',side_effect=fail),patch('ttv.models.studio_models.catalogue',return_value=[]):
                with self.assertRaises(InterruptedError):
                    library.chat(card['id'],'Keep this request','selected',lambda *_:None,lambda:False)
            saved=PersonaLibrary(Path(folder)).get(card['id'])
            self.assertEqual(saved['messages'][-1]['content'],'Partial response')
            self.assertEqual(saved['messages'][-1]['status'],'interrupted')
            self.assertTrue(saved['messages'][-1]['partial'])
