import tempfile,unittest
from unittest.mock import patch
from ttv.chat.conversation_intent import is_continuation
from ttv.chat.persona_chat import PersonaLibrary

class TypedContinuationTests(unittest.TestCase):
    def test_explicit_intent_does_not_consume_new_instructions(self):
        for text in ('continue','Please continue!','continue please','go on','Continue from where you left off.'):
            self.assertTrue(is_continuation(text))
        for text in ('Explain the continue statement in Python','Continue with a different topic','Please summarize the attachment'):
            self.assertFalse(is_continuation(text))
    def test_normal_chat_api_continues_the_existing_reply(self):
        with tempfile.TemporaryDirectory() as folder:
            library=PersonaLibrary(folder);card=library.save(dict(name='Test',mode='chat',messages=[dict(role='user',content='Write code'),dict(role='assistant',content='```python\nx = 1\n')]))
            with patch('ttv.chat.persona_chat.complete',return_value={'text':'print(x)\n```'}),patch('ttv.models.studio_models.catalogue',return_value=[]):
                result=library.chat(card['id'],'continue','chosen',lambda *_:None,lambda:False)
            self.assertEqual(len(result['messages']),2);self.assertEqual(result['messages'][-1]['content'],'```python\nx = 1\nprint(x)\n```')
