"""Regression coverage for models disappearing when portable state moves AppData."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

class PortableModelPaths(unittest.TestCase):
    def test_all_engine_consumers_use_the_portable_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);engine=root/'usb/app/engines'
            with patch.dict(os.environ,{'TTV_ENGINE_ROOT':str(engine),'LOCALAPPDATA':str(root/'private-state')}):
                from ttv.core.first_run import COMPONENTS
                from ttv.models.model_registry import model_root
                from ttv.printing.print_studio import _depth_model
                from ttv.voice.voice_cards import find_ffmpeg
                depth=engine/'image-studio/depth/depth-v2-small.onnx';depth.parent.mkdir(parents=True);depth.touch()
                ffmpeg=engine/'sadtalker/tools/ffmpeg.exe';ffmpeg.parent.mkdir(parents=True);ffmpeg.touch()
                self.assertEqual(model_root(),engine/'image-studio/models')
                self.assertEqual(_depth_model(),depth)
                self.assertEqual(find_ffmpeg(),ffmpeg)
                self.assertEqual(next(c for c in COMPONENTS if c.key=='depth').path(),depth)

    def test_builtin_split_model_requires_every_shard(self):
        import ttv.models.studio_models as studio_models
        with tempfile.TemporaryDirectory() as temp,patch.dict(os.environ,{'TTV_ENGINE_ROOT':temp}):
            folder=Path(temp)/'gguf/models';folder.mkdir(parents=True)
            stem=Path(studio_models.MODELS['coder-7b-unrestricted']['file']).stem
            first=folder/(stem+'-00001-of-00002.gguf');first.touch()
            self.assertFalse(studio_models.installed('coder-7b-unrestricted'))
            (folder/(stem+'-00002-of-00002.gguf')).touch()
            self.assertEqual(studio_models.model_path('coder-7b-unrestricted'),first)
            self.assertTrue(studio_models.installed('coder-7b-unrestricted'))
