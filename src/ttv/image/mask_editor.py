"""Local paint/erase mask editor; red marks pixels selected for generation."""
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import QColor, QImage, QImageReader, QPainter, QPen
from PySide6.QtWidgets import (QWidget, QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                              QSpinBox, QCheckBox, QPushButton, QDialogButtonBox)


class MaskCanvas(QWidget):
    changed = Signal()

    def __init__(self, source, mask=None, parent=None):
        super().__init__(parent)
        reader=QImageReader(str(source));reader.setAutoTransform(True)
        dimensions=reader.size()
        if dimensions.width()*dimensions.height()>60_000_000:
            raise ValueError('Source image exceeds 60 million pixels')
        self.source=reader.read()
        if self.source.isNull():raise ValueError('The source image could not be opened')
        if max(self.source.width(),self.source.height())>2048:
            self.source=self.source.scaled(2048,2048,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
        self.mask=QImage(self.source.size(),QImage.Format.Format_ARGB32);self.mask.fill(Qt.GlobalColor.black)
        if mask:
            reader=QImageReader(str(mask));reader.setAutoTransform(True)
            if reader.size().width()*reader.size().height()>60_000_000:raise ValueError('Mask exceeds 60 million pixels')
            image=reader.read()
            if not image.isNull():self.mask=image.scaled(self.source.size()).convertToFormat(QImage.Format.Format_ARGB32)
        self.brush=32;self.erase=False;self.last=None;self.undo_stack=[]
        self.setMinimumSize(240,240);self.setMouseTracking(True)

    def image_rect(self):
        size=self.source.size().scaled(self.size(),Qt.AspectRatioMode.KeepAspectRatio)
        return QRectF((self.width()-size.width())/2,(self.height()-size.height())/2,size.width(),size.height())

    def image_point(self, position):
        rect=self.image_rect()
        if not rect.contains(position):return None
        return QPointF((position.x()-rect.x())*self.mask.width()/rect.width(),
                       (position.y()-rect.y())*self.mask.height()/rect.height())

    def checkpoint(self):
        # Bounded history: at most eight 2048-pixel masks.
        self.undo_stack.append(self.mask.copy());self.undo_stack=self.undo_stack[-8:]

    def stroke(self, start, end, erase=False):
        painter=QPainter(self.mask)
        painter.setPen(QPen(QColor('black' if erase else 'white'),self.brush,
                            Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
        if start==end:painter.drawPoint(end)
        else:painter.drawLine(start,end)
        painter.end();self.update();self.changed.emit()

    def mousePressEvent(self,event):
        if event.button() not in (Qt.MouseButton.LeftButton,Qt.MouseButton.RightButton):return
        point=self.image_point(event.position())
        if point is not None:
            self.checkpoint();self.last=point
            self.stroke(point,point,self.erase or event.button()==Qt.MouseButton.RightButton)

    def mouseMoveEvent(self,event):
        point=self.image_point(event.position())
        if self.last is not None and point is not None and event.buttons():
            self.stroke(self.last,point,self.erase or bool(event.buttons()&Qt.MouseButton.RightButton));self.last=point

    def mouseReleaseEvent(self,event):self.last=None

    def paintEvent(self,event):
        painter=QPainter(self);painter.fillRect(self.rect(),QColor('#151a22'))
        rect=self.image_rect();painter.drawImage(rect,self.source)
        overlay=QImage(self.mask.size(),QImage.Format.Format_ARGB32);overlay.fill(QColor('#ff4141'))
        overlay.setAlphaChannel(self.mask.convertToFormat(QImage.Format.Format_Grayscale8))
        painter.setOpacity(.4);painter.drawImage(rect,overlay);painter.end()

    def clear(self):self.checkpoint();self.mask.fill(Qt.GlobalColor.black);self.update();self.changed.emit()
    def select_all(self):self.checkpoint();self.mask.fill(Qt.GlobalColor.white);self.update();self.changed.emit()
    def invert(self):self.checkpoint();self.mask.invertPixels();self.update();self.changed.emit()
    def undo(self):
        if self.undo_stack:self.mask=self.undo_stack.pop();self.update();self.changed.emit()

    def save_mask(self,path):
        if not self.mask.convertToFormat(QImage.Format.Format_Grayscale8).save(str(path),'PNG'):
            raise OSError('Could not save the edit mask')


class MaskEditor(QDialog):
    def __init__(self,source,mask=None,parent=None):
        super().__init__(parent);self.setWindowTitle('Paint edit mask');self.resize(850,700)
        layout=QVBoxLayout(self)
        note=QLabel('Paint red to regenerate. Unpainted pixels stay protected. Right-drag erases. Feathering is set in the studio.')
        note.setWordWrap(True);layout.addWidget(note)
        self.canvas=MaskCanvas(source,mask,self);layout.addWidget(self.canvas,1)
        tools=QHBoxLayout();tools.addWidget(QLabel('Brush width'))
        brush=QSpinBox();brush.setRange(1,256);brush.setValue(self.canvas.brush)
        brush.valueChanged.connect(lambda value:setattr(self.canvas,'brush',value));tools.addWidget(brush)
        erase=QCheckBox('Erase');erase.toggled.connect(lambda value:setattr(self.canvas,'erase',value));tools.addWidget(erase)
        for title,handler in [('Undo',self.canvas.undo),('Clear',self.canvas.clear),('Select all',self.canvas.select_all),('Invert',self.canvas.invert)]:
            button=QPushButton(title);button.clicked.connect(handler);tools.addWidget(button)
        layout.addLayout(tools)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);layout.addWidget(buttons)
