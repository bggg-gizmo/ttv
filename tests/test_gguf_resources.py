import tempfile,struct,unittest
from pathlib import Path
from unittest.mock import patch
from ttv.models.gguf_resources import model_files,load_plan,GIB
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
