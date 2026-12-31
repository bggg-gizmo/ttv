"""Regression tests for added local voice styles and optional engine plumbing."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import ttv.core.optional_engines as optional_engines
from ttv.voice.ttv_core import Voice, imported_style_root, imported_voice_catalogue


class ExtraVoiceTests(unittest.TestCase):
    def test_imported_catalogue_is_separate_from_builtin_voices(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.dict(os.environ, {"LOCALAPPDATA": folder}):
                root = imported_style_root()
                root.mkdir(parents=True)
                (root / "bf_emma.npy").write_bytes(b"test")
                (root / "bad_name.npy").write_bytes(b"test")
                options = imported_voice_catalogue()
                self.assertEqual([voice.key for voice in options], ["pt_bf_emma"])
                self.assertEqual(options[0].engine, "Kokoro PT")

    def test_import_rejects_other_extensions(self):
        with tempfile.TemporaryDirectory() as folder:
            invalid = Path(folder) / "bf_emma.exe"
            invalid.write_bytes(b"a")
            with self.assertRaisesRegex(ValueError, "Kokoro"):
                optional_engines.import_kokoro_pt(invalid, lambda *_: None, lambda: False)

    def test_nothing_downloaded_on_module_import(self):
        # Importing the optional installer must never implicitly download
        # PyTorch or any external runtime.
        self.assertFalse(hasattr(optional_engines, "AUTO_INSTALL_AT_IMPORT"))

    def test_optional_engine_is_absent_if_not_installed(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.dict(os.environ, {"LOCALAPPDATA": folder}):
                self.assertFalse(optional_engines.engine_ready("chatterbox"))
                self.assertFalse(optional_engines.engine_ready("openvoice"))
                self.assertFalse(optional_engines.engine_ready("ptstyle"))


if __name__ == "__main__":
    unittest.main()
