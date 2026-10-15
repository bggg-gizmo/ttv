"""Headless Qt regression checks for the reported playback/resize issues."""
from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QScrollArea
from PySide6.QtMultimedia import QMediaPlayer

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
        self.assertEqual(self.studio.progress_bar.value(), 0)

    def test_pause_state_updates_controls(self):
        self.studio._playback_changed(QMediaPlayer.PlaybackState.PausedState)
        self.assertEqual(self.studio.play_button.text(), "▶  Resume")
        self.studio._playback_changed(QMediaPlayer.PlaybackState.PlayingState)
        self.assertEqual(self.studio.play_button.text(), "Ⅱ  Pause")

    def test_chatterbox_and_openvoice_are_listed(self):
        self.studio.search.setText("chatterbox")
        self.assertGreaterEqual(self.studio.voice_combo.count(), 1)
        self.assertEqual(self.studio.voice_combo.currentData(), "chatterbox_nano")
        self.studio.search.setText("openvoice")
        self.assertEqual(self.studio.voice_combo.currentData(), "openvoice_v2")


if __name__ == "__main__":
    unittest.main()
