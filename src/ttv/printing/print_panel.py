"""Print Studio: turn a rendered image into something a printer can make.

Two honest outputs, both reachable from the app rather than only from a shell:

* **Lithophane** - thickness follows brightness, so the picture appears when held to
  a light. No model download, instant.
* **Depth relief** - thickness follows estimated depth, so the subject stands out of
  a plaque. Needs Depth Anything V2 Small, four seconds on CPU.

Both write STL into PRINT_OUT beside the program. A full 360-degree figurine
needs a separate image-to-mesh workflow; CPU feasibility remains an empirical
research requirement, and is not established by these relief functions.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QHBoxLayout,
                               QLabel, QMessageBox, QPushButton, QScrollArea, QSpinBox,
                               QVBoxLayout, QWidget)

import ttv.printing.print_studio as print_studio
from ttv.core.output_paths import default_target


class PrintJob(QThread):
    """Runs the geometry off the UI thread; depth inference is a few seconds."""

    done = Signal(dict)
    failed = Signal(str)

    def __init__(self, settings: dict):
        super().__init__()
        self.settings = settings

    def run(self):
        try:
            settings = dict(self.settings)
            mode = settings.pop("mode")
            if mode == "depth":
                result = print_studio.depth_relief(**settings)
            else:
                result = print_studio.lithophane(**settings)
            self.done.emit(result)
        except Exception as error:
            self.failed.emit(str(error))


class PrintStudio(QScrollArea):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.source: Path | None = None
        self.job: PrintJob | None = None
        from ttv.voice.ttv_core import read_settings
        self.settings = dict(read_settings())

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)

        heading = QLabel("PRINT STUDIO")
        heading.setStyleSheet("letter-spacing: 2px; color: #AE80EA; font-weight: 700;")
        layout.addWidget(heading)
        title = QLabel("Make it solid")
        title.setStyleSheet("font-size: 26px; font-weight: 800;")
        layout.addWidget(title)
        blurb = QLabel("Turn an image into a printable STL. A lithophane shows the picture when "
                       "held to the light; a depth relief makes the subject stand out of the plaque.")
        blurb.setWordWrap(True)
        layout.addWidget(blurb)

        self.mode = QComboBox()
        self.mode.addItem("Lithophane · shows the picture in light", "litho")
        self.mode.addItem("Depth relief · subject stands out (needs depth model)", "depth")
        layout.addWidget(QLabel("Shape of the print"))
        layout.addWidget(self.mode)
        self.detail=QComboBox()
        for value in (160,240,384,512,768):self.detail.addItem(f"{value}px · {'fast' if value<=240 else 'detailed' if value<=512 else 'maximum / slow'}",value)
        self.detail.setCurrentIndex(3)
        layout.addWidget(QLabel("Mesh detail (limited by the source image)"))
        layout.addWidget(self.detail)

        self.pick = QPushButton("Choose source image…")
        self.pick.clicked.connect(self.choose_source)
        layout.addWidget(self.pick)
        self.filename = QLabel("No image selected")
        self.filename.setWordWrap(True)
        layout.addWidget(self.filename)

        numbers = QHBoxLayout()
        self.width_mm = QDoubleSpinBox()
        self.width_mm.setRange(20, 300)
        self.width_mm.setValue(100)
        self.width_mm.setSuffix(" mm")
        self.min_mm = QDoubleSpinBox()
        self.min_mm.setRange(0.2, 5)
        self.min_mm.setSingleStep(0.1)
        self.min_mm.setValue(0.7)
        self.min_mm.setSuffix(" mm")
        self.max_mm = QDoubleSpinBox()
        self.max_mm.setRange(0.5, 10)
        self.max_mm.setSingleStep(0.1)
        self.max_mm.setValue(3.0)
        self.max_mm.setSuffix(" mm")
        for label, widget in (("Width", self.width_mm), ("Thin", self.min_mm), ("Thick", self.max_mm)):
            group = QVBoxLayout()
            group.addWidget(QLabel(label))
            group.addWidget(widget)
            numbers.addLayout(group)
        layout.addLayout(numbers)

        self.invert = QCheckBox("Invert (dark = thin)")
        layout.addWidget(self.invert)

        self.make = QPushButton("Create STL…")
        self.make.clicked.connect(self.create_stl)
        layout.addWidget(self.make)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        note = QLabel("Writes into PRINT_OUT beside the program. Every mesh is checked for open "
                      "edges before it is reported as saved.")
        note.setWordWrap(True)
        note.setStyleSheet("color: #A99EB7; font-size: 11px;")
        layout.addWidget(note)
        layout.addStretch()
        self.setWidget(content)

    def choose_source(self):
        name, _ = QFileDialog.getOpenFileName(self, "Choose an image to print",
                                              str(self.settings.get("output_root") or Path.home()),
                                              "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if name:
            self.source = Path(name)
            self.filename.setText(name)

    def create_stl(self):
        if self.source is None or not self.source.is_file():
            QMessageBox.information(self, "Choose an image", "Pick an image to turn into a print.")
            return
        mode = self.mode.currentData()
        stem = self.source.stem[:40] or "print"
        kind = "litho" if mode == "litho" else "depth"
        suggested = default_target("print", f"TTV-{kind}-{stem}.stl", self.settings.get("output_root"))
        name, _ = QFileDialog.getSaveFileName(self, "Save STL", str(suggested), "STL (*.stl)")
        if not name:
            return
        output = Path(name)
        if output.suffix.lower() != ".stl":
            output = output.with_suffix(".stl")
        if output.exists():
            if QMessageBox.question(self, "Overwrite?", f"{output.name} already exists. Replace it?",
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                    QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                return
            output.unlink()
        settings = {"image_path": self.source, "output": output,
                    "width_mm": self.width_mm.value(), "mode": mode}
        if mode == "depth":
            settings.update({"base_mm": self.min_mm.value(),
                             "depth_mm": max(0.5, self.max_mm.value() - self.min_mm.value()),
                             "samples":self.detail.currentData()})
        else:
            settings.update({"min_mm": self.min_mm.value(), "max_mm": self.max_mm.value(),
                             "invert": self.invert.isChecked(),"max_pixels":self.detail.currentData()})
        self.make.setEnabled(False)
        self.status.setText("Building geometry…")
        self.job = PrintJob(settings)
        self.job.done.connect(self.finished)
        self.job.failed.connect(self.failed)
        self.job.finished.connect(lambda: self.make.setEnabled(True))
        self.job.start()

    def finished(self, result):
        report = print_studio.mesh_stats(Path(result["output"]))
        state = "watertight" if report.watertight else f"{report.boundary_edges} open edges"
        self.status.setText(f"Saved {Path(result['output']).name} · {result['triangles']} triangles · "
                            f"{result['bytes'] // 1024} KB · {state}")

    def failed(self, message):
        self.status.setText(message)
        QMessageBox.warning(self, "Print failed", message)
