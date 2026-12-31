"""Print Studio must produce a real file from a real image, not just open.

The geometry has its own tests; this drives the panel exactly as a user would -
choose image, choose lithophane, save - with only the file dialogs stubbed out, and
then reads the STL back to confirm it is a closed solid.
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    from PySide6.QtWidgets import QApplication
except Exception:  # pragma: no cover
    QApplication = None

import ttv.printing.print_studio as print_studio


def make_image(path: Path, size: int = 64) -> Path:
    from PIL import Image
    image = Image.new("RGB", (size, size))
    pixels = [(x * 4 % 256, y * 4 % 256, ((x + y) * 2) % 256)
              for y in range(size) for x in range(size)]
    image.putdata(pixels)
    image.save(path)
    return path


@unittest.skipIf(QApplication is None, "PySide6 is not available")
class PrintPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _wait(self, panel, timeout=120.0):
        """Wait for the job to finish, not merely for a thread to exist.

        The first version tested isRunning() immediately after start(), which can be
        False before the thread begins - the assertions then ran against the
        "Building geometry..." placeholder instead of the result.
        """
        started = time.monotonic()
        time.sleep(0.2)
        while True:
            self.app.processEvents()
            job = panel.job
            running = bool(job is not None and job.isRunning())
            settled = panel.status.text() != "Building geometry…"
            if not running and settled:
                return
            if time.monotonic() - started > timeout:
                self.fail(f"print job did not finish (status: {panel.status.text()!r})")
            time.sleep(0.05)

    def test_lithophane_tab_writes_a_watertight_stl(self):
        from ttv.printing.print_panel import PrintStudio
        with tempfile.TemporaryDirectory() as temp:
            source = make_image(Path(temp) / "src.png")
            output = Path(temp) / "out" / "print.stl"
            output.parent.mkdir()
            panel = PrintStudio()
            panel.source = source
            panel.mode.setCurrentIndex(0)  # lithophane
            panel.width_mm.setValue(40)
            with mock.patch('ttv.printing.print_panel.default_target', return_value=output), \
                 mock.patch('ttv.printing.print_panel.QFileDialog.getSaveFileName',
                            return_value=(str(output), "")), \
                 mock.patch.object(panel, "failed", wraps=panel.failed) as failed:
                panel.create_stl()
                self._wait(panel)
            self.assertFalse(failed.called, "panel reported failure")
            self.assertTrue(output.is_file(), "no STL written")
            report = print_studio.mesh_stats(output)
            self.assertTrue(report.watertight, f"{report.boundary_edges} open edges")
            self.assertIn("watertight", panel.status.text())

    def test_depth_mode_explains_a_missing_model(self):
        from ttv.printing.print_panel import PrintStudio
        with tempfile.TemporaryDirectory() as temp:
            source = make_image(Path(temp) / "src.png")
            output = Path(temp) / "print.stl"
            panel = PrintStudio()
            panel.source = source
            panel.mode.setCurrentIndex(1)  # depth
            with mock.patch('ttv.printing.print_panel.default_target', return_value=output), \
                 mock.patch('ttv.printing.print_panel.QFileDialog.getSaveFileName',
                            return_value=(str(output), "")), \
                 mock.patch.object(print_studio, "_depth_model", return_value=None), \
                 mock.patch('ttv.printing.print_panel.QMessageBox.warning') as warning:
                panel.create_stl()
                self._wait(panel)
            self.assertTrue(warning.called or "depth" in panel.status.text().lower())

    def test_no_source_image_is_refused_politely(self):
        from ttv.printing.print_panel import PrintStudio
        panel = PrintStudio()
        with mock.patch('ttv.printing.print_panel.QMessageBox.information') as info:
            panel.create_stl()
        self.assertTrue(info.called)


if __name__ == "__main__":
    unittest.main()
