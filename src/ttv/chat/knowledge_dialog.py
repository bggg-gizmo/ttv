"""Native create/import/edit/enable/invoke workflow for shared local knowledge."""
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QListWidget,QLineEdit,
    QComboBox,QCheckBox,QPlainTextEdit,QPushButton,QFileDialog,QMessageBox)
from ttv.chat.local_knowledge import KnowledgeStore


class KnowledgeDialog(QDialog):
    invoked=Signal(str)
    def __init__(self,root,parent=None):
        super().__init__(parent);self.store=KnowledgeStore(root);self.current=None;self.items=[]
        self.setWindowTitle('Knowledge and skills');self.resize(760,600);layout=QVBoxLayout(self)
        note=QLabel('Persistent local retrieval and reusable instructions. This does not train or change model weights; it never grants tools or permissions.')
        note.setWordWrap(True);layout.addWidget(note)
        self.entries=QListWidget();self.entries.setMaximumHeight(150);self.entries.currentRowChanged.connect(self.load);layout.addWidget(self.entries)
        self.name=QLineEdit();self.name.setPlaceholderText('Name or skill name');layout.addWidget(self.name)
        row=QHBoxLayout();self.kind=QComboBox();self.kind.addItems(['knowledge','skill']);row.addWidget(self.kind)
        self.enabled=QCheckBox('Enabled for relevant chat and agent tasks');self.enabled.setChecked(True);row.addWidget(self.enabled);layout.addLayout(row)
        self.content=QPlainTextEdit();self.content.setPlaceholderText('Teach facts, a procedure, examples or complete skill instructions');layout.addWidget(self.content,1)
        row=QHBoxLayout();layout.addLayout(row)
        for label,action in [('New',self.new),('Save',self.save),('Import document / SKILL.md…',self.import_file),('Use in this task',self.invoke),('Delete',self.delete)]:
            button=QPushButton(label);button.clicked.connect(action);row.addWidget(button)
        self.status=QLabel('Ready');self.status.setWordWrap(True);layout.addWidget(self.status);self.refresh()
    def refresh(self):
        self.items=self.store.list();self.entries.blockSignals(True);self.entries.clear()
        for item in self.items:self.entries.addItem(item['name']+' · '+item['kind']+('' if item['enabled'] else ' · disabled'))
        self.entries.blockSignals(False)
    def load(self,index):
        if not 0<=index<len(self.items):return
        self.current=self.items[index];self.name.setText(self.current['name']);self.kind.setCurrentText(self.current['kind'])
        self.enabled.setChecked(self.current['enabled']);self.content.setPlainText(self.current['content'])
    def new(self):
        self.current=None;self.name.clear();self.content.clear();self.enabled.setChecked(True)
    def save(self):
        try:
            self.current=self.store.save(dict(self.current or {},name=self.name.text(),kind=self.kind.currentText(),enabled=self.enabled.isChecked(),content=self.content.toPlainText()))
            self.refresh();self.status.setText('Saved locally. Relevant content is retrieved on the next chat turn or agent task.');return True
        except Exception as error:self.status.setText(str(error));return False
    def import_file(self):
        path,_=QFileDialog.getOpenFileName(self,'Import knowledge or skill','','Documents (*.md *.txt *.pdf *.json *.py *.rs *.gd *.yaml *.yml)')
        if not path:return
        try:
            item=self.store.import_file(path,self.kind.currentText());self.refresh();self.load(next(i for i,x in enumerate(self.items) if x['id']==item['id']))
            self.status.setText('Imported and ready for relevant local retrieval.')
        except Exception as error:self.status.setText(str(error))
    def invoke(self):
        if self.save():self.invoked.emit('Use '+self.current['kind']+': '+self.current['name']+'\n');self.accept()
    def delete(self):
        if not self.current:return
        if QMessageBox.question(self,'Delete entry','Delete this saved knowledge/skill entry?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        self.store.path(self.current['id']).unlink();self.new();self.refresh()
