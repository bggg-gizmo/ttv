"""Headless Qt regression checks for the reported playback/resize issues."""
from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QScrollArea, QTabWidget
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtGui import QTextCursor

from main import Studio


class PlaybackUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def setUp(self):
        self.studio = Studio()

    def tearDown(self):
        self.studio.close()

    def test_sidebar_scrollable_at_smaller_window_sizes(self):
        self.studio.resize(940, 550)
        sidebar = self.studio.findChild(QScrollArea, "sidebarScroll")
        self.assertIsNotNone(sidebar)
        self.assertIsNotNone(sidebar.widget())
        self.assertGreater(sidebar.widget().layout().count(), 5)

    def test_audio_end_resets_play_label(self):
        self.studio.play_button.setText("Ⅱ  Pause")
        self.studio._media_status_changed(QMediaPlayer.MediaStatus.EndOfMedia)
        self.assertEqual(self.studio.play_button.text(), "▶  Play again")

    def test_stop_rewinds_and_sets_ready_state(self):
        self.studio.play_button.setText("Ⅱ  Pause")
        self.studio._stop_playback()
        self.assertEqual(self.studio.play_button.text(), "▶  Play")
        self.assertEqual(self.studio.playback_bar.value(), 0)

    def test_task_and_playback_have_independent_progress(self):
        self.studio.progress_bar.setValue(76)
        self.studio._duration_changed(10_000)
        self.studio._position_changed(2_500)
        self.assertEqual(self.studio.playback_bar.value(), 25)
        self.assertEqual(self.studio.progress_bar.value(), 76)

    def test_end_of_media_sets_playback_complete(self):
        self.studio._media_status_changed(QMediaPlayer.MediaStatus.EndOfMedia)
        self.assertEqual(self.studio.playback_bar.value(), 100)

    def test_pause_state_updates_controls(self):
        self.studio._playback_changed(QMediaPlayer.PlaybackState.PausedState)
        self.assertEqual(self.studio.play_button.text(), "▶  Resume")
        self.studio._playback_changed(QMediaPlayer.PlaybackState.PlayingState)
        self.assertEqual(self.studio.play_button.text(), "Ⅱ  Pause")

    def test_actor_studio_is_additive_and_preserves_original_tab(self):
        tabs = self.studio.findChild(QTabWidget, "studioTabs")
        self.assertIsNotNone(tabs)
        from native_studios import TAB_NAMES
        self.assertEqual([tabs.tabText(i) for i in range(tabs.count())],TAB_NAMES)
        self.assertEqual(tabs.tabText(0), "Voiceover Studio")
        self.assertEqual(tabs.tabText(1), "Character Actor Studio")
        self.assertEqual(tabs.tabText(2), "Avatar Studio")
        self.assertEqual(tabs.tabText(3), "Image Studio")
        self.assertEqual(tabs.tabText(4), "Print Studio")
        self.assertFalse(self.studio.phone.is_on)
        self.assertIsNotNone(self.studio.text)
        self.assertIsNotNone(self.studio.actor_script)
        self.assertIsNotNone(self.studio.actor_profile_name)

    def test_character_script_can_be_entered_without_affecting_original_script(self):
        self.studio.text.setPlainText("Original narrator text")
        self.studio.actor_script.setPlainText("Host: Character dialogue")
        self.assertEqual(self.studio.text.toPlainText(), "Original narrator text")
        self.assertEqual(self.studio.actor_script.toPlainText(),
                         "Host: Character dialogue")

    def test_both_studios_accept_mp4_and_mp3_voice_references(self):
        selected = str(Path.home() / "recorded-speaking-voice.mp4")
        with patch("main.QFileDialog.getOpenFileName",
                   return_value=(selected, "")) as chooser:
            self.studio._choose_reference()
            self.assertEqual(self.studio._reference_audio, Path(selected))
            self.assertIn("*.mp4", chooser.call_args.args[3])
            self.assertIn("*.mp3", chooser.call_args.args[3])
            self.studio._actor_choose_reference()
            self.assertEqual(self.studio.actor_reference, Path(selected))
            self.assertIn("*.mp4", chooser.call_args.args[3])
            self.assertIn("*.mp3", chooser.call_args.args[3])

    def test_character_profile_import_uses_background_job(self):
        if self.studio.actor_library is None:
            self.skipTest("Character library is unavailable in test environment")
        self.studio.actor_reference = Path.home() / "voice.mp4"
        self.studio.actor_profile_name.setText("Narrator")
        with patch.object(self.studio, "_begin") as start:
            self.studio._actor_add_profile()
        start.assert_called_once()
        self.assertEqual(start.call_args.args[0], "actor_profile")
        self.assertEqual(start.call_args.kwargs["recording"].suffix, ".mp4")

    def test_supported_nano_style_picker_inserts_real_model_token(self):
        self.studio.text.setPlainText("Hello narrator!")
        self.studio.text.moveCursor(QTextCursor.MoveOperation.End)
        index = self.studio.expression_tag.findText("[angry]")
        self.assertGreaterEqual(index, 0)
        self.studio.expression_tag.setCurrentIndex(index)
        self.studio._insert_expression(self.studio.text, self.studio.expression_tag)
        self.assertIn("[angry]", self.studio.text.toPlainText())
        self.assertIn("Hello narrator!", self.studio.text.toPlainText())

        self.studio.actor_script.setPlainText("Host: First line")
        self.studio.actor_script.moveCursor(
            QTextCursor.MoveOperation.End)
        index = self.studio.actor_expression_tag.findText("[clear throat]")
        self.assertGreaterEqual(index, 0)
        self.studio.actor_expression_tag.setCurrentIndex(index)
        self.studio._insert_expression(
            self.studio.actor_script, self.studio.actor_expression_tag)
        self.assertIn("[clear throat]", self.studio.actor_script.toPlainText())
        self.assertIn("Host: First line", self.studio.actor_script.toPlainText())

    def test_avatar_tab_is_integrated_not_a_separate_program(self):
        tabs = self.studio.findChild(QTabWidget, "studioTabs")
        self.assertIsNotNone(tabs)
        self.assertEqual(tabs.tabText(2), "Avatar Studio")
        self.assertIsNotNone(self.studio.avatar_list)
        self.assertIsNotNone(self.studio.avatar_preview)
        self.assertIsNotNone(self.studio.avatar_render_button)
        self.assertIsNotNone(self.studio.avatar_style)
        self.assertEqual(self.studio.avatar_style.currentData(), "neural256")
        self.assertIsNotNone(self.studio.actor_script)
        self.assertIsNotNone(self.studio.text)

    def test_avatar_render_uses_latest_voice_audio_and_existing_job(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            from PIL import Image
            from avatar_studio import AvatarLibrary
            self.studio.avatar_library = AvatarLibrary(Path(folder) / "avatars")
            photo = Path(folder) / "portrait.png"
            Image.effect_noise((400, 400), 35).convert("RGB").save(photo)
            avatar = self.studio.avatar_library.add_photo("Self", photo)
            self.studio._avatar_refresh(avatar.id)
            voice = Path(folder) / "voice.wav"
            voice.write_bytes(b"dummy wav source")
            self.studio.preview = voice
            self.studio.avatar_external_audio = None
            destination = str(Path(folder) / "talking_self.mp4")
            with patch("main.QFileDialog.getSaveFileName",
                       return_value=(destination, "MP4 Video (*.mp4)")), \
                 patch.object(self.studio, "_begin") as start, \
                 patch("main.neural_ready", return_value=True), \
                 patch.object(self.studio, "_save_preferences"):
                self.studio._avatar_render()
            start.assert_called_once()
            self.assertEqual(start.call_args.args[0], "avatar_render")
            params = start.call_args.kwargs
            self.assertEqual(params["audio"], voice)
            self.assertEqual(params["photo"], self.studio.avatar_library.photo_path(avatar))
            self.assertEqual(params["style"], "neural256")
            self.assertEqual(params["resolution"], 512)

    def test_chatterbox_and_openvoice_are_listed(self):
        self.studio.search.setText("chatterbox")
        self.assertGreaterEqual(self.studio.voice_combo.count(), 1)
        self.assertEqual(self.studio.voice_combo.currentData(), "chatterbox_nano")
        self.studio.search.setText("openvoice")
        self.assertEqual(self.studio.voice_combo.currentData(), "openvoice_v2")


if __name__ == "__main__":
    unittest.main()
