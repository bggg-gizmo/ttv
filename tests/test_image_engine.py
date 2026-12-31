import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ttv.image.image_engine import generate_image


class ImageInputTests(unittest.TestCase):
    def test_source_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "portrait.png"
            original = b"original image bytes"
            source.write_bytes(original)
            with patch('ttv.image.image_engine.image_ready', return_value=True), patch('ttv.image.image_engine._worker') as worker:
                with self.assertRaises(ValueError):
                    generate_image(source, source, "watercolor", "", .35, 20, 7, 42, 512,
                                   lambda *_: None, lambda: False)
                worker.assert_not_called()
            self.assertEqual(source.read_bytes(), original)

    def test_blank_prompt_does_not_start_model_inference(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "portrait.png"
            source.write_bytes(b"source image")
            with patch('ttv.image.image_engine.image_ready', return_value=True), patch('ttv.image.image_engine._worker') as worker:
                with self.assertRaises(ValueError):
                    generate_image(source, Path(temp)/"new.png", " ", "", .35, 20, 7, 42, 512,
                                   lambda *_: None, lambda: False)
                worker.assert_not_called()
