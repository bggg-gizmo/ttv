import tempfile,struct,unittest
from pathlib import Path
from unittest.mock import patch
from ttv.models.gguf_resources import model_files,load_plan,GIB,cpu_launch_flags,reasoning_launch_flags,prepare_reasoning_messages,split_thinking_control
class GgufResourceTests(unittest.TestCase):
    def test_complete_set_and_independent_memory_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            first=Path(folder)/'large-00001-of-00002.gguf'
            for i in (1,2):first.with_name(f'large-{i:05d}-of-00002.gguf').write_bytes(b'GGUF'+struct.pack('<I',3)+bytes(16))
            self.assertEqual(len(model_files(first)),2)
            with patch('ttv.models.gguf_resources.memory_status',return_value={'physical_bytes':16*GIB,'available_bytes':GIB}):self.assertEqual(load_plan(first)['shards'],2)
            with patch('ttv.models.gguf_resources.memory_status',return_value={'physical_bytes':16*GIB,'available_bytes':1}):
                with self.assertRaises(MemoryError):load_plan(first)
            first.with_name('large-00002-of-00002.gguf').unlink()
            with self.assertRaisesRegex(ValueError,'Missing'):model_files(first)

    def test_exact_27b_memory_profile_does_not_change_7b_or_other_models(self):
        self.assertEqual(cpu_launch_flags('qwen35-27b-uncensored-iq3xxs'),['--batch-size','32','--ubatch-size','32','--no-repack'])
        self.assertEqual(cpu_launch_flags('coder-7b-unrestricted'),['--batch-size','128'])
        self.assertEqual(cpu_launch_flags('gguf:custom.gguf'),['--batch-size','128'])

    def test_exact_27b_reserves_final_answer_tokens(self):
        self.assertEqual(reasoning_launch_flags('qwen35-27b-uncensored-iq3xxs',96),['--reasoning-budget','48'])
        self.assertEqual(reasoning_launch_flags('qwen35-27b-uncensored-iq3xxs',512),['--reasoning-budget','256'])
        self.assertEqual(reasoning_launch_flags('coder-7b-unrestricted',96),[])

    def test_exact_27b_no_think_uses_native_switch_without_mutating_history(self):
        model='qwen35-27b-uncensored-iq3xxs'
        original=[{'role':'user','content':'/no_think\nEarlier question'}, {'role':'assistant','content':'Earlier answer'}, {'role':'user','content':'Current question\n/no_think'}]
        prepared,disabled=prepare_reasoning_messages(model,original)
        self.assertTrue(disabled)
        self.assertEqual(prepared[0]['content'],'Earlier question')
        self.assertEqual(prepared[-1]['content'],'Current question')
        self.assertEqual(original[-1]['content'],'Current question\n/no_think')
        self.assertEqual(reasoning_launch_flags(model,96,disabled),['--reasoning','off','--chat-template-kwargs','{"enable_thinking":false}'])
        next_turn=original+[{'role':'assistant','content':'OK'},{'role':'user','content':'Next question'}]
        _,disabled=prepare_reasoning_messages(model,next_turn)
        self.assertFalse(disabled)
        self.assertEqual(prepare_reasoning_messages('coder-3b',original),(original,False))
        prepared_7b,disabled_7b=prepare_reasoning_messages('coder-7b-unrestricted',original)
        self.assertTrue(disabled_7b)
        self.assertEqual(prepared_7b[-1]['content'],'Current question')
        self.assertEqual(reasoning_launch_flags('coder-7b-unrestricted',96,disabled_7b),['--reasoning','off','--chat-template-kwargs','{"enable_thinking":false}'])
        with self.assertRaisesRegex(ValueError,'follow it with a message'):
            prepare_reasoning_messages(model,[{'role':'user','content':'/no_think'}])

    def test_saved_default_and_explicit_think_override(self):
        model='qwen35-27b-uncensored-iq3xxs'
        body=[{'role':'user','content':'Question'}]
        self.assertTrue(prepare_reasoning_messages(model,body,thinking_enabled=False)[1])
        prepared,disabled=prepare_reasoning_messages(model,[{'role':'user','content':'/think Question'}],thinking_enabled=False)
        self.assertFalse(disabled)
        self.assertEqual(prepared[-1]['content'],'Question')
        self.assertEqual(split_thinking_control('/no_think'),(False,''))
        self.assertEqual(split_thinking_control('/think'),(True,''))
        self.assertEqual(split_thinking_control('Explain /no_think syntax'),(None,'Explain /no_think syntax'))
