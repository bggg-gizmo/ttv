"""FAT32 model imports must produce complete, readable GGUF shard sets."""
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ttv.models.model_library import FAT32_MAX_FILE, _fits_fat32, split_gguf, import_model


class ModelShardingTests(unittest.TestCase):
    def test_cancelled_shard_import_does_not_install_an_incomplete_set(self):
        import struct
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);destination=root/'engines'
            source=root/'source';source.mkdir()
            for number in (1,2):
                (source/f'model-{number:05d}-of-00002.gguf').write_bytes(b'GGUF'+struct.pack('<I',3)+bytes(16))
            calls=[]
            def progress(fraction,message):calls.append(fraction)
            with patch('ttv.models.studio_models.engines',return_value=destination):
                with self.assertRaises(InterruptedError):
                    import_model(source/'model-00001-of-00002.gguf',progress,lambda:bool(calls))
                self.assertEqual(list((destination/'gguf/models').glob('*.gguf')),[])
                import_model(source/'model-00001-of-00002.gguf')
            self.assertEqual(len(list((destination/'gguf/models').glob('*.gguf'))),2)

    def test_per_file_limit_is_checked_before_import(self):
        class ModelFile:
            name = "too-large.safetensors"
            def stat(self):
                return SimpleNamespace(st_size=FAT32_MAX_FILE + 1)
        with self.assertRaisesRegex(ValueError, "FAT32"):
            _fits_fat32(ModelFile())

    def test_official_split_output_is_complete_before_install(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "sample.gguf"
            source.write_bytes(b"GGUF" + bytes(20))
            runtime = root / "llama-server.exe"
            runtime.with_name("llama-gguf-split.exe").touch()
            destination = root / "usb-models"

            def incomplete(command, progress, cancelled, env, timeout):
                Path(str(command[-1]) + "-00001-of-00002.gguf").write_bytes(b"GGUF")

            with patch('ttv.models.studio_models.llama_server', return_value=runtime), \
                 patch('ttv.core.optional_engines._run', side_effect=incomplete):
                with self.assertRaisesRegex(RuntimeError, "incomplete shard set"):
                    split_gguf(source, destination)
            self.assertEqual(list(destination.glob("*.gguf")), [])

            def complete(command, progress, cancelled, env, timeout):
                for number in (1, 2):
                    Path(str(command[-1]) + f"-{number:05d}-of-00002.gguf").write_bytes(b"GGUF")

            with patch('ttv.models.studio_models.llama_server', return_value=runtime), \
                 patch('ttv.core.optional_engines._run', side_effect=complete):
                split_gguf(source, destination)
            self.assertEqual(len(list(destination.glob("*.gguf"))), 2)


if __name__ == "__main__":
    unittest.main()
