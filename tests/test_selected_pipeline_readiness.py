from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from ttv.image.image_engine import image_ready


class SelectedPipelineReadinessTests(unittest.TestCase):
    def test_explicit_pipeline_does_not_require_dreamshaper_weights(self):
        with tempfile.TemporaryDirectory() as location:
            root=Path(location);runtime=root/'python.exe';runtime.touch()
            selected=root/'selected';selected.mkdir()
            (selected/'model_index.json').write_text('{}')
            for name in ('unet','text_encoder','vae'):
                component=selected/name;component.mkdir()
                (component/'weights.safetensors').touch()
            with patch('ttv.image.image_engine.image_home',return_value=root),patch('ttv.image.image_engine.image_python',return_value=runtime):
                self.assertFalse(image_ready())
                self.assertTrue(image_ready(selected))
                (selected/'vae/weights.safetensors').unlink()
                self.assertFalse(image_ready(selected))
