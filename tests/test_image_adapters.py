import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from ttv.image.image_worker import configure_adapters, normalize_adapters


class AdapterExecutionTests(unittest.TestCase):
    def test_reused_pipeline_applies_both_weights_and_removes_stale_adapters(self):
        class Pipeline:
            def __init__(self): self.loaded=[];self.weights=[];self.unloads=0
            def load_lora_weights(self, state, adapter_name): self.loaded.append(adapter_name)
            def set_adapters(self, names, adapter_weights): self.weights.append((names, adapter_weights))
            def unload_lora_weights(self): self.unloads+=1
        with tempfile.TemporaryDirectory() as folder:
            first=Path(folder)/'first.safetensors';first.touch()
            second=Path(folder)/'second.safetensors';second.touch()
            fake=types.ModuleType('safetensors.torch');fake.load_file=lambda *_args,**_kwargs:{}
            pipe=Pipeline()
            with patch.dict(sys.modules,{'safetensors.torch':fake}):
                request=dict(lora=str(first),lora_scale=.6,adapters=[dict(file=str(second),scale=.3)])
                configure_adapters(pipe,request)
                self.assertEqual(pipe.loaded,['local','local_1'])
                self.assertEqual(pipe.weights[-1],(['local','local_1'],[.6,.3]))
                configure_adapters(pipe,dict(request,lora_scale=.9))
                self.assertEqual(len(pipe.loaded),2)
                self.assertEqual(pipe.weights[-1][1],[.9,.3])
                configure_adapters(pipe,{})
                self.assertEqual(pipe.unloads,1)
                self.assertEqual(pipe._ttv_adapter_files,())

    def test_invalid_stack_cannot_silently_drop_an_adapter(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'one.safetensors';path.touch()
            with self.assertRaisesRegex(ValueError,'twice'):
                normalize_adapters(path,1.,[dict(file=str(path),scale=.2)])
            for scale in (float('nan'),float('inf'),-.1,2.1):
                with self.assertRaisesRegex(ValueError,'weight'):
                    normalize_adapters(path,scale)
            with self.assertRaisesRegex(ValueError,'existing'):
                normalize_adapters(adapters=[dict(file='')])
            with self.assertRaisesRegex(ValueError,'four'):
                normalize_adapters(adapters=[dict(file=str(path))]*5)


class AdapterControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app=QApplication.instance() or QApplication([])

    def test_rows_keep_independent_weights_and_require_deliberate_selection(self):
        from ttv.image.image_adapter_controls import AdapterStack
        stack=AdapterStack(lambda:[Path('first.safetensors'),Path('second.safetensors')])
        stack.add_row(dict(file='first.safetensors',scale=.6))
        stack.add_row(dict(file='second.safetensors',scale=.3))
        self.assertEqual([e['scale'] for e in stack.entries()],[.6,.3])
        stack.rows[0][2].setValue(.8)
        self.assertEqual([e['scale'] for e in stack.entries()],[.8,.3])
        stack.add_row()
        with self.assertRaisesRegex(ValueError,'Select a LoRA'):stack.entries()
        stack.close()
