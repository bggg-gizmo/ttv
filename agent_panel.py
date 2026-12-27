"""Native local Agent Studio. Workspace permissions start disabled."""
import threading
import json
from pathlib import Path
from PySide6.QtCore import Signal
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QComboBox,QLineEdit,QPlainTextEdit,QCheckBox,QFileDialog,QMessageBox,QLabel,QHBoxLayout
from native_studios import NativePane,button
from local_agents import AgentLibrary,WorkspaceBroker


class AgentPane(NativePane):
    approval_requested=Signal(object)
    def __init__(self,owner):
        super().__init__(owner,'Agent Studio','Local file agents · select a workspace and grant only the file operations you want.')
        self.library=AgentLibrary(self.service.root/'agents');self.agent=None;self.broker=None
        self.saved=QComboBox();self.body.addWidget(self.saved);self.saved.activated.connect(self.load_agent)
        management=QHBoxLayout();self.body.addLayout(management)
        button('New agent',self.new_agent,management)
        self.name=QLineEdit('Local assistant');self.body.addWidget(self.name)
        self.models=QComboBox();self.body.addWidget(self.models);self.refresh_models()
        self.instructions=QPlainTextEdit('Complete the task accurately using the permitted file tools.');self.instructions.setMaximumHeight(110);self.body.addWidget(self.instructions)
        self.workspace=QLineEdit();self.workspace.setReadOnly(True);self.body.addWidget(self.workspace)
        self.workspace_button=button('Choose approved workspace…',self.choose_workspace,self.body)
        self.mode=QComboBox();self.mode.addItem('Ask before each tool','ask');self.mode.addItem('Task · this run only','task');self.mode.addItem('Scoped YOLO · selected workspace/tools','yolo');self.body.addWidget(self.mode)
        self.read=QCheckBox('Read/list workspace files');self.write=QCheckBox('Create workspace files');self.edit=QCheckBox('Edit existing workspace files')
        for field in (self.read,self.write,self.edit):self.body.addWidget(field)
        button('Save agent',self.save_agent,management)
        button('Clone agent',self.clone_agent,management)
        button('Export agent…',self.export_agent,management)
        instruction_actions=QHBoxLayout();self.body.addLayout(instruction_actions)
        button('Inspect task history',self.inspect_history,instruction_actions)
        button('Edit agent.md',lambda:self.open_instructions('agent.md'),instruction_actions)
        button('Edit soul.md',lambda:self.open_instructions('soul.md'),instruction_actions)
        self.body.addWidget(QLabel('Task · file tools only in this first implementation; shell, browser and desktop tools are not yet available.'))
        self.task_text=QPlainTextEdit();self.task_text.setMaximumHeight(110);self.task_text.setPlaceholderText('Example: create a complete index.html website in this workspace.');self.body.addWidget(self.task_text)
        self.expected_path=QLineEdit();self.expected_path.setPlaceholderText('Optional independent check: relative output filename');self.body.addWidget(self.expected_path)
        self.expected_text=QLineEdit();self.expected_text.setPlaceholderText('Required text in that file (optional)');self.body.addWidget(self.expected_text)
        self.run_button=button('Run approved task',self.run_agent,self.body)
        self.run_button.setObjectName('primary')
        self.body.removeWidget(self.run_button);self.layout().insertWidget(1,self.run_button)
        self.revoke_button=button('Revoke active permissions',self.revoke,self.body)
        button('Open approved workspace',self.open_workspace,self.body)
        self.result=QPlainTextEdit();self.result.setReadOnly(True);self.body.addWidget(self.result)
        self.approval_requested.connect(self.confirm_tool);self.refresh_saved()

    def refresh_models(self):
        previous=self.models.currentData();self.models.clear()
        for model in self.service.catalogue()['models']:
            if model['kind']=='chat' and model['installed']:self.models.addItem(model['name'],model['id'])
        index=self.models.findData(previous)
        if index>=0:self.models.setCurrentIndex(index)
    def refresh_saved(self):
        selected=self.agent.get('id') if self.agent else self.saved.currentData()
        self.saved.clear()
        for agent in self.library.list():self.saved.addItem(agent.get('name','Agent'),agent['id'])
        index=self.saved.findData(selected)
        if index>=0:self.saved.setCurrentIndex(index)
    def open_workspace(self):
        folder=Path(self.workspace.text())
        if self.workspace.text() and folder.is_dir():QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder.resolve())))
    def new_agent(self):
        if self.active:return
        self.agent=None;self.name.setText('Local assistant');self.workspace.clear()
        for field in (self.read,self.write,self.edit):field.setChecked(False)
    def choose_workspace(self):
        if self.active:return
        folder=QFileDialog.getExistingDirectory(self,'Choose the workspace this agent may access')
        if folder:self.workspace.setText(folder)
    def save_agent(self):
        value=dict(self.agent or {},name=self.name.text(),model=self.models.currentData(),instructions=self.instructions.toPlainText(),workspace=self.workspace.text(),mode=self.mode.currentData())
        self.agent=self.library.save(value);self.refresh_saved();self.status.setText('Agent saved. File permissions must be granted explicitly for each application session.')
    def load_agent(self,*_):
        if self.active:return
        identifier=self.saved.currentData()
        if not identifier:return
        self.agent=next(a for a in self.library.list() if a['id']==identifier)
        self.name.setText(self.agent.get('name','Agent'));self.instructions.setPlainText(self.agent.get('instructions',''))
        self.workspace.setText(self.agent.get('workspace',''));self.models.setCurrentIndex(self.models.findData(self.agent.get('model')))
        self.mode.setCurrentIndex(self.mode.findData(self.agent.get('mode','ask')))
        for field in (self.read,self.write,self.edit):field.setChecked(False)
    def clone_agent(self):
        if self.active:return
        self.save_agent();self.agent=self.library.clone(self.agent);self.name.setText(self.agent['name']);self.refresh_saved()
    def open_instructions(self,name):
        if self.active:return
        self.save_agent();path=self.library.instruction_paths(self.agent['id'])[name]
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.resolve())))
    def export_agent(self):
        if self.active:return
        self.save_agent()
        target,_=QFileDialog.getSaveFileName(self,'Export agent definition','agent.json','JSON (*.json)')
        if target:Path(target).write_text(json.dumps(self.agent,indent=2),encoding='utf-8')
    def inspect_history(self):
        if not self.agent:return
        records=[]
        for path in sorted((self.library.root/'tasks').glob('*.json')):
            record=json.loads(path.read_text(encoding='utf-8'))
            if record.get('agent')==self.agent['id']:records.append(record)
        self.result.setPlainText(json.dumps(records,indent=2,ensure_ascii=False))
    def confirm_tool(self,proposal):
        name,args,decision,event=proposal
        if self.broker and not self.broker.revoked:
            decision['approved']=QMessageBox.question(self,'Agent tool permission',f'{name}\nWorkspace path: {args.get("path",".")}\nAllow this operation?',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes
        event.set()
    def run_agent(self):
        if self.active:return
        try:
            if not self.models.currentData():raise ValueError('Install and select a local chat model first')
            if not self.workspace.text():raise ValueError('Choose an approved workspace')
            self.save_agent();agent=dict(self.agent);task=self.task_text.toPlainText()
            expectations=[dict(path=self.expected_path.text(),contains=self.expected_text.text())] if self.expected_path.text().strip() else []
            capabilities=[name for name,field in (('read',self.read),('write',self.write),('edit',self.edit)) if field.isChecked()]
            if self.edit.isChecked() and not self.write.isChecked():raise ValueError('Enable file creation/writing before existing-file editing')
            self.broker=WorkspaceBroker(self.workspace.text(),capabilities,protected=[self.service.root])
            broker=self.broker
            def action(progress,cancelled):
                def approve(name,args):
                    event=threading.Event();decision={'approved':False}
                    self.approval_requested.emit((name,args,decision,event))
                    for _ in range(600):
                        if event.wait(.1):return decision['approved']
                        if cancelled() or broker.revoked:return False
                    return False
                return self.library.run(agent,task,broker,progress,cancelled,approve,expectations=expectations)
            self.run_local(action,lambda result:self.result.setPlainText(json.dumps(result,indent=2,ensure_ascii=False)))
        except Exception as error:self.error(str(error))
    def revoke(self):
        if self.broker:self.broker.revoke()
        for field in (self.read,self.write,self.edit):field.setChecked(False)
        self.status.setText('All active agent file permissions revoked')
    def cancel(self):
        self.revoke();super().cancel()
