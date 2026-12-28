"""Native zoom/pan, source comparison and explicit still-image export."""
from pathlib import Path
import tempfile

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QImage, QImageReader, QPainter, QPixmap
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGraphicsView, QGraphicsScene, QSlider, QCheckBox, QComboBox, QSpinBox, QFileDialog, QMessageBox)


def export_image(source, target, *, quality=95, lossless=True):
    """Export a separate image without carrying prompts or private metadata."""
    from PIL import Image,ImageOps
    source,target=Path(source),Path(target)
    formats={'.png':'PNG','.jpg':'JPEG','.jpeg':'JPEG','.webp':'WEBP'}
    if target.suffix.lower() not in formats:raise ValueError('Choose PNG, JPEG or WebP')
    if source.resolve()==target.resolve() or target.exists():raise ValueError('Choose a new export filename; the original is preserved')
    if not 1<=int(quality)<=100:raise ValueError('Export quality must be 1–100')
    with Image.open(source) as opened:
        if opened.width*opened.height>60_000_000:raise ValueError('Image exceeds 60 million pixels')
        image=ImageOps.exif_transpose(opened).convert('RGBA')
    if formats[target.suffix.lower()]=='JPEG':
        background=Image.new('RGB',image.size,'white');background.paste(image,mask=image.getchannel('A'));image=background
    image.info.clear()
    options={'quality':int(quality)} if formats[target.suffix.lower()]!='PNG' else {}
    if formats[target.suffix.lower()]=='WEBP':options['lossless']=bool(lossless)
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix='ttv-export-',suffix='.partial',dir=target.parent,delete=False) as handle:
        temporary=Path(handle.name)
    try:
        image.save(temporary,format=formats[target.suffix.lower()],**options)
        if target.exists():raise FileExistsError('The export filename is already in use')
        temporary.rename(target)
    finally:temporary.unlink(missing_ok=True)
    return target


def read_image(path):
    reader=QImageReader(str(path));reader.setAutoTransform(True)
    dimensions=reader.size()
    if dimensions.width()*dimensions.height()>60_000_000:raise ValueError('Image exceeds 60 million pixels')
    image=reader.read()
    if image.isNull():raise ValueError('This image cannot be opened for inspection')
    return image


class ImageInspector(QDialog):
    def __init__(self, output, source=None, parent=None):
        super().__init__(parent);self.path=Path(output);self.image=read_image(output)
        self.before=read_image(source) if source and Path(source).is_file() else None
        self.setWindowTitle('Inspect / compare / export · '+self.path.name);self.resize(1050,760)
        layout=QVBoxLayout(self)
        details=QLabel(f'{self.path.name} · {self.image.width()} × {self.image.height()} px · {self.path.stat().st_size:,} bytes')
        details.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);layout.addWidget(details)
        self.scene=QGraphicsScene(self);self.item=self.scene.addPixmap(QPixmap.fromImage(self.image))
        self.view=QGraphicsView(self.scene);self.view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.view.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform);layout.addWidget(self.view,1)
        toolbar=QHBoxLayout()
        for title,handler in [('Fit',self.fit),('100%',self.actual_size),('−',lambda:self.zoom(.8)),('+',lambda:self.zoom(1.25))]:
            button=QPushButton(title);button.clicked.connect(handler);toolbar.addWidget(button)
        self.compare=QCheckBox('Compare source / result');self.compare.setEnabled(self.before is not None)
        self.compare.setToolTip('Source is fitted and centered without cropping; the original file stays unchanged.')
        toolbar.addWidget(self.compare)
        self.wipe=QSlider(Qt.Orientation.Horizontal);self.wipe.setRange(0,100);self.wipe.setValue(50);self.wipe.setEnabled(False)
        toolbar.addWidget(self.wipe,1)
        self.compare.toggled.connect(self.wipe.setEnabled);self.compare.toggled.connect(self.redraw);self.wipe.valueChanged.connect(self.redraw)
        layout.addLayout(toolbar)
        exports=QHBoxLayout();exports.addWidget(QLabel('Export format'))
        self.format=QComboBox();self.format.addItems(['PNG','JPEG','WebP']);exports.addWidget(self.format)
        self.quality=QSpinBox();self.quality.setRange(1,100);self.quality.setValue(95);self.quality.setPrefix('Quality ');exports.addWidget(self.quality)
        self.lossless=QCheckBox('Lossless WebP');self.lossless.setChecked(True);exports.addWidget(self.lossless)
        self.format.currentTextChanged.connect(self.export_controls);self.lossless.toggled.connect(self.export_controls)
        self.export_controls()
        button=QPushButton('Export a copy…');button.clicked.connect(self.export);exports.addWidget(button)
        close=QPushButton('Close');close.clicked.connect(self.close);exports.addWidget(close);layout.addLayout(exports)
        self._initial_fit=False

    def export_controls(self,*_):
        self.lossless.setEnabled(self.format.currentText()=='WebP')
        self.quality.setEnabled(self.format.currentText()=='JPEG' or (self.format.currentText()=='WebP' and not self.lossless.isChecked()))

    def showEvent(self,event):
        super().showEvent(event)
        if not self._initial_fit:self.fit();self._initial_fit=True

    def fit(self):self.view.fitInView(self.item,Qt.AspectRatioMode.KeepAspectRatio)
    def actual_size(self):self.view.resetTransform()
    def zoom(self,factor):
        scale=self.view.transform().m11()*factor
        if .02<=scale<=32:self.view.scale(factor,factor)

    def redraw(self,*_):
        result=self.image.copy()
        if self.compare.isChecked() and self.before is not None:
            source=self.before.scaled(self.image.size(),Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
            painter=QPainter(result);painter.setClipRect(QRectF(0,0,result.width()*self.wipe.value()/100,result.height()))
            painter.drawImage((result.width()-source.width())//2,(result.height()-source.height())//2,source);painter.end()
        self.item.setPixmap(QPixmap.fromImage(result));self.scene.setSceneRect(self.item.boundingRect())

    def export(self):
        extension={'PNG':'.png','JPEG':'.jpg','WebP':'.webp'}[self.format.currentText()]
        filename,_=QFileDialog.getSaveFileName(self,'Export image copy',str(self.path.with_name(self.path.stem+'-export'+extension)),f'{self.format.currentText()} (*{extension})')
        if not filename:return
        try:
            target=Path(filename)
            if not target.suffix:target=target.with_suffix(extension)
            export_image(self.path,target,quality=self.quality.value(),lossless=self.lossless.isChecked())
            QMessageBox.information(self,'Export saved','Saved '+str(target))
        except Exception as error:QMessageBox.warning(self,'Export failed',str(error))
