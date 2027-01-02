"""Synthetic-history memory/lifecycle fixtures; no model inference or user data."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from ttv.chat.conversation_memory import compact
from ttv.chat.persona_chat import PersonaLibrary


def tokens(messages):return 12+sum(len(m['content']) for m in messages)


class MemoryTests(unittest.TestCase):
    def test_oversized_unicode_is_token_budgeted_without_dropping_history(self):
        history=[dict(role='user',content='漢字🙂'*3000)]
        original=copy.deepcopy(history);saved=[];calls=[]
        def generate(messages,batch):
            self.assertLessEqual(tokens(messages),2048-512-96)
            calls.append(messages);return 'Compact factual memory.'
        summary,cursor,provenance=compact(history,{},'',0,1,2048,512,tokens,generate,
            lambda *x:saved.append(x),lambda *_:None,lambda:False,max_batches=2)
        self.assertEqual(history,original);self.assertEqual(len(calls),2)
        self.assertEqual(cursor,0);self.assertEqual(provenance[0]['start'],0)
        self.assertEqual(provenance[0]['end'],provenance[1]['start'])
        self.assertGreater(saved[-1][2]['offset'],0)
        old_offset=saved[-1][2]['offset']
        _,_,resumed=compact(history,saved[-1][2],summary,cursor,1,2048,512,tokens,generate,
            lambda *x:None,lambda *_:None,lambda:False,max_batches=1)
        self.assertEqual(resumed[0]['start'],old_offset)

    def test_cancellation_after_checkpoint_preserves_completed_work(self):
        state=[]
        with self.assertRaises(InterruptedError):
            compact([dict(role='user',content='x'*9000)],{},'',0,1,2048,512,tokens,
                lambda *_:'saved facts',lambda *x:state.append(x),lambda *_:None,
                lambda:bool(state))
        self.assertEqual(len(state),1);self.assertEqual(state[0][0],'saved facts')

    def test_empty_summary_is_not_committed(self):
        with self.assertRaisesRegex(RuntimeError,'no summary'):
            compact([dict(role='user',content='x')],{},'',0,1,2048,512,tokens,
                lambda *_:'',lambda *_:self.fail('Empty memory committed'),lambda *_:None,lambda:False)

    def test_tokenizer_failure_is_not_replaced_by_byte_estimate(self):
        def unavailable(_):raise RuntimeError('tokenizer unavailable')
        with self.assertRaisesRegex(RuntimeError,'tokenizer unavailable'):
            compact([dict(role='user',content='x')],{},'',0,1,2048,512,unavailable,
                lambda *_:self.fail('Generation before token validation'),lambda *_:None,lambda *_:None,lambda:False)


class PendingLifecycleTests(unittest.TestCase):
    def test_trained_adapter_keeps_existing_automatic_memory_dispatch(self):
        with tempfile.TemporaryDirectory() as folder:
            library,card,_=self.make_card(folder);calls=[]
            def complete(messages,model,*args,**kwargs):
                calls.append(kwargs)
                self.assertNotIn('prepare_messages',kwargs)
                self.assertEqual(model,'trained:synthetic-adapter')
                return {'text':'fixture adapter answer'} if kwargs.get('return_metadata') else 'fixture adapter memory'
            with patch('ttv.chat.persona_chat.complete',side_effect=complete),patch('ttv.models.studio_models.catalogue',return_value=[]):
                result=library.chat(card['id'],'synthetic trained request','trained:synthetic-adapter',lambda *_:None,lambda:False)
            self.assertGreater(len(calls),1);self.assertTrue(result['summary'])
            self.assertEqual(result['messages'][-1]['status'],'complete')

    def make_card(self,folder):
        library=PersonaLibrary(folder)
        history=[dict(role='user' if i%2==0 else 'assistant',content=('synthetic fact '+str(i)+' ')*350) for i in range(82)]
        for i in range(76,82):history[i].update(turn_id='prior-'+str(i),status='pending')
        card=library.save(dict(name='Synthetic',mode='chat',messages=history,summarized_count=64,
            context_tokens=2048,max_tokens=512,auto_memory=True,thinking_enabled=False,allow_handoffs=False))
        return library,card,history

    def test_interrupted_memory_marks_turn_terminal_and_retains_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            library,card,history=self.make_card(folder);summaries=[];profiles=[]
            def complete(messages,model,*args,**kwargs):
                profiles.append((model,kwargs.get('context_tokens'),kwargs.get('max_tokens'),kwargs.get('thinking_enabled',True)))
                if 'prepare_messages' in kwargs:
                    kwargs['prepare_messages'](tokens)
                    self.fail('Cancellation must propagate')
                summaries.append(messages)
                if len(summaries)==2:raise InterruptedError('cancel memory')
                return 'checkpoint facts'
            with patch('ttv.chat.persona_chat.complete',side_effect=complete),patch('ttv.models.studio_models.catalogue',return_value=[]):
                with self.assertRaises(InterruptedError):library.chat(card['id'],'New synthetic request','selected',lambda *_:None,lambda:False)
            saved=library.get(card['id'])
            self.assertEqual(saved['summary'],'checkpoint facts')
            self.assertGreater(saved['memory_checkpoint']['offset'],0)
            self.assertEqual(saved['messages'][-1]['status'],'interrupted')
            self.assertFalse(any(m.get('status')=='pending' for m in saved['messages']))
            self.assertEqual([m['content'] for m in saved['messages'][:-1]],[m['content'] for m in history])
            self.assertTrue(all(p==('selected',2048,512,False) for p in profiles))

    def test_preparation_failure_is_covered_before_final_reply_try_block(self):
        with tempfile.TemporaryDirectory() as folder:
            library=PersonaLibrary(folder);card=library.save(dict(name='Synthetic',mode='chat',messages=[]))
            with patch.object(library,'instruction_paths',side_effect=OSError('synthetic instruction read failure')),patch('ttv.models.studio_models.catalogue',return_value=[]):
                with self.assertRaises(OSError):library.chat(card['id'],'keep my request','selected',lambda *_:None,lambda:False)
            self.assertEqual(library.get(card['id'])['messages'][-1]['status'],'failed')

    def test_memory_and_final_reply_respect_override_and_checkpoint_budget(self):
        with tempfile.TemporaryDirectory() as folder:
            library,card,_=self.make_card(folder);calls=[];phases=[]
            def complete(messages,model,*args,**kwargs):
                calls.append(kwargs)
                if 'prepare_messages' in kwargs:
                    offered=kwargs['prepare_messages'](tokens)
                    self.assertIn('Earlier conversation memory',offered[0]['content'])
                    return dict(text='Actual fixture final answer')
                self.assertFalse(kwargs['thinking_enabled']);return 'durable memory'
            with patch('ttv.chat.persona_chat.complete',side_effect=complete),patch('ttv.models.studio_models.catalogue',return_value=[]):
                result=library.chat(card['id'],'/no_think\nanswer now','selected',lambda f,m:phases.append(m),lambda:False)
            self.assertEqual(len(calls),3) # two bounded memory batches and one final reply
            self.assertEqual(result['messages'][-1]['status'],'complete')
            self.assertEqual(result['messages'][-2]['status'],'complete')
            self.assertTrue(any('budget reached' in m for m in phases))
            self.assertGreater(len(result['memory_provenance']),0)
