"""Small native guidance widgets; examples never enter the prompt document."""
from PySide6.QtWidgets import QTextEdit
from PySide6.QtGui import QColor,QPainter,QTextCursor
from PySide6.QtCore import QRectF,Qt

EDIT_EXAMPLES={
 'describe':('Describe an edit','Put the person on a sunny beach. Keep their face, pose and clothing recognizable.'),
 'background':('Change the background','Replace the background with a sunny beach. Keep the subject, face, clothing and pose unchanged.'),
 'outfit':('Change clothing / accessories','Replace the shirt with a colorful Hawaiian shirt and add a straw hat properly worn on top of the head. Keep the face and scene unchanged.'),
 'region':('Fix a selected area','Correct the hat inside the painted area so it sits naturally on top of the head. Keep the rest of the image unchanged.'),
 'fullbody':('Pull camera back / full body','Use the reference for identity, not close-up framing. Show the person from head to feet with normal proportions, standing beside a surfboard. Keep the face and beach recognizable.'),
}


class ProgressivePrompt(QTextEdit):
    def __init__(self,parent=None):
        super().__init__(parent);self._example='';self.setAcceptRichText(False)
        self.textChanged.connect(self.viewport().update)
    def set_example(self,text):
        self._example=str(text);self.viewport().update()
    def example(self):return self._example
    def ghost_fraction(self):
        return max(0.,1.-len(self.toPlainText())/max(1,len(self._example))) if self._example else 0.
    def paintEvent(self,event):
        super().paintEvent(event)
        fraction=self.ghost_fraction()
        if fraction<=0:return
        cursor=QTextCursor(self.document());cursor.movePosition(QTextCursor.MoveOperation.End)
        rect=self.cursorRect(cursor)
        top=4 if not self.toPlainText() else rect.bottom()+5
        if top>=self.viewport().height():return
        painter=QPainter(self.viewport());font=self.font();font.setItalic(True);painter.setFont(font)
        color=QColor(160,146,180);color.setAlpha(round(145*fraction));painter.setPen(color)
        painter.drawText(QRectF(5,top,max(1,self.viewport().width()-10),max(1,self.viewport().height()-top)),
            Qt.AlignmentFlag.AlignTop.value|Qt.TextFlag.TextWordWrap.value,
            'Example (guidance only): '+self._example)
        painter.end()
