"""Attach tests: do the Image Studio dropdowns actually reach the engine request?

These instantiate the real panel offscreen, set the combos the way a user would,
then intercept the job the panel tries to start. A dropdown that is visible but
not wired shows up here as a missing style suffix or a square size.
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    from PySide6.QtWidgets import QApplication, QWidget
except Exception:  # pragma: no cover - Qt is a runtime dependency of the app
    QApplication = None


@unittest.skipIf(QApplication is None, "PySide6 is not available")
class ImagePanelWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make_panel(self):
        from ttv.image.image_panel import ImageStudio
        # The panel parents itself to this widget; keep a live reference or Qt
        # destroys the C++ objects the moment it is collected.
        self._parent = QWidget()
        panel = ImageStudio(self._parent)
        self._panel = panel
        return panel

    def test_source_retention_presets_set_real_edit_strength(self):
        panel=self.make_panel()
        panel.mode.setCurrentIndex(panel.mode.findData("edit"))
        panel.preserve_buttons[0].click()
        self.assertAlmostEqual(panel.strength.value(),.20)
        panel.preserve_buttons[2].click()
        self.assertAlmostEqual(panel.strength.value(),.65)

    def test_check_prompt_inspects_current_workflow_without_changing_text(self):
        panel=self.make_panel()
        panel.prompt.setPlainText('a ceramic teapot')
        panel.mode.setCurrentIndex(panel.mode.findData('edit'))
        with patch('ttv.image.image_panel.image_ready',return_value=True):
            findings=panel.request_findings()
        self.assertTrue(any('source image' in text for text in findings))
        self.assertEqual(panel.prompt.toPlainText(),'a ceramic teapot')

    def test_adapter_selector_tracks_manual_and_preset_changes(self):
        panel=self.make_panel()
        panel.lora.setText('custom-adapter.safetensors')
        self.assertEqual(panel.adapter_pick.currentData(),'custom-adapter.safetensors')
        panel.refresh_models()
        self.assertEqual(panel.adapter_pick.currentData(),'custom-adapter.safetensors')
        panel.lora.clear()
        self.assertEqual(panel.adapter_pick.currentData(),'')
        self.assertEqual(panel.adapter_pick.currentIndex(),0)

    def test_masked_mode_and_custom_dimensions_are_real_request_settings(self):
        panel=self.make_panel()
        panel.pipeline_pick.setCurrentIndex(panel.pipeline_pick.findData('dreamshaper-8'))
        panel.mode.setCurrentIndex(panel.mode.findData('masked'))
        panel.custom_dimensions.setChecked(True);panel.width_px.setValue(320);panel.height_px.setValue(256)
        self.assertEqual(panel.dimensions(),(320,256))
        self.assertFalse(panel.mask_button.isHidden())
        self.assertTrue(panel.strength.isEnabled())

    def test_flux_selection_reaches_cpu_job_without_loading_dreamshaper(self):
        panel=self.make_panel()
        panel.pipeline_pick.addItem("FLUX.2 Klein 4B Q4", "flux-klein-4b-q4")
        panel.pipeline_pick.setCurrentIndex(panel.pipeline_pick.count()-1)
        self.assertIn("flux-klein-4b-q4",panel.model_dir.text())
        self.assertEqual(panel.steps.value(),4)
        self.assertEqual(panel.guidance.value(),1.)
        with patch('ttv.image.flux_backend.is_flux_model',return_value=True):
            captured=self.capture_job(panel,ready=False)
        self.assertEqual(captured["settings"]["model_dir"],Path(panel.model_dir.text()))
        self.assertEqual(captured["settings"]["steps"],4)

    def capture_job(self, panel, mode="text", ready=True):
        """Run generate() with the dialogs stubbed and return the queued settings."""
        captured = {}

        def fake_start(job):
            captured["mode"] = getattr(job, "mode", "generate")
            captured["settings"] = dict(job.settings or {})
            captured["job"] = job

        class Stop(Exception):
            pass

        def stop_start(job):
            fake_start(job)
            raise Stop

        panel.start_job = stop_start
        panel.prompt.setPlainText("a lighthouse in fog")
        with patch('ttv.image.image_panel.image_ready', return_value=ready), \
             patch('ttv.image.image_panel.QFileDialog.getSaveFileName',
                   return_value=(str(Path(os.environ.get("TEMP", ".")) / "wiring-test.png"), "")):
            panel.mode.setCurrentIndex(max(0, panel.mode.findData(mode)))
            panel.mode_changed()
            try:
                panel.generate()
            except Stop:
                pass
        return captured

    def test_style_colour_shot_reach_the_prompt(self):
        panel = self.make_panel()
        panel.style_pick.setCurrentIndex(panel.style_pick.findData("Cinematic"))
        panel.mix_pick.setCurrentIndex(panel.mix_pick.findData("Watercolor"))
        panel.shot_pick.setCurrentIndex(panel.shot_pick.findData("low-angle"))
        panel.color_pick.setCurrentIndex(panel.color_pick.findData("neon"))
        panel.effect_pick.setCurrentIndex(panel.effect_pick.findData("bokeh"))
        captured = self.capture_job(panel)
        prompt = captured["settings"]["prompt"]
        self.assertTrue(prompt.startswith("a lighthouse in fog, low-angle shot"), prompt)
        self.assertIn("neon colour palette", prompt)
        self.assertIn("bokeh background", prompt)
        self.assertIn("cinematic photograph", prompt)
        self.assertIn("watercolour painting", prompt)

    def test_selected_pipeline_reaches_worker_and_metadata_is_off_by_default(self):
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp,patch.dict(os.environ,{"TTV_ENGINE_ROOT":temp}):
            folder=Path(temp)/"image-studio/models/selected-test"
            folder.mkdir(parents=True);(folder/"model_index.json").write_text('{}')
            panel=self.make_panel()
            panel.pipeline_pick.addItem("Selected test pipeline","custom:selected-test")
            panel.pipeline_pick.setCurrentIndex(panel.pipeline_pick.count()-1)
            captured=self.capture_job(panel)
            self.assertEqual(captured["settings"]["model_dir"],folder)
            self.assertFalse(captured["settings"]["save_metadata"])

    def test_shape_reaches_width_and_height(self):
        panel = self.make_panel()
        panel.shape_pick.setCurrentIndex(panel.shape_pick.findData("Portrait 512x768"))
        captured = self.capture_job(panel)
        self.assertEqual((captured["settings"]["width"], captured["settings"]["height"]), (512, 768))

    def test_landscape_and_square_shapes(self):
        panel = self.make_panel()
        for label, expected in (("Landscape 768x512", (768, 512)), ("Square 512x512", (512, 512))):
            panel.shape_pick.setCurrentIndex(panel.shape_pick.findData(label))
            captured = self.capture_job(panel)
            self.assertEqual((captured["settings"]["width"], captured["settings"]["height"]), expected)

    def test_unremember_mode_uses_the_gif_path_and_sane_defaults(self):
        panel = self.make_panel()
        panel.mode.setCurrentIndex(panel.mode.findData("unremember"))
        panel.mode_changed()
        self.assertGreaterEqual(panel.steps.value(), 10, "unremembering needs dense steps")
        self.assertLessEqual(panel.fps.value(), 4, "playback must be slow enough to read")
        self.assertIn("unremembering", panel.render.text().lower())

    def test_presets_apply_steps_fps_and_size(self):
        panel = self.make_panel()
        panel.apply_preset(384, 40, 3)
        self.assertEqual(panel.steps.value(), 40)
        self.assertEqual(panel.fps.value(), 3)
        self.assertEqual(panel.size.currentData(), 384)
        panel.apply_preset(256, 6)
        self.assertEqual(panel.steps.value(), 6)


if __name__ == "__main__":
    unittest.main()
