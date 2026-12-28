"""Collapsible sections in one continuously scrolling sidebar; no resize panes."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QToolButton,QSizePolicy


class SectionDeck(QWidget):
    def __init__(self,owner,tab_name,parent=None):
        super().__init__(parent)
        self.owner=owner;self.tab_name=tab_name;self.sections={}
        self.flow=QVBoxLayout(self);self.flow.setContentsMargins(0,0,0,0);self.flow.setSpacing(8)
        self.flow.setAlignment(Qt.AlignmentFlag.AlignTop)

    def add_section(self,label,expanded=True):
        section=QWidget();outer=QVBoxLayout(section);outer.setContentsMargins(0,0,0,0);outer.setSpacing(3)
        toggle=QToolButton();toggle.setText(label);toggle.setCheckable(True)
        toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        toggle.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        checked=self.owner.config.get('sidebar_sections',{}).get(self.tab_name+'/'+label,expanded)
        toggle.setChecked(checked)
        content=QWidget();inner=QVBoxLayout(content);inner.setContentsMargins(2,3,5,5);inner.setSpacing(6)
        outer.addWidget(toggle);outer.addWidget(content);self.flow.addWidget(section)
        self.sections[label]=(section,toggle,content,inner)
        def change(value):
            content.setVisible(value)
            toggle.setArrowType(Qt.ArrowType.DownArrow if value else Qt.ArrowType.RightArrow)
            self.owner.persist_sidebar_section(self.tab_name+'/'+label,value)
        toggle.toggled.connect(change)
        content.setVisible(checked)
        toggle.setArrowType(Qt.ArrowType.DownArrow if checked else Qt.ArrowType.RightArrow)
        return inner
