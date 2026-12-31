import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import ttv.media.video_backend as video_backend
class TemporalVideoTests(unittest.TestCase):
    def test_cpu_temporal_request_validation_preserves_requested_settings(self):
        options=video_backend.validate(dict(prompt='boat moves',width=256,height=256,frames=8,fps=4,seed=9))
        self.assertEqual((options['frames'],options['seed']),(8,9))
        for change in ({'prompt':''},{'width':257},{'frames':64},{'width':512,'height':512,'frames':16}):
            with self.assertRaises(ValueError):video_backend.validate(dict(options,**change))
    def test_native_video_workflow_has_independent_tab_and_opt_in_metadata(self):
        from PySide6.QtWidgets import QApplication,QWidget
        from ttv.media.video_panel import VideoPane
        from ttv.ui.native_studios import TAB_NAMES
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as directory:
            owner=QWidget();owner.local_studio=SimpleNamespace(root=Path(directory))
            with patch('ttv.models.studio_models.catalogue',return_value=[]),patch('ttv.media.video_backend.installed',return_value=False):pane=VideoPane(owner)
            self.assertIn('Text to Video',TAB_NAMES);self.assertFalse(pane.save_prompt.isChecked());self.assertFalse(pane.active)
            pane.timer.stop();pane.close();owner.close()
