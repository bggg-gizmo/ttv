"""The Look selector must never lie about what will be rendered.

Three defects this pins down, all found by reading the button paths rather than by
pressing them:

* Photo HQ asked for 640 px, but 640 was not offered by the size control, so the
  request silently kept whatever size was already selected.
* The look was connected to currentIndexChanged but never applied once at startup,
  so the window showed "Turbo" while the request still used DPM++ and guidance 7.
* Choosing Turbo set guidance to 1.5 and never restored it, so switching back to
  Photo produced flat, under-directed images.
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    from PySide6.QtWidgets import QApplication
except Exception:  # pragma: no cover - PySide6 is a hard dependency of the app
    QApplication = None


@unittest.skipIf(QApplication is None, "PySide6 is not available")
class LookSelectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from ttv.image.image_panel import ImageStudio
        cls.panel = ImageStudio()

    def test_every_size_a_look_asks_for_is_offered(self):
        offered = {self.panel.size.itemData(i) for i in range(self.panel.size.count())}
        for index in range(self.panel.look.count()):
            edge = self.panel.look.itemData(index)[0]
            self.assertIn(edge, offered, f"look '{self.panel.look.itemText(index)}' asks for {edge}px "
                                        "which the size control cannot select")

    def test_the_shown_look_is_the_applied_look_after_construction(self):
        edge, steps, _fps, scheduler, _photo = self.panel.look.currentData()
        self.assertEqual(self.panel.size.currentData(), edge)
        self.assertEqual(self.panel.steps.value(), steps)
        self.assertEqual(getattr(self.panel, "scheduler", None), scheduler)

    def test_turbo_uses_a_low_guidance_and_a_lora(self):
        self.panel.look.setCurrentIndex(0)  # Turbo
        if getattr(self.panel, "scheduler", "") != "lcm":
            self.skipTest("LCM-LoRA is not installed on this machine")
        self.assertAlmostEqual(self.panel.guidance.value(), 1.5, places=2)
        self.assertTrue(self.panel.lora.text().strip().endswith(".safetensors"))

    def test_switching_back_to_photo_restores_a_normal_guidance(self):
        self.panel.look.setCurrentIndex(0)  # Turbo
        photo_index = next(i for i in range(self.panel.look.count())
                           if self.panel.look.itemText(i).startswith("Photo ·"))
        self.panel.look.setCurrentIndex(photo_index)
        self.assertEqual(self.panel.scheduler, "dpmpp2m")
        self.assertAlmostEqual(self.panel.guidance.value(), 7.0, places=2)

    def test_photo_hq_selects_its_own_size_and_step_count(self):
        hq_index = next(i for i in range(self.panel.look.count())
                        if self.panel.look.itemText(i).startswith("Photo HQ"))
        self.panel.look.setCurrentIndex(hq_index)
        edge, steps, _fps, scheduler, photo = self.panel.look.currentData()
        self.assertEqual(self.panel.size.currentData(), edge)
        self.assertEqual(edge, 640)
        self.assertEqual(self.panel.steps.value(), steps)
        self.assertTrue(photo)
        self.assertEqual(scheduler, "dpmpp2m")


if __name__ == "__main__":
    unittest.main()
