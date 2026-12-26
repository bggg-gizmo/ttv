"""Keep page scrolling from silently changing model and setting selections."""
from PySide6.QtCore import QObject,QEvent
from PySide6.QtWidgets import QApplication,QComboBox,QAbstractSpinBox,QAbstractScrollArea

class WheelGuard(QObject):
    def eventFilter(self,obj,event):
        if event.type()!=QEvent.Type.Wheel or not isinstance(obj,(QComboBox,QAbstractSpinBox)):
            return False
        parent=obj.parentWidget()
        while parent and not isinstance(parent,QAbstractScrollArea):parent=parent.parentWidget()
        if parent:
            QApplication.sendEvent(parent.viewport(),event)
        return True
