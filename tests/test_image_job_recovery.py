import unittest
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QWidget
from ttv.image.image_panel import ImageJob,ImageStudio


class ImageRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def test_cancellation_has_its_own_signal_and_does_not_report_failure_or_success(self):
        job=ImageJob({});outcomes=[]
        job.cancelled.connect(lambda:outcomes.append('cancelled'))
        job.failure.connect(lambda _:outcomes.append('failed'))
        job.success.connect(lambda _:outcomes.append('success'))
        with patch('ttv.image.image_panel.generate_image',side_effect=InterruptedError):job.run()
        self.assertEqual(outcomes,['cancelled'])

    def test_failure_and_cancel_do_not_turn_partial_progress_into_completion(self):
        owner=QWidget();pane=ImageStudio(owner);self.addCleanup(owner.close)
        pane.progress.setValue(34);pane.cancelled_job();pane.released()
        self.assertEqual(pane.progress.value(),34);self.assertTrue(pane.status.text().startswith('Cancelled'))
        pane.progress.setValue(100)
        with patch('ttv.image.image_panel.QMessageBox.warning'):pane.failed('example failure')
        pane.released();self.assertEqual(pane.progress.value(),99)
        self.assertEqual(pane.status.text(),'example failure')
