"""Additional LoRAs; the original primary-adapter controls remain intact."""
from pathlib import Path
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QDoubleSpinBox, QPushButton, QFileDialog


class AdapterStack(QWidget):
    changed = Signal()

    def __init__(self, installed, parent=None):
        super().__init__(parent)
        self.installed = installed
        self.rows = []
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.add_button = QPushButton('Add another LoRA')
        self.add_button.setToolTip('Up to four adapters including the primary adapter. Each uses its own weight.')
        self.add_button.clicked.connect(lambda: self.add_row())
        self.layout.addWidget(self.add_button)

    def add_row(self, entry=None):
        if len(self.rows) >= 3:
            return
        entry = entry or {}
        row = QWidget(self)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        pick = QComboBox()
        pick.setMinimumWidth(0)
        pick.addItem('Select adapter…', '')
        for path in self.installed():
            pick.addItem(path.stem, str(path))
        file = entry.get('file', '')
        index = pick.findData(file)
        if file and index < 0:
            pick.addItem(Path(file).stem, file)
            index = pick.count()-1
        pick.setCurrentIndex(max(0, index))
        weight = QDoubleSpinBox()
        weight.setRange(0, 2)
        weight.setSingleStep(.1)
        weight.setValue(entry.get('scale', 1.))
        weight.setPrefix('× ')
        browse = QPushButton('…')
        browse.setMaximumWidth(28)
        browse.setToolTip('Choose local LoRA')
        remove = QPushButton('×')
        remove.setMaximumWidth(28)
        remove.setToolTip('Remove this additional adapter')
        layout.addWidget(pick, 1)
        layout.addWidget(weight)
        layout.addWidget(browse)
        layout.addWidget(remove)
        record = (row, pick, weight)
        self.rows.append(record)
        def choose():
            file, _ = QFileDialog.getOpenFileName(self, 'Choose SD 1.5 LoRA', '', 'LoRA (*.safetensors)')
            if file:
                found = pick.findData(file)
                if found < 0:
                    pick.addItem(Path(file).stem, file)
                    found = pick.count()-1
                pick.setCurrentIndex(found)
        def drop():
            self.rows.remove(record)
            self.layout.removeWidget(row)
            row.deleteLater()
            self.add_button.setEnabled(True)
            self.changed.emit()
        browse.clicked.connect(choose)
        remove.clicked.connect(drop)
        pick.currentIndexChanged.connect(lambda *_: self.changed.emit())
        weight.valueChanged.connect(lambda *_: self.changed.emit())
        self.layout.insertWidget(self.layout.count()-1, row)
        self.add_button.setEnabled(len(self.rows) < 3)
        self.changed.emit()

    def entries(self):
        entries = []
        for _, pick, weight in self.rows:
            if not pick.currentData():
                raise ValueError('Select a LoRA for each additional adapter row, or remove the empty row')
            entries.append(dict(file=pick.currentData(), scale=weight.value()))
        return entries

    def draft_entries(self):
        return [dict(file=pick.currentData(), scale=weight.value()) for _, pick, weight in self.rows]
