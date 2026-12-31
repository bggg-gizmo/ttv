import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace

class TrainingPanelTests(unittest.TestCase):
    def test_native_training_workflow_has_real_dataset_and_configuration(self):
        from PySide6.QtWidgets import QApplication,QWidget
        from ttv.training.training_panel import TrainingPane
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            owner=QWidget();owner.local_studio=SimpleNamespace(root=Path(folder))
            pane=TrainingPane(owner);source=Path(folder)/'data.jsonl';source.write_text('{"text":"Real local training data."}\n')
            item=pane.store.import_file(source);pane.refresh()
            self.assertEqual(pane.datasets.currentData(),item['id']);self.assertIn('Real local',pane.preview_text.toPlainText())
            self.assertEqual(pane.device.currentText(),'cpu');self.assertEqual(pane.rank.value(),4)
            self.assertTrue(pane.start_button.isEnabled());pane.timer.stop();pane.close();owner.close()
