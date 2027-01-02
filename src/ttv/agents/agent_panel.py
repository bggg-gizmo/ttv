"""Native local Agent Studio. Workspace permissions start disabled."""
import threading
import json
from pathlib import Path
from PySide6.QtCore import Signal
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QComboBox,QLineEdit,QPlainTextEdit,QCheckBox,QFileDialog,QMessageBox,QLabel,QHBoxLayout,QGroupBox,QVBoxLayout,QFormLayout,QApplication
from ttv.ui.native_studios import NativePane,button,spin,apply_model_recommendation
from ttv.agents.local_agents import AgentLibrary,WorkspaceBroker,AgentControl


class AgentPane(NativePane):
    approval_requested=Signal(object)
    reasoning_received=Signal(str)
    def __init__(self,owner):
        super().__init__(owner,'Agent Studio','Select a workspace, choose a model and grant the tools for your task. You can steer, pause or revoke access while it works.')
        self.library=AgentLibrary(self.service.root/'agents');self.agent=None;self.broker=None;self.control=None;self.resume_task_id=None
        self.saved=QComboBox();self.body.addWidget(self.saved);self.saved.activated.connect(self.load_agent)
        management=QHBoxLayout();self.body.addLayout(management)
        button('New agent',self.new_agent,management)
        self.name=QLineEdit('Local assistant');self.body.addWidget(self.name)
        self.models=QComboBox();self.body.addWidget(self.models);self.refresh_models()
        self.instructions=QPlainTextEdit('Complete the task accurately using the permitted file tools.');self.instructions.setMaximumHeight(110);self.body.addWidget(self.instructions)
        self.workspace=QLineEdit();self.workspace.setReadOnly(True);self.body.addWidget(self.workspace)
        self.workspace_button=button('Choose approved workspace…',self.choose_workspace,self.body)
        self.mode=QComboBox();self.mode.addItem('Ask before each tool','ask');self.mode.addItem('Task · this run only','task');self.mode.addItem('YOLO · explicitly granted tools','yolo');self.body.addWidget(self.mode)
        self.read=QCheckBox('Read/list workspace files');self.write=QCheckBox('Create workspace files');self.edit=QCheckBox('Edit existing workspace files')
        self.execute=QCheckBox('Run commands (account access)')
        self.browser=QCheckBox('Use isolated managed browser (network access)')
        self.browser.setToolTip('Separate explicit grant for navigation, reading, clicking and form filling in a new browser session. Existing browser profiles are not opened.')
        self.execute.setToolTip('Off by default. This separate grant allows programs, compilers, tests and Git as your Windows account. Workspace file grants do not sandbox commands. Ask/Task/Scoped YOLO still apply.')
        for field in (self.read,self.write,self.edit,self.execute,self.browser):self.body.addWidget(field)
        self.browser_install=button('Install portable browser runtime',self.install_browser,self.body)
        self.command_scope_note=QLabel('Command grants include account-level file and network access. The working directory is not a sandbox.')
        self.command_scope_note.setWordWrap(True);self.body.addWidget(self.command_scope_note)
        button('Save agent',self.save_agent,management)
        button('Clone agent',self.clone_agent,management)
        button('Export agent…',self.export_agent,management)
        instruction_actions=QHBoxLayout();self.body.addLayout(instruction_actions)
        button('Inspect task history',self.inspect_history,instruction_actions)
        button('Resume interrupted task',self.resume_last_task,instruction_actions)
        button('Edit agent.md',lambda:self.open_instructions('agent.md'),instruction_actions)
        button('Edit soul.md',lambda:self.open_instructions('soul.md'),instruction_actions)
        self.knowledge_button=button('Knowledge / skills…',self.open_knowledge,self.body)
        self.inference_settings=QGroupBox('Task limits and inference');settings=QFormLayout(self.inference_settings)
        self.rounds=spin(1,200,24);self.task_minutes=spin(1,240,60);self.context_tokens=spin(1024,16384,8192);self.reply_tokens=spin(32,4096,2048)
        self.models.activated.connect(lambda _:apply_model_recommendation(self.models.currentData(),self.context_tokens,self.reply_tokens,self.status))
        self.notify=QCheckBox('Notify when task stops');self.notify.setChecked(True)
        for label,field in [('Maximum rounds',self.rounds),('Maximum minutes',self.task_minutes),('Context tokens',self.context_tokens),('Reply tokens',self.reply_tokens)]:settings.addRow(label,field)
        settings.addRow(self.notify);self.body.addWidget(self.inference_settings)
        self.body.addWidget(QLabel('File tools use the approved workspace. Browser tools use a new isolated session. Commands run with your Windows account permissions.'))
        self.task_text=QPlainTextEdit();self.task_text.setMaximumHeight(110);self.task_text.setPlaceholderText('Example: create a complete index.html website in this workspace.');self.body.addWidget(self.task_text)
        self.expected_path=QLineEdit();self.expected_path.setPlaceholderText('Optional independent check: relative output filename');self.body.addWidget(self.expected_path)
        self.expected_text=QLineEdit();self.expected_text.setPlaceholderText('Required text in that file (optional)');self.body.addWidget(self.expected_text)
        self.run_button=button('Run approved task',self.run_agent,self.body)
        self.run_button.setObjectName('primary')
        self.body.removeWidget(self.run_button);self.layout().insertWidget(1,self.run_button)
        self.revoke_button=button('Revoke active permissions',self.revoke,self.body)
        button('Open approved workspace',self.open_workspace,self.body)
        self.result=QPlainTextEdit();self.result.setReadOnly(True);self.body.addWidget(self.result)
        self.reasoning_panel=QGroupBox('Model-provided reasoning · separate from tools and answer')
        reasoning_layout=QVBoxLayout(self.reasoning_panel);self.reasoning_view=QPlainTextEdit();self.reasoning_view.setReadOnly(True);self.reasoning_view.setMaximumHeight(180)
        reasoning_layout.addWidget(self.reasoning_view);self.body.addWidget(self.reasoning_panel);self.reasoning_panel.hide()
        self.reasoning_received.connect(self.append_reasoning)
        from ttv.ui.reasoning_preference import preference
        self.reasoning_preference=preference(owner)
        self.reasoning_preference.changed.connect(lambda _:self.refresh_reasoning_visibility())
        steering=QHBoxLayout();self.body.addLayout(steering)
        self.task_update=QLineEdit();self.task_update.setPlaceholderText('Add instructions to the active task without restarting it');steering.addWidget(self.task_update,1)
        button('Send update',self.steer,steering)
        self.pause_button=button('Pause after current operation',self.pause_task,steering)
        self.approval_requested.connect(self.confirm_tool);self.refresh_saved()

    def refresh_models(self):
        previous=self.models.currentData();self.models.clear()
        for model in self.service.catalogue()['models']:
            if model['kind']=='chat' and model['installed']:self.models.addItem(model['name'],model['id'])
        index=self.models.findData(previous)
        if index>=0:self.models.setCurrentIndex(index)
    def append_reasoning(self,chunk):
        self.reasoning_view.insertPlainText(chunk);self.refresh_reasoning_visibility()
    def refresh_reasoning_visibility(self):
        self.reasoning_panel.setVisible(bool(self.reasoning_view.toPlainText()) and self.reasoning_preference.enabled)
    def show_result(self,result):
        visible=dict(result,events=[e for e in result.get('events',[]) if e.get('kind')!='model_reasoning'])
        self.result.setPlainText(json.dumps(visible,indent=2,ensure_ascii=False))
        self.status.setText('Task '+result.get('status','finished')+(' · independent output check passed' if result.get('verified') else ' · review the actual answer and tool results'))
        if self.notify.isChecked():QApplication.beep();QApplication.alert(self.window(),4000)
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
        for field in (self.read,self.write,self.edit,self.execute,self.browser):field.setChecked(False)
    def choose_workspace(self):
        if self.active:return
        folder=QFileDialog.getExistingDirectory(self,'Choose the workspace this agent may access')
        if folder:self.workspace.setText(folder)
    def save_agent(self):
        value=dict(self.agent or {},name=self.name.text(),model=self.models.currentData(),instructions=self.instructions.toPlainText(),workspace=self.workspace.text(),mode=self.mode.currentData(),rounds=self.rounds.value(),task_minutes=self.task_minutes.value(),context_tokens=self.context_tokens.value(),max_tokens=self.reply_tokens.value())
        self.agent=self.library.save(value);self.refresh_saved();self.status.setText('Agent saved. File permissions must be granted explicitly for each application session.')
    def load_agent(self,*_):
        if self.active:return
        identifier=self.saved.currentData()
        if not identifier:return
        self.agent=next(a for a in self.library.list() if a['id']==identifier)
        self.name.setText(self.agent.get('name','Agent'));self.instructions.setPlainText(self.agent.get('instructions',''))
        self.workspace.setText(self.agent.get('workspace',''));self.models.setCurrentIndex(self.models.findData(self.agent.get('model')))
        self.mode.setCurrentIndex(self.mode.findData(self.agent.get('mode','ask')))
        for field,key,default in ((self.rounds,'rounds',24),(self.task_minutes,'task_minutes',60),(self.context_tokens,'context_tokens',8192),(self.reply_tokens,'max_tokens',2048)):field.setValue(self.agent.get(key,default))
        for field in (self.read,self.write,self.edit,self.execute,self.browser):field.setChecked(False)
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
            if record.get('agent')==self.agent['id']:
                records.append(dict(record,events=[e for e in record.get('events',[]) if e.get('kind')!='model_reasoning']))
        reasoning=[e['text'] for path in sorted((self.library.root/'tasks').glob('*.json')) for record in [json.loads(path.read_text(encoding='utf-8'))] if record.get('agent')==self.agent['id'] for e in record.get('events',[]) if e.get('kind')=='model_reasoning']
        self.reasoning_view.setPlainText('\n\n'.join(reasoning));self.refresh_reasoning_visibility()
        self.result.setPlainText(json.dumps(records,indent=2,ensure_ascii=False))
    def confirm_tool(self,proposal):
        name,args,decision,event=proposal
        if self.broker and not self.broker.revoked:
            dialog=QMessageBox(self);dialog.setWindowTitle('Agent tool permission')
            dialog.setText(f'{name}\nWorkspace path: {args.get("path",".")}\n'+('Commands execute as your account, including file and network access.\n' if name=='run_command' else '')+'Allow this operation?')
            dialog.setDetailedText(json.dumps(args,indent=2,ensure_ascii=False))
            dialog.setStandardButtons(QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No);dialog.setDefaultButton(QMessageBox.StandardButton.No)
            decision['approved']=dialog.exec()==QMessageBox.StandardButton.Yes
        event.set()
    def steer(self):
        if not self.active or not self.control:self.status.setText('Start a task before sending an update');return
        try:
            self.control.steer(self.task_update.text());self.task_update.clear()
            self.status.setText('Update saved; the agent will consider it before its next tool action')
        except ValueError as error:self.status.setText(str(error))
    def open_knowledge(self):
        from ttv.chat.knowledge_dialog import KnowledgeDialog
        dialog=KnowledgeDialog(self.service.root/'knowledge',self)
        def invoke(text):
            if self.active and self.control:self.control.steer(text);self.status.setText('Skill invocation queued for the active task')
            else:self.task_text.setPlainText(text+self.task_text.toPlainText())
        dialog.invoked.connect(invoke);dialog.exec()
    def pause_task(self):
        if not self.active or not self.control:return
        self.control.pause(not self.control.paused)
        self.pause_button.setText('Resume task' if self.control.paused else 'Pause after current operation')
        self.status.setText('Pause requested after the current operation' if self.control.paused else 'Task resumed')
    def resume_last_task(self):
        if self.active:return
        self.save_agent()
        records=[]
        for path in (self.library.root/'tasks').glob('*.json'):
            record=json.loads(path.read_text(encoding='utf-8'))
            if record.get('agent')==self.agent['id'] and record.get('status') in ('interrupted','bounded','failed','verification_failed') and record.get('messages'):
                records.append((path.stat().st_mtime,record))
        if not records:self.status.setText('No resumable task for this agent. Inspect task history for older receipts.');return
        record=max(records,key=lambda item:item[0])[1];self.resume_task_id=record['id']
        self.task_text.setPlainText(record['task']);self.run_agent()
    def run_agent(self):
        if self.active:return
        try:
            if not self.models.currentData():raise ValueError('Install and select a local chat model first')
            if not self.workspace.text():raise ValueError('Choose an approved workspace')
            self.save_agent();agent=dict(self.agent);task=self.task_text.toPlainText()
            expectations=[dict(path=self.expected_path.text(),contains=self.expected_text.text())] if self.expected_path.text().strip() else []
            capabilities=[name for name,field in (('read',self.read),('write',self.write),('edit',self.edit),('execute',self.execute),('browser',self.browser)) if field.isChecked()]
            if self.edit.isChecked() and not self.write.isChecked():raise ValueError('Enable file creation/writing before existing-file editing')
            self.broker=WorkspaceBroker(self.workspace.text(),capabilities,protected=[self.service.root],browser_root=self.service.root/'agents/browser-sessions')
            broker=self.broker
            resume_id=self.resume_task_id;self.resume_task_id=None
            self.control=AgentControl(self.library.root/'controls'/(agent['id']+'.json'),restore=bool(resume_id));control=self.control
            self.pause_button.setText('Pause after current operation')
            self.active_mode=agent.get('mode','ask')
            self.reasoning_view.clear();self.reasoning_panel.hide()
            def action(progress,cancelled):
                def approve(name,args):
                    event=threading.Event();decision={'approved':False}
                    self.approval_requested.emit((name,args,decision,event))
                    for _ in range(600):
                        if event.wait(.1):return decision['approved']
                        if cancelled() or broker.revoked:return False
                    return False
                try:return self.library.run(agent,task,broker,progress,cancelled,approve,rounds=agent.get('rounds',24),expectations=expectations,control=control,resume_id=resume_id,on_reasoning=self.reasoning_received.emit)
                finally:
                    if agent.get('mode')=='task':broker.revoke()
            self.run_local(action,self.show_result)
        except Exception as error:self.error(str(error))
    def release_task(self):
        super().release_task()
        if getattr(self,'active_mode',None)=='task':
            for field in (self.read,self.write,self.edit,self.execute,self.browser):field.setChecked(False)
        self.pause_button.setText('Pause after current operation')
    def revoke(self):
        if self.broker:self.broker.revoke()
        if self.control:self.control.stop()
        for field in (self.read,self.write,self.edit,self.execute,self.browser):field.setChecked(False)
        self.status.setText('All active agent permissions revoked')
    def cancel(self):
        self.revoke();super().cancel()
    def install_browser(self):
        if self.active:return
        from ttv.agents.browser_backend import install
        self.run_local(install,lambda _:self.status.setText('Portable browser ready. Grant browser access explicitly before an agent task.'))
