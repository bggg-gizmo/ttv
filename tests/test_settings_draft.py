"""Settings must round-trip every key the program writes.

read_settings() merged the file into a fixed defaults dict and kept only keys that
already existed there. Everything else the app stored - the image draft, the chosen
look, the setup-complete flag - was discarded on read, so it never survived a
restart and the first-run dialog could reappear indefinitely.
"""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ttv.voice.ttv_core as ttv_core

try:
    from PySide6.QtWidgets import QApplication
except Exception:  # pragma: no cover
    QApplication = None


class SettingsRoundTripTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.settings = Path(self.temp.name) / "settings.json"
        self.patch = mock.patch.object(ttv_core, "settings_file", return_value=self.settings)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_unknown_keys_survive_a_save_and_read(self):
        data = dict(ttv_core.read_settings())
        data.update({"image_prompt": "a woman by a lake", "image_look": "Turbo",
                     "setup_complete": True})
        ttv_core.save_settings(data)
        back = ttv_core.read_settings()
        self.assertEqual(back["image_prompt"], "a woman by a lake")
        self.assertEqual(back["image_look"], "Turbo")
        self.assertIs(back["setup_complete"], True)

    def test_known_defaults_still_present(self):
        back = ttv_core.read_settings()
        for key in ("voice_dir", "voice", "speed", "format", "output_root"):
            self.assertIn(key, back)

    def test_a_stale_writer_cannot_wipe_another_key(self):
        # A window opened before a setting changed must not erase it on its next save.
        chosen = "C:/Users/ExampleUser/Desktop/TextToVoice"
        fresh = dict(ttv_core.read_settings())
        fresh["output_root"] = chosen
        ttv_core.save_settings(fresh)
        stale = dict(ttv_core.read_settings())
        stale["output_root"] = ""
        stale["voice"] = "bf_emma"
        ttv_core.save_settings(stale)
        self.assertEqual(ttv_core.read_settings()["output_root"], chosen)

    def test_a_corrupt_file_falls_back_to_defaults(self):
        self.settings.parent.mkdir(parents=True, exist_ok=True)
        self.settings.write_text("{not json", encoding="utf-8")
        self.assertIn("voice", ttv_core.read_settings())


@unittest.skipIf(QApplication is None, "PySide6 is not available")
class DraftPersistenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_a_draft_is_restored_in_a_new_panel(self):
        with tempfile.TemporaryDirectory() as temp:
            settings = Path(temp) / "settings.json"
            with mock.patch.object(ttv_core, "settings_file", return_value=settings):
                from ttv.image.image_panel import ImageStudio
                first = ImageStudio()
                first.prompt.setPlainText("draft survives a restart")
                first.negative.setText("blurry")
                first.save_draft()
                second = ImageStudio()
                self.assertEqual(second.prompt.toPlainText(), "draft survives a restart")
                self.assertEqual(second.negative.text(), "blurry")


if __name__ == "__main__":
    unittest.main()
