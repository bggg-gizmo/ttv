"""Progress must reflect work done, not a constant.

The worker prints "denoising step 4 of 22". The runner ignored the numbers and
reported 0.6 for every line, so a bar jumped to 60% and stayed there for the entire
render, and the panel threw the fraction away altogether and only updated a label.
These tests pin the parsing and the widget behaviour that replace that.
"""
from __future__ import annotations

import os
import sys
import time
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ttv.core.optional_engines import _fraction_from

try:
    from PySide6.QtWidgets import QApplication
except Exception:  # pragma: no cover
    QApplication = None


class FractionParsingTests(unittest.TestCase):
    def test_denoising_steps_are_parsed(self):
        self.assertAlmostEqual(_fraction_from("Generating image · denoising step 11 of 22"), 0.5)
        self.assertEqual(_fraction_from("denoising step 22 of 22"), 1.0)

    def test_unremembering_frames_are_parsed(self):
        self.assertAlmostEqual(_fraction_from("Unremembering frame 3 of 6"), 0.5)

    def test_download_sizes_are_parsed(self):
        self.assertAlmostEqual(_fraction_from("depth-v2-small.onnx 12 MiB of 94 MiB"), 12 / 94, places=3)
        self.assertAlmostEqual(_fraction_from("download 1.5 GiB of 3 GiB"), 0.5)

    def test_percentages_are_parsed(self):
        self.assertAlmostEqual(_fraction_from("progress 45%"), 0.45)

    def test_lines_without_numbers_report_nothing(self):
        # Reporting a made-up fraction here is exactly what caused the stuck bar.
        self.assertIsNone(_fraction_from("Loading DreamShaper 8 locally on CPU"))
        self.assertIsNone(_fraction_from(""))


@unittest.skipIf(QApplication is None, "PySide6 is not available")
class ProgressWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from ttv.image.image_panel import ImageStudio
        cls.panel = ImageStudio()

    def test_bar_follows_the_step_fraction(self):
        self.panel.job_started = time.monotonic() - 60
        self.panel.update_job_progress(0.5, "Generating image · denoising step 11 of 22")
        self.assertEqual(self.panel.progress.value(), 50)
        text = self.panel.status.text()
        self.assertIn("50%", text)
        self.assertIn("step 11 of 22", text)
        self.assertIn("elapsed", text)
        self.assertIn("left", text)

    def test_no_estimate_is_invented_before_any_progress(self):
        self.panel.job_started = time.monotonic() - 5
        self.panel.update_job_progress(0.0, "Loading DreamShaper 8 locally on CPU")
        self.assertEqual(self.panel.progress.value(), 0)
        self.assertNotIn("left", self.panel.status.text())

    def test_the_bar_is_determinate_within_a_job(self):
        self.panel.progress.setRange(0, 100)
        self.panel.job_started = time.monotonic()
        self.panel.update_job_progress(0.25, "denoising step 5 of 20")
        self.assertEqual(self.panel.progress.maximum(), 100)
        self.assertEqual(self.panel.progress.value(), 25)


if __name__ == "__main__":
    unittest.main()
