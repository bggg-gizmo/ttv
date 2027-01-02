"""Native desktop creative tools. No browser or phone listener is needed."""
from __future__ import annotations
import json
from pathlib import Path
import time
import uuid
import html
import re
from PySide6.QtCore import Qt,QThread,QTimer,Signal,QUrl,QRectF
from PySide6.QtGui import QDesktopServices,QImage,QPixmap,QPainter,QPen,QColor,QMovie,QFont,QTextCursor,QTextTable,QTextCharFormat
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QPushButton,
    QProgressBar,QPlainTextEdit,QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QCheckBox,QFileDialog,
    QMessageBox,QScrollArea,QListWidget,QListWidgetItem,QSplitter,QGroupBox,QDialog,QColorDialog,QTextBrowser,QInputDialog)


TAB_NAMES=["Voiceover Studio","Voice Cloning","Character Actor Studio","Image Studio","Image to Image",
           "Avatar Studio","Text to Video","Meme Maker","GIF Maker","Unremembering","GGUF Chat","Personas",
           "Agent Studio","Model Training","Print Studio","Models","Outputs","Phone Access"]


def button(text,action,layout):
    result=QPushButton(text);result.clicked.connect(action);layout.addWidget(result);return result


def spin(low,high,value,decimals=False):
    result=QDoubleSpinBox() if decimals else QSpinBox();result.setRange(low,high);result.setValue(value)
    return result


def apply_model_recommendation(model_id,context,reply,status):
    """Apply explicit-selection defaults only; restored cards retain owner settings."""
    from ttv.models.studio_models import MODELS
    model=MODELS.get(model_id,{})
    recommended=model.get('recommended_context_tokens')
    if recommended is None:return False
    context.setValue(recommended)
    reply.setValue(model['recommended_reply_tokens'])
    status.setText(f"Selected {model['name']} · recommended CPU starting settings: {context.value()} context / {reply.value()} reply tokens. Both remain adjustable.")
    return True


class LocalTask(QThread):
    update=Signal(float,str);done=Signal(object);failed=Signal(str)
    def __init__(self,action):super().__init__();self.action=action
    def run(self):
        try:self.done.emit(self.action(self.update.emit,self.isInterruptionRequested))
        except Exception as error:self.failed.emit(f"{type(error).__name__}: {error}")


class NativePane(QWidget):
    def __init__(self,owner,title,description=""):
        super().__init__(owner);self.owner=owner;self.service=owner.local_studio
        self.job_id=None;self.task=None;self.event_count=0;self.completed_action=None;self.started=0
        outer=QVBoxLayout(self)
        scroll=QScrollArea();scroll.setWidgetResizable(True);content=QWidget();self.body=QVBoxLayout(content)
        heading=QLabel(title);heading.setObjectName("heading");self.body.addWidget(heading)
        if description:
            note=QLabel(description);note.setWordWrap(True);self.body.addWidget(note)
        scroll.setWidget(content);outer.addWidget(scroll,1)
        self.status=QLabel("Ready · offline desktop workflow");self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);outer.addWidget(self.status)
        self.progress=QProgressBar();self.progress.setRange(0,100);self.progress.setFormat("%p% done");self.progress.setValue(0)
        outer.addWidget(self.progress)
        row=QHBoxLayout();self.activity=QLabel("○ Idle");row.addWidget(self.activity)
        self.cancel_button=button("Cancel",self.cancel,row);self.cancel_button.setEnabled(False)
        button("Open output folder",self.open_output,row);outer.addLayout(row)
        self.log=QPlainTextEdit();self.log.setReadOnly(True);self.log.setMaximumHeight(130);outer.addWidget(self.log)
        self.timer=QTimer(self);self.timer.timeout.connect(self.poll);self.timer.start(350);self.pulse=False
    @property
    def active(self):return self.job_id is not None or self.task is not None
    def report(self,fraction,message):
        self.progress.setValue(round(max(0.,min(1.,fraction))*100))
        elapsed=time.monotonic()-self.started if self.started else 0
        estimate=""
        if .03<fraction<1 and self.job_id and self.service.job(self.job_id)["kind"] not in ("chat","persona"):
            remaining=elapsed*(1-fraction)/fraction;estimate=f" · ~{int(remaining//60)}:{int(remaining%60):02d} left"
        self.status.setText(f"{self.progress.value()}% · {message} · {int(elapsed//60)}:{int(elapsed%60):02d} elapsed{estimate}")
        self.log.appendPlainText(message)
    def watch(self,request,on_done=None):
        if self.active:raise ValueError("Wait for or cancel this tab's current task")
        self.started=time.monotonic();self.progress.setValue(0);self.log.clear();self.event_count=0
        self.completed_action=on_done;self.job_id=self.service.submit(request)["id"];self.cancel_button.setEnabled(True);self.progress.setProperty("ttvActive",True)
    def run_local(self,action,on_done=None):
        if self.active:raise ValueError("Wait for or cancel this tab's current task")
        self.started=time.monotonic();self.log.clear();self.progress.setValue(0);self.cancel_button.setEnabled(True)
        self.task=LocalTask(action);self.task.update.connect(self.report)
        self.progress.setProperty("ttvActive",True)
        self.task.done.connect(lambda result:self.local_done(result,on_done));self.task.failed.connect(self.error)
        self.task.finished.connect(self.release_task);self.task.start()
    def release_task(self):
        task,self.task=self.task,None
        if task:task.deleteLater()
        self.cancel_button.setEnabled(False)
        self.progress.setProperty("ttvActive",False)
    def local_done(self,result,callback):
        self.report(1.,str(result) if isinstance(result,str) else "Finished")
        if callback:callback(result)
    def error(self,message):self.status.setText(message);self.log.appendPlainText(message)
    def cancel(self):
        if self.job_id:self.service.cancel(self.job_id)
        if self.task:self.task.requestInterruption()
        if self.active:
            self.cancel_button.setEnabled(False)
            self.status.setText("Cancellation requested · waiting for this task to release its worker. Your draft and model files are preserved.")
    def poll(self):
        self.pulse=not self.pulse
        if self.active:
            self.activity.setText("● Working" if self.pulse else "◉ Working")
        else:self.activity.setText("○ Idle")
        if not self.job_id:return
        job=self.service.job(self.job_id)
        events=job.get("events",[])
        for _,fraction,message in events[self.event_count:]:self.report(fraction,message)
        self.event_count=len(events)
        if job["status"] in ("queued","running"):
            if not events:self.status.setText("0% · "+job["message"])
            return
        callback=self.completed_action;self.job_id=None;self.cancel_button.setEnabled(False);self.progress.setProperty("ttvActive",False)
        if not self.active:self.activity.setText("Idle")
        if job["status"]=="complete":
            self.report(1.,"Complete")
            result=job.get("result") or {}
            paths=[str(self.service.resolve(a["id"])) for a in result.get("assets",[])]
            if paths:self.status.setText("100% · Saved:\n"+"\n".join(paths));self.log.appendPlainText("Saved:\n"+"\n".join(paths))
            if callback:callback(result)
        else:self.error(job["message"])
    def open_output(self):
        from ttv.core.output_paths import output_root,ensure_all
        from ttv.voice.ttv_core import read_settings
        chosen=read_settings().get("output_root");ensure_all(chosen)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(output_root(chosen))))
    def import_paths(self,paths,callback):
        paths=list(paths)
        def action(progress,cancelled):
            return [self.service.import_file(path,lambda f,m,i=i:progress((i+f)/len(paths),m),cancelled) for i,path in enumerate(paths)]
        self.run_local(action,callback)


class ChatPane(NativePane):
    def __init__(self,owner,persona=False):
        self.persona=persona;self.card=None;self.pending_text="";self.pending_input="";self.pending_attachment=None;self.typing_step=0;self.attachment=None
        self.attachment_text=None;self.attachment_loading=False
        super().__init__(owner,"Personas" if persona else "GGUF Chat",
            "Choose a local model, start a conversation and type. Images and phone access are optional.")
        row=QHBoxLayout();self.saved=QComboBox();row.addWidget(self.saved,1)
        button("New persona" if persona else "New chat",self.new,row);button("Refresh models",self.refresh_models,row);self.body.addLayout(row);conversation_row=row
        self.models=QComboBox();self.models.setAccessibleName("GGUF model");self.body.addWidget(self.models)
        self.coder_button=button("Select coding model",self.select_coder,self.body)
        self.knowledge_button=button('Knowledge / skills…',self.open_knowledge,self.body)
        self.active_model=QLabel("Select a model")
        self.body.addWidget(self.active_model)
        self.performance_label=QLabel();self.performance_label.setWordWrap(True);self.body.addWidget(self.performance_label)
        self.models.currentIndexChanged.connect(lambda:self.active_model.setText("Selected model: "+self.models.currentText()))
        self.routing=QCheckBox("Coding handoffs");self.routing.setToolTip("Allow visible coding-model handoffs for this chat.");self.routing.setChecked(False);self.body.addWidget(self.routing)
        self.unrestricted=QCheckBox("Uncensored handoffs");self.unrestricted.setToolTip("Use uncensored models for automatic handoffs.");self.unrestricted.setChecked(True);self.body.addWidget(self.unrestricted)
        self.thinking_toggle=QCheckBox("Thinking");self.thinking_toggle.setChecked(True);self.body.addWidget(self.thinking_toggle)
        self.thinking_toggle.setToolTip("Sets this conversation’s default. /think or /no_think alone saves a preference; with a prompt, it affects that reply only.")
        from ttv.voice.ttv_core import read_settings
        prefs=read_settings()
        self.reasoning_toggle=QCheckBox("Show reasoning");self.reasoning_toggle.setChecked(bool(prefs.get('show_model_reasoning',True)));self.body.addWidget(self.reasoning_toggle)
        self.reasoning_toggle.setToolTip("Display only. This does not change how the model generates.")
        self._layout_key='personas' if persona else 'gguf_chat'
        self._reasoning_percent=max(10,min(90,int(prefs.get(self._layout_key+'_reasoning_percent',50))))
        self.ui_scale=QSpinBox();self.ui_scale.setRange(70,150);self.ui_scale.setSingleStep(5);self.ui_scale.setSuffix("%")
        self.ui_scale.setValue(max(70,min(150,int(prefs.get(self._layout_key+'_ui_scale',85)))))
        self.body.addWidget(self.ui_scale)
        self._base_chat_font=QFont(self.font())
        self.name=QLineEdit();self.name.setPlaceholderText("Conversation / character name");self.body.addWidget(self.name)
        self.system=QPlainTextEdit();self.system.setPlaceholderText("System prompt" if not persona else "Character appearance, personality, backstory and scenario")
        self.system.setMaximumHeight(130);self.body.addWidget(self.system)
        self.persona_fields={}
        if persona:
            form=QFormLayout()
            for key,label in (("personality","Personality"),("scenario","Scenario"),("first_mes","First message"),("mes_example","Dialogue examples")):
                field=QPlainTextEdit();field.setMaximumHeight(80);self.persona_fields[key]=field;form.addRow(label,field)
            self.body.addLayout(form)
            row=QHBoxLayout();button("Generate character from description",self.generate_persona,row)
            button("Choose portrait (optional)",self.pick_portrait,row);self.body.addLayout(row)
        memory=QGroupBox("Conversation memory and context");form=QFormLayout(memory)
        self.memory=QPlainTextEdit();self.memory.setPlaceholderText("Pin facts that must remain in context");self.memory.setMaximumHeight(90);form.addRow("Pinned memory",self.memory)
        self.summary=QPlainTextEdit();self.summary.setMaximumHeight(80);form.addRow("Rolling memory (editable)",self.summary)
        self.context=spin(1024,16384,8192);self.context.setSingleStep(1024);form.addRow("Context tokens",self.context)
        self.reply=spin(32,4096,2048);form.addRow("Maximum reply tokens",self.reply)
        self.models.activated.connect(lambda _:apply_model_recommendation(self.models.currentData(),self.context,self.reply,self.status))
        self.temperature=spin(0,2,.75,True);self.temperature.setSingleStep(.05);form.addRow("Temperature",self.temperature)
        self.auto_memory=QCheckBox("Automatically summarize older turns while retaining the complete saved history");self.auto_memory.setChecked(True);form.addRow(self.auto_memory)
        self.memory_batches=spin(1,16,2);self.memory_batches.setToolTip('Limit memory preparation per reply. Each completed fragment is checkpointed; remaining preparation resumes on later turns. Original history is always retained.')
        form.addRow('Memory batches per reply',self.memory_batches)
        self.body.addWidget(memory)
        row=QHBoxLayout();button("Choose my avatar…",self.pick_user_avatar,row)
        if persona:button("Choose persona avatar…",self.pick_portrait,row)
        button("Edit agent.md",lambda:self.open_instruction("agent.md"),row)
        button("Edit soul.md",lambda:self.open_instruction("soul.md"),row)
        button("Save generated code…",self.save_code,row);button("Save reply as PDF / text…",self.save_reply,row)
        button("Continue reply",self.continue_reply,row);self.body.addLayout(row)
        button('Open generated files',self.open_generated_files,row)
        self.history=QTextBrowser();self.history.setOpenExternalLinks(False);self.history.setMinimumHeight(300)
        self.history.setStyleSheet("QTextBrowser {background:#313338;color:#dbdee1;border:0;padding:12px;}")
        self.body.addWidget(self.history,1)
        self.message=QPlainTextEdit();self.message.setPlaceholderText("Your message");self.message.setMaximumHeight(100);self.body.addWidget(self.message)
        row=QHBoxLayout();self.role=QComboBox();self.role.addItems(["Me","Narrator"]);row.addWidget(self.role)
        button("Send",self.send,row);button("Save character / chat",self.save,row);button("Export conversation",self.export,row);button("Import conversation",self.import_chat,row)
        self.body.addLayout(row);self.saved.currentIndexChanged.connect(self.load_selected)
        # Keep advanced controls reachable without letting them displace the chat.
        start=self.body.indexOf(self.name);end=self.body.indexOf(memory)
        self.settings_panel=QWidget();settings_layout=QVBoxLayout(self.settings_panel)
        for _ in range(end-start+1):
            item=self.body.takeAt(start)
            if item.widget():settings_layout.addWidget(item.widget())
            elif item.layout():child=item.layout();child.setParent(None);settings_layout.addLayout(child)
        toggle=QPushButton("Edit character / system prompt / memory");toggle.setCheckable(True);toggle.toggled.connect(self.settings_panel.setVisible)
        self.body.insertWidget(start,toggle);self.body.insertWidget(start+1,self.settings_panel);self.settings_panel.hide()
        for widget in (self.message,self.models,self.coder_button,self.history,self.performance_label):
            self.body.removeWidget(widget)
        for target in (conversation_row,row):
            for i in range(self.body.count()):
                if self.body.itemAt(i).layout() is target:
                    self.body.takeAt(i);target.setParent(None);break
        outer=self.layout()
        self.options_scroll=outer.itemAt(0).widget()
        activity_row=outer.itemAt(3).layout()
        while outer.count():
            item=outer.takeAt(0)
            if item.layout():item.layout().setParent(None)
        self.options_button=QPushButton("Settings / more actions")
        self.options_button.setCheckable(True)
        self.options_button.toggled.connect(self.options_scroll.setVisible)
        conversation_row.addWidget(self.options_button)
        outer.addLayout(conversation_row)
        outer.addWidget(self.options_scroll)
        self.options_scroll.hide()
        outer.addWidget(self.performance_label)
        self.performance_label.hide()

        self.answer_panel=QGroupBox('Conversation / final answer')
        answer_layout=QVBoxLayout(self.answer_panel)
        answer_layout.setContentsMargins(3,3,3,3)
        self.history.setMinimumHeight(80)
        answer_layout.addWidget(self.history,1)
        self.typing_label=QLabel();self.typing_label.setStyleSheet("color:#b17bff;padding:2px 8px;")
        self.typing_label.hide();answer_layout.addWidget(self.typing_label)
        self.stream_reply=QTextBrowser();self.stream_reply.setReadOnly(True)
        self.stream_reply.setStyleSheet("QTextBrowser {background:#313338;color:#dbdee1;border-left:3px solid #b17bff;padding:8px;}")
        # Keep the legacy stream buffer hidden; the partial answer is inserted
        # into the same read-only transcript as the final answer.
        self.stream_reply.hide()
        self._stream_start=None;self._stream_end=None;self._stream_rendered=''
        self.reasoning_details=QPushButton('Model reasoning (collapse)')
        self.reasoning_details.setCheckable(True);self.reasoning_details.setChecked(True)
        self.reasoning_details.toggled.connect(lambda _:self.show_model_reasoning(self.reasoning_view.toPlainText()))
        self.reasoning_details.hide();outer.addWidget(self.reasoning_details)
        self.reasoning_panel=QGroupBox('Model-provided reasoning · separate from the answer')
        reasoning_layout=QVBoxLayout(self.reasoning_panel);reasoning_layout.setContentsMargins(3,3,3,3)
        self.reasoning_view=QTextBrowser();self.reasoning_view.setReadOnly(True)
        reasoning_layout.addWidget(self.reasoning_view)
        self.chat_splitter=QSplitter(Qt.Orientation.Vertical)
        self.chat_splitter.setChildrenCollapsible(False)
        self.chat_splitter.addWidget(self.answer_panel);self.chat_splitter.addWidget(self.reasoning_panel)
        self.chat_splitter.setStretchFactor(0,1);self.chat_splitter.setStretchFactor(1,1)
        self.reasoning_panel.hide();outer.addWidget(self.chat_splitter,1)
        self.chat_splitter.splitterMoved.connect(self.save_chat_split)
        model_row=QHBoxLayout();model_row.addWidget(self.models,1);model_row.addWidget(self.coder_button)
        button("Attach file.",self.attach_file,model_row)
        button("Read webpage.",self.attach_webpage,model_row)
        outer.addLayout(model_row)
        outer.addWidget(self.message)
        self.role.setMaximumWidth(120)
        outer.addLayout(row)
        attachment_row=QHBoxLayout();self.attachment_status=QLabel('No attachment')
        self.attachment_status.setWordWrap(True);attachment_row.addWidget(self.attachment_status,1)
        button('Remove attachment',self.clear_attachment,attachment_row);outer.addLayout(attachment_row)
        outer.addWidget(self.status);outer.addWidget(self.progress)
        self.details_toggle=QPushButton('Activity / diagnostics (expand)');self.details_toggle.setCheckable(True)
        self.details_toggle.setToolTip('Actual task events, memory progress and diagnostic output; no fabricated commands.')
        self.details_toggle.toggled.connect(self.log.setVisible)
        self.details_toggle.toggled.connect(lambda expanded:self.details_toggle.setText('Activity / diagnostics ('+('collapse' if expanded else 'expand')+')'))
        activity_row.addWidget(self.details_toggle)
        outer.addLayout(activity_row);outer.addWidget(self.log);self.log.hide()
        self.ui_scale.valueChanged.connect(self.apply_chat_scale)
        self.thinking_toggle.toggled.connect(self.set_thinking_default)
        self.reasoning_toggle.toggled.connect(self.set_reasoning_display)
        from ttv.ui.reasoning_preference import preference
        self.reasoning_preference=preference(owner)
        self.reasoning_preference.changed.connect(self.reasoning_preference_changed)
        self.reasoning_preference_changed(self.reasoning_preference.enabled)
        self.apply_chat_scale(self.ui_scale.value(),persist=False)
        self.typing_timer=QTimer(self);self.typing_timer.timeout.connect(self.update_typing)
        self.draft_timer=QTimer(self);self.draft_timer.setSingleShot(True);self.draft_timer.setInterval(500)
        self.draft_timer.timeout.connect(self.persist_draft);self.message.textChanged.connect(lambda:self.draft_timer.start())
        from PySide6.QtWidgets import QApplication
        QApplication.instance().aboutToQuit.connect(lambda:self.persist_draft(force=True))
        self.refresh_models();self.refresh_saved()
        if self.saved.count():self.load_selected()
        else:self.new()
    def apply_chat_scale(self,value,persist=True):
        from ttv.voice.ttv_core import save_settings
        factor=value/100
        font=QFont(self._base_chat_font);font.setPointSizeF(max(7,self._base_chat_font.pointSizeF()*factor));self.setFont(font)
        pad=max(3,round(5*factor));text=max(10,round(13*factor))
        self.setStyleSheet(f'QPushButton {{padding:{pad}px {pad*2}px;font-size:{text}px;}} '
                          f'QComboBox,QLineEdit,QSpinBox,QDoubleSpinBox {{padding:{pad}px {pad*2}px;font-size:{text}px;min-height:{max(14,round(18*factor))}px;}} '
                          f'QPlainTextEdit,QTextBrowser {{font-size:{text}px;}}')
        self.layout().setSpacing(max(3,round(6*factor)))
        self.message.setMinimumHeight(max(33,round(45*factor)));self.message.setMaximumHeight(round(82*factor))
        self.stream_reply.setMaximumHeight(round(120*factor));self.log.setMaximumHeight(round(100*factor))
        self.options_scroll.setMaximumHeight(round(210*factor))
        self.history.document().setDefaultFont(font);self.reasoning_view.document().setDefaultFont(font)
        if persist:save_settings({self._layout_key+'_ui_scale':value})
    def save_chat_split(self,*_):
        from ttv.voice.ttv_core import save_settings
        if self.reasoning_panel.isHidden():return
        sizes=self.chat_splitter.sizes();total=sum(sizes)
        if total:
            self._reasoning_percent=max(10,min(90,round(100*sizes[1]/total)))
            save_settings({self._layout_key+'_reasoning_percent':self._reasoning_percent})
    def reset_chat_split(self):
        from ttv.voice.ttv_core import save_settings
        save_settings({self._layout_key+'_reasoning_percent':50})
        self._reasoning_percent=50
        self.chat_splitter.setSizes([1,1])
    def set_thinking_default(self,enabled):
        if self.card:
            self.card=self.service.library.save(dict(self.card,thinking_enabled=bool(enabled)))
        self.status.setText('Thinking default '+('on' if enabled else 'off')+' for supported models in this conversation.')
    def set_reasoning_display(self,enabled):
        self.reasoning_preference.set_enabled(enabled)
    def reasoning_preference_changed(self,enabled):
        self.reasoning_toggle.blockSignals(True);self.reasoning_toggle.setChecked(enabled);self.reasoning_toggle.blockSignals(False)
        self.show_model_reasoning(self.reasoning_view.toPlainText())
    def refresh_models(self):
        previous=self.models.currentData();self.models.clear()
        models=[m for m in self.service.catalogue()["models"] if m["kind"]=="chat" and m["installed"]]
        models.sort(key=lambda m:(not m.get("unrestricted",False),m["name"]))
        for model in models:self.models.addItem(model["name"],model["id"])
        found=self.models.findData(previous)
        if found>=0:self.models.setCurrentIndex(found)
    def select_coder(self):
        index=self.models.findData("coder-7b-unrestricted")
        if index<0:self.error("Install the coding model in Models first");return
        self.models.setCurrentIndex(index)
        self.status.setText("Selected coding model for the next reply")
    def attach_file(self):
        if self.active:return
        path,_=QFileDialog.getOpenFileName(self,"Choose one local document","","Documents (*.pdf *.json *.txt *.md *.py *.js *.ts *.html *.css *.csv *.xml *.yaml *.yml)")
        if not path:return
        self.attachment=Path(path);self.attachment_text=None;self.attachment_loading=True
        self.attachment_status.setText('Processing: '+self.attachment.name)
        def read(progress,cancelled):
            from ttv.chat.document_context import read_document
            try:return dict(content=read_document(path))
            except Exception as error:return dict(error=type(error).__name__+': '+str(error))
        self.run_local(read,self.attachment_ready)
    def open_knowledge(self):
        from ttv.chat.knowledge_dialog import KnowledgeDialog
        dialog=KnowledgeDialog(self.service.root/'knowledge',self)
        dialog.invoked.connect(lambda text:self.message.setPlainText(text+self.message.toPlainText()));dialog.exec()
    def attachment_ready(self,result):
        self.attachment_loading=False
        if result.get('error'):
            self.attachment_text=None;self.attachment_status.setText('Attachment error: '+result['error'])
        else:
            self.attachment_text=result['content']
            self.attachment_status.setText('Ready for selected model: '+self.attachment.name+f' · {len(self.attachment_text):,} extracted characters')
        self.persist_draft(force=True)
    def clear_attachment(self):
        if self.active:return
        self.attachment=None;self.attachment_text=None;self.attachment_loading=False
        self.attachment_status.setText('No attachment')
        self.persist_draft()
    def attach_webpage(self):
        url,accepted=QInputDialog.getText(self,"Read a public webpage","HTTPS page address")
        if accepted and url:
            from ttv.agents.web_context import read_page
            self.run_local(lambda progress,cancelled:read_page(url),lambda content:self.add_page(content))
    def add_page(self,content):
        self.message.setPlainText(self.message.toPlainText()+content)
        self.status.setText("Webpage text added to the message. Review it before sending.")
    def refresh_saved(self):
        selected=self.card.get("id") if self.card else None;self.saved.blockSignals(True);self.saved.clear()
        for card in self.service.library.list():
            if (card.get("mode")=="chat")!=self.persona:self.saved.addItem(card["name"],card["id"])
        index=self.saved.findData(selected)
        if index>=0:self.saved.setCurrentIndex(index)
        self.saved.blockSignals(False)
    def new(self):
        if self.active:return
        self.persist_draft()
        self.card=self.service.library.save(dict(name="New persona" if self.persona else "New chat",mode="persona" if self.persona else "chat",messages=[]))
        self.refresh_saved();self.show_card();self.restore_chat_draft()
    def persist_draft(self,force=False):
        if not self.card or (self.active and not force):return
        try:
            # During generation the submitted draft stays on disk until completion.
            if self.pending_text:return
            self.service.library.save_draft(self.card['id'],self.message.toPlainText(),self.attachment,self.attachment_text)
        except OSError as error:self.status.setText('Draft could not be saved: '+str(error))
    def restore_chat_draft(self):
        self.draft_timer.stop();draft=self.service.library.get_draft(self.card['id'])
        self.message.blockSignals(True);self.message.setPlainText(draft.get('text',''));self.message.blockSignals(False)
        self.attachment=Path(draft['attachment']) if draft.get('attachment') else None
        self.attachment_text=draft.get('attachment_text');self.attachment_loading=False
        self.attachment_status.setText(('Recovered attachment ready: '+self.attachment.name if self.attachment_text is not None else 'Recovered attachment needs processing: '+self.attachment.name) if self.attachment else 'No attachment')
        if draft.get('text') or self.attachment:self.status.setText('Recovered local draft; review it before sending. Nothing was automatically submitted.')
    def history_at_end(self):
        scrollbar=self.history.verticalScrollBar()
        return scrollbar.value()>=scrollbar.maximum()-30

    def follow_history_end(self):
        scrollbar=self.history.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
        anchor=scrollbar.value()
        # Layout can grow after text is inserted. Do not override a scroll
        # the reader makes before the queued layout settles.
        def follow_after_layout():
            try:
                if scrollbar.value()==anchor:scrollbar.setValue(scrollbar.maximum())
            except RuntimeError:
                # The owning widget may have closed before the queued callback.
                pass
        QTimer.singleShot(0,self,follow_after_layout)

    def render_stream_reply(self,streamed,follow=None):
        """Update one transient assistant row inside the transcript, not the composer."""
        if streamed==self._stream_rendered:return
        scrollbar=self.history.verticalScrollBar()
        follow=self.history_at_end() if follow is None else follow
        scroll=scrollbar.value();doc=self.history.document()
        if self._stream_start is None:
            table=next((frame for frame in doc.rootFrame().childFrames() if isinstance(frame,QTextTable)),None)
            if table is None:
                cursor=QTextCursor(doc);cursor.movePosition(QTextCursor.MoveOperation.End)
                cursor.insertBlock()
                table=cursor.insertTable(1,2)
                row=0
            else:
                row=table.rows();table.appendRows(1)
            icon=table.cellAt(row,0).firstCursorPosition()
            icon.insertHtml('<span style="font-size:26px;color:#b17bff">&#9679;</span>')
            cursor=table.cellAt(row,1).firstCursorPosition()
            cursor.insertHtml('<b style="color:#ffffff">'+html.escape(self.card.get('name','Assistant'))+'</b><small> (streaming)</small><br>')
            cursor.setCharFormat(QTextCharFormat())
            self._stream_start=self._stream_end=cursor.position()
        cursor=QTextCursor(doc)
        if streamed.startswith(self._stream_rendered):
            cursor.setPosition(self._stream_end)
            suffix=streamed[len(self._stream_rendered):]
        else:
            cursor.setPosition(self._stream_start)
            cursor.setPosition(self._stream_end,QTextCursor.MoveMode.KeepAnchor)
            suffix=streamed
        cursor.insertText(suffix,QTextCharFormat())
        self._stream_end=cursor.position();self._stream_rendered=streamed
        self.stream_reply.setPlainText(streamed);self.stream_reply.hide()
        if follow:self.follow_history_end()
        else:scrollbar.setValue(scroll)

    def show_card(self,follow_new=None):
        if not self.card:return
        scrollbar=self.history.verticalScrollBar()
        follow_new=(bool(self.pending_text) or self.history_at_end()) if follow_new is None else follow_new
        saved_scroll=scrollbar.value()
        c=self.card;self.name.setText(c["name"])
        self.show_model_reasoning(next((m.get('model_reasoning','') for m in reversed(c.get('messages',[])) if m.get('role')=='assistant'),''))
        performance=c.get('performance',{})
        fields=[('backend_start_seconds','Load'),('context_preparation_seconds','Context preparation'),('first_visible_text_seconds','First text'),('total_seconds','Total')]
        timings=[f'{label}: {performance[key]:.2f}s' for key,label in fields if isinstance(performance.get(key),(int,float))]
        if performance.get('streamed_tokens_per_second') is not None:timings.append(f"Stream: {performance['streamed_tokens_per_second']:.2f} tokens/s")
        self.performance_label.setText('Last reply · '+' · '.join(timings) if timings else '')
        self.performance_label.setVisible(bool(timings))
        self.routing.setChecked(c.get("allow_handoffs",False));self.unrestricted.setChecked(c.get("unrestricted_only",True))
        self.thinking_toggle.blockSignals(True);self.thinking_toggle.setChecked(bool(c.get("thinking_enabled",True)));self.thinking_toggle.blockSignals(False)
        if self.persona:
            self.system.setPlainText(c.get("description",""))
            for key,field in self.persona_fields.items():field.setPlainText(c.get(key,""))
        else:self.system.setPlainText(c.get("system_prompt","You are a capable conversational assistant. Maintain continuity with the conversation."))
        self.memory.setPlainText(c.get("memory",""));self.summary.setPlainText(c.get("summary",""));self.context.setValue(c.get("context_tokens",8192))
        self.reply.setValue(c.get("max_tokens",2048));self.temperature.setValue(c.get("temperature",.75));self.auto_memory.setChecked(c.get("auto_memory",True))
        self.memory_batches.setValue(c.get('memory_batches_per_turn',2))
        if c.get("model") and self.models.findData(c["model"])>=0:self.models.setCurrentIndex(self.models.findData(c["model"]))
        rows=[]
        visible=list(c.get("messages",[]))
        if self.pending_text:
            visible.append(dict(role="user",content=self.pending_text))
        for m in visible:
            user=m["role"]=="user";avatar=c.get("user_avatar" if user else "image","");picture=""
            try:
                if avatar and re.fullmatch(r"[a-f0-9]{32}",str(avatar)):
                    from PIL import Image,ImageOps,ImageDraw
                    cache=self.service.root/"avatar-previews";cache.mkdir(exist_ok=True);thumbnail=cache/(avatar+".png")
                    if not thumbnail.exists():
                        with Image.open(self.service.resolve(avatar)) as source:photo=ImageOps.fit(source.convert("RGBA"),(80,80))
                        mask=Image.new("L",(80,80));ImageDraw.Draw(mask).ellipse((0,0,79,79),fill=255);photo.putalpha(mask);photo.save(thumbnail)
                    picture=QUrl.fromLocalFile(str(thumbnail)).toString()
            except (OSError,ValueError):pass
            icon=f'<img src="{html.escape(picture,quote=True)}" width="42" height="42">' if picture else '<span style="font-size:26px;color:#b17bff">●</span>'
            content=html.escape(m["content"]).replace("\n","<br>")
            sender="You" if user else m.get("sender",c["name"])
            model="" if user or not m.get("model") else " · "+m["model"]
            if m.get("status") in ("pending","failed","interrupted"):
                model+=" · "+("partial reply · " if m.get("partial") else "")+m["status"]
            rows.append(f'<tr><td width="52" valign="top">{icon}</td><td><b style="color:#ffffff">{html.escape(sender)}</b><small>{html.escape(model)}</small><br>{content}</td></tr><tr><td height="12"></td></tr>')
            delivery=m.get('artifact_delivery',{})
            if delivery:
                names=', '.join(f['name'] for f in delivery.get('files',[]))
                rows.append('<tr><td></td><td><b>File delivery: '+html.escape(delivery.get('status',''))+'</b><br>'+html.escape(names or delivery.get('message',''))+'</td></tr>')
        self.history.setHtml('<table width="100%" cellspacing="6">'+"".join(rows)+'</table>')
        self._stream_start=None;self._stream_end=None;self._stream_rendered=''
        if self.pending_text and self.stream_reply.toPlainText():
            self.render_stream_reply(self.stream_reply.toPlainText(),follow=follow_new)
        if follow_new:self.follow_history_end()
        else:scrollbar.setValue(saved_scroll)
        info=c.get("context_info",{})
        if info:self.status.setText(f"Context: {info.get('tokens',0)}/{info.get('limit',8192)} tokens · all {len(c.get('messages',[]))} messages saved")
    def load_selected(self):
        if self.active:
            self.saved.blockSignals(True);self.saved.setCurrentIndex(self.saved.findData((self.card or {}).get('id')));self.saved.blockSignals(False)
            self.status.setText('Finish or cancel the active reply before switching conversations');return
        if self.saved.currentData():
            self.persist_draft();self.card=self.service.library.get(self.saved.currentData());self.show_card();self.restore_chat_draft()
    def save(self):
        if not self.card:self.new()
        base=self.service.library.get(self.card['id']) if self.active else self.card
        c=dict(base,name=self.name.text() or "New chat",memory=self.memory.toPlainText(),summary=base.get('summary','') if self.active else self.summary.toPlainText(),
            context_tokens=self.context.value(),max_tokens=self.reply.value(),temperature=self.temperature.value(),auto_memory=self.auto_memory.isChecked(),memory_batches_per_turn=self.memory_batches.value(),model=self.models.currentData() or "",allow_handoffs=self.routing.isChecked(),unrestricted_only=self.unrestricted.isChecked(),thinking_enabled=self.thinking_toggle.isChecked())
        if self.persona:
            c["description"]=self.system.toPlainText()
            for key,field in self.persona_fields.items():c[key]=field.toPlainText()
        else:c["system_prompt"]=self.system.toPlainText()
        self.card=self.service.library.save(c);self.refresh_saved();return self.card

    def set_turn_controls_enabled(self,enabled):
        for field in (self.models,self.thinking_toggle,self.context,self.reply,self.temperature,
                      self.auto_memory,self.memory_batches,self.routing,self.unrestricted):
            field.setEnabled(enabled)

    def watch(self,request,on_done=None):
        super().watch(request,on_done)
        self.set_turn_controls_enabled(False)

    def open_instruction(self,name):
        if not self.card:self.new()
        path=self.service.library.instruction_paths(self.card["id"])[name]
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        self.status.setText("Editable instructions: "+str(path)+" · save the file before sending the next message")
    def send(self,continuation=False):
        if self.active:return
        try:
            if not self.models.currentData():raise ValueError("Install or import a GGUF in Models first")
            input_text=self.message.toPlainText();text=input_text
            from ttv.models.gguf_resources import split_thinking_control
            preference,prompt=split_thinking_control(input_text)
            if not self.attachment and self.role.currentIndex()==0 and preference is not None and not prompt.strip():
                self.thinking_toggle.blockSignals(True);self.thinking_toggle.setChecked(preference);self.thinking_toggle.blockSignals(False)
                self.set_thinking_default(preference);self.message.clear();self.persist_draft(force=True);return
            from ttv.chat.conversation_intent import is_continuation
            if not continuation and not self.attachment and self.role.currentIndex()==0 and is_continuation(input_text) and self.card and self.card.get('messages') and self.card['messages'][-1]['role']=='assistant':continuation=True
            if self.attachment:
                if self.attachment_loading or self.attachment_text is None:raise ValueError('The attachment is not ready; process it successfully or remove it')
                text+=self.attachment_text
            if not text.strip():return
            self.save();self.persist_draft();self.watch(dict(kind="chat",persona=self.card["id"],text=text,model=self.models.currentData(),continuation=bool(continuation),role="user" if self.role.currentIndex()==0 else "narrator"),self.chat_done)
            self.pending_input=input_text;self.pending_attachment=self.attachment;self.pending_text=text;self.attachment=None;self.typing_step=0
            self._memory_stream_seen=''
            self.stream_reply.clear();self.stream_reply.hide();self.show_card()
            self.typing_label.setText(self.card["name"]+" is typing .");self.typing_label.show();self.typing_timer.start(450);self.message.clear()
            self.attachment_status.setText('Attachment submitted with this message' if self.pending_attachment else 'No attachment')
        except Exception as error:self.error(str(error))
    def poll(self):
        if self.job_id and self.pending_text:
            memory_stream=self.service.job(self.job_id).get('memory_stream','')
            previous=getattr(self,'_memory_stream_seen','')
            if memory_stream!=previous:
                self.log.appendPlainText(memory_stream[len(previous):] if memory_stream.startswith(previous) else memory_stream)
                self._memory_stream_seen=memory_stream
            self.show_model_reasoning(self.service.job(self.job_id).get('stream_reasoning',''))
            streamed=self.service.job(self.job_id).get("stream_text","")
            if streamed and streamed!=self._stream_rendered:
                # Measure reading position before hiding the typing label, as
                # its removal changes the viewport geometry.
                follow=self.history_at_end()
                self.typing_label.hide()
                self.render_stream_reply(streamed,follow=follow)
        super().poll()
    def update_typing(self):
        if self.pending_text:self.typing_step+=1;self.typing_label.setText(self.card["name"]+" is typing "+"."*((self.typing_step%3)+1))
        else:self.typing_timer.stop()
    def show_model_reasoning(self,text):
        # This is called every 350 ms while the model loads/streams. Never read
        # USB settings on the GUI thread here: a slow read also blocks Cancel.
        enabled=self.reasoning_toggle.isChecked()
        value=str(text)
        if value!=self.reasoning_view.toPlainText():
            self.reasoning_view.setPlainText(value)
            self.reasoning_view.verticalScrollBar().setValue(self.reasoning_view.verticalScrollBar().maximum())
        available=bool(text) and enabled
        self.reasoning_details.setVisible(available)
        self.reasoning_details.setText('Model reasoning ('+('collapse' if self.reasoning_details.isChecked() else 'expand')+')')
        visible=available and self.reasoning_details.isChecked()
        was_hidden=self.reasoning_panel.isHidden()
        self.reasoning_panel.setVisible(visible)
        if visible and was_hidden:
            percent=self._reasoning_percent
            self.chat_splitter.setSizes([100-percent,percent])
    def error(self,message):
        self.set_turn_controls_enabled(True)
        if self.pending_text and not self.message.toPlainText():
            self.message.setPlainText(self.pending_input)
            self.attachment=self.pending_attachment
        self.pending_text=""
        self.pending_input="";self.pending_attachment=None;self.stream_reply.hide()
        self.typing_label.hide()
        if hasattr(self,"typing_timer"):self.typing_timer.stop()
        if self.card and self.card.get("id"):
            self.card=self.service.library.get(self.card["id"]);self.show_card()
        super().error(message)
    def chat_done(self,card):
        follow=self.history_at_end()
        self.set_turn_controls_enabled(True)
        self.service.library.clear_draft(card['id'])
        self.pending_text="";self.pending_input="";self.pending_attachment=None
        self.typing_timer.stop();self.typing_label.hide();self.stream_reply.hide()
        self.card=card;self.refresh_saved();self.show_card(follow_new=follow);self.export()
        delivery=next((m.get('artifact_delivery') for m in reversed(card.get('messages',[])) if m.get('role')=='assistant'),None)
        if delivery:
            files=delivery.get('files',[])
            self.status.setText(('Files saved: '+str(Path(files[0]['path']).parent)) if files else delivery.get('message','File delivery pending'))
            self.log.appendPlainText(self.status.text())
    def generate_persona(self):
        try:
            if not self.models.currentData():raise ValueError("Install or import a GGUF in Models first")
            self.watch(dict(kind="persona",context=self.system.toPlainText(),instructions="Create the character described above.",model=self.models.currentData()),self.chat_done)
        except Exception as error:self.error(str(error))
    def pick_portrait(self):
        path,_=QFileDialog.getOpenFileName(self,"Optional character portrait","","Images (*.png *.jpg *.jpeg *.webp)")
        if path:self.use_image(Path(path))
    def use_image(self,path):
        self.import_paths([path],lambda assets:self.set_portrait(assets[0]))
    def set_portrait(self,asset):
        self.save();self.card["image"]=asset["id"];self.card=self.service.library.save(self.card)
        self.show_card()
        self.status.setText("Portrait attached. Describe the character or generate it; chat remains available without a portrait.")
    def pick_user_avatar(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose my chat avatar","","Images (*.png *.jpg *.jpeg *.webp)")
        if path:self.import_paths([path],self.set_user_avatar)
    def set_user_avatar(self,assets):
        self.save();self.card["user_avatar"]=assets[0]["id"];self.card=self.service.library.save(self.card);self.show_card()
    def continue_reply(self):
        if self.active:return
        if self.attachment or self.message.toPlainText().strip():
            self.error('Send or clear the draft and attachment before continuing a reply');return
        self.message.setPlainText('Continue from the exact stopping point. Return only the missing continuation; do not repeat the previous response or restart an open code block.')
        self.send(continuation=True)
    def save_code(self):
        from ttv.core.output_paths import output_dir
        from ttv.voice.ttv_core import read_settings
        answers=[m["content"] for m in self.card.get("messages",[]) if m["role"]=="assistant"] if self.card else []
        from ttv.chat.code_artifacts import extract,save_files
        files=extract("\n".join(answers))
        if not files:self.error("No generated code or HTML in this conversation yet");return
        folder=output_dir("chat",read_settings().get("output_root"))/("website-"+self.card["id"][:8]+"-"+uuid.uuid4().hex[:6]);folder.mkdir()
        save_files(folder,files)
        self.status.setText("Code saved: "+str(folder));self.log.appendPlainText(self.status.text())
    def open_generated_files(self):
        from ttv.core.output_paths import output_dir
        from ttv.voice.ttv_core import read_settings
        root=output_dir('chat',read_settings().get('output_root')).resolve()
        deliveries=[m.get('artifact_delivery',{}) for m in (self.card or {}).get('messages',[]) if m.get('role')=='assistant']
        paths=[Path(f['path']).parent.resolve() for d in deliveries for f in d.get('files',[])]
        folder=next((p for p in reversed(paths) if p.is_relative_to(root) and p.is_dir()),root)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
    def save_reply(self):
        answers=[m['content'] for m in (self.card or {}).get('messages',[]) if m['role']=='assistant']
        if not answers:self.error('No assistant reply to save yet');return
        from ttv.core.output_paths import default_target
        from ttv.voice.ttv_core import read_settings
        target=default_target('chat','TTV-reply-'+uuid.uuid4().hex[:8]+'.pdf',read_settings().get('output_root'))
        name,_=QFileDialog.getSaveFileName(self,'Save latest reply',str(target),'PDF (*.pdf);;Plain text (*.txt);;Markdown (*.md)')
        if not name:return
        try:
            from ttv.chat.code_artifacts import save_document
            paths=save_document(name,answers[-1]);self.status.setText('Saved: '+'; '.join(map(str,paths)))
        except Exception as error:self.error(str(error))
    def export(self):
        from ttv.core.output_paths import default_target
        from ttv.voice.ttv_core import read_settings
        self.save();target=default_target("chat",f"TTV-chat-{self.card['id'][:8]}.json",read_settings().get("output_root"))
        target.write_text(json.dumps(self.card,ensure_ascii=False,indent=2),encoding="utf-8");self.status.setText("Saved: "+str(target))
        text=target.with_suffix(".txt");text.write_text(self.history.toPlainText(),encoding="utf-8")
    def import_chat(self):
        path,_=QFileDialog.getOpenFileName(self,"Import character / conversation","","JSON (*.json)")
        if not path:return
        try:
            card=json.loads(Path(path).read_text(encoding="utf-8"));card.pop("id",None)
            card["mode"]="persona" if self.persona else "chat";self.card=self.service.library.save(card);self.refresh_saved();self.show_card()
        except Exception as error:self.error(str(error))


class ModelsPane(NativePane):
    def __init__(self,owner):
        super().__init__(owner,"Models and tensors","Install CPU model packs or import GGUF, SD 1.5 safetensors checkpoints, LoRAs, embeddings and complete Diffusers pipelines.")
        note=QLabel("Q4 and Q3 are separate quantized files. Q4 generally retains more quality; Q3 uses less RAM. Only installed variants appear in chat. Choose the exact model beside the chat composer.")
        note.setWordWrap(True);self.body.addWidget(note)
        self.list=QListWidget();self.list.setMinimumHeight(280);self.body.addWidget(self.list)
        row=QHBoxLayout();button("Refresh",self.refresh,row);button("Install selected model",self.install,row)
        button("Import model / tensor file…",self.import_file,row);button("Import pipeline folder…",self.import_folder,row);self.body.addLayout(row)
        self.refresh()
    def refresh(self):
        self.list.clear()
        for model in self.service.catalogue()["models"]:
            from ttv.image.image_model_status import role,status
            state=status(model) if model['kind']=='image' else ('Installed' if model['installed'] else 'Available')
            item=QListWidgetItem(f"{state} · {model['name']} · {model['gib']} GiB")
            item.setToolTip(role(model)+'\n'+state)
            item.setData(Qt.ItemDataRole.UserRole,model);self.list.addItem(item)
    def install(self):
        item=self.list.currentItem()
        if not item:return
        model=item.data(Qt.ItemDataRole.UserRole)
        try:self.watch(dict(kind="install",model=model["id"]),lambda _:self.changed())
        except Exception as error:self.error(str(error))
    def changed(self):
        self.refresh()
        if hasattr(self.owner,"refresh_local_models"):self.owner.refresh_local_models()
    def import_path(self,path):
        from ttv.models.model_library import import_model
        try:self.run_local(lambda progress,cancelled:import_model(path,progress,cancelled),self.imported)
        except Exception as error:self.error(str(error))
    def imported(self,result):
        self.changed()
        if ": " not in result:return
        path=Path(result.split(": ",1)[1])
        if "GGUF" in result:
            target="gguf:"+path.name
            for panel in (self.owner.chat_studio,self.owner.persona_studio):
                index=panel.models.findData(target)
                if index>=0:panel.models.setCurrentIndex(index)
        elif "pipeline" in result.lower():
            for panel in self.owner.image_studios:
                panel.model_dir.setText(str(path))
                for index in range(panel.pipeline_pick.count()):
                    if panel.pipeline_pick.itemData(index)=="custom:"+path.name:panel.pipeline_pick.setCurrentIndex(index);break
                panel.selected_model.setText("Selected model: "+path.name)
        elif "Lora" in result:
            for panel in self.owner.image_studios:
                panel.lora.setText(str(path))
                index=panel.adapter_pick.findData(str(path))
                if index>=0:panel.adapter_pick.setCurrentIndex(index)
        elif "Embedding" in result:
            for panel in self.owner.image_studios:
                for index in range(panel.embedding_pick.count()):
                    item=panel.embedding_pick.item(index)
                    if item.data(Qt.ItemDataRole.UserRole).get("file")==str(path):item.setCheckState(Qt.CheckState.Checked)
        self.status.setText("Imported and selected: "+str(path))
    def import_file(self):
        path,_=QFileDialog.getOpenFileName(self,"Import GGUF / checkpoint / LoRA / embedding","","Models (*.gguf *.safetensors)")
        if path:self.import_path(Path(path))
    def import_folder(self):
        path=QFileDialog.getExistingDirectory(self,"Choose complete Diffusers pipeline")
        if path:self.import_path(Path(path))


class OutputsPane(NativePane):
    def __init__(self,owner):
        super().__init__(owner,"Outputs","Finished files are saved here. Choose a different folder or open a result directly.")
        from ttv.voice.ttv_core import read_settings
        self.reasoning_toggle=QCheckBox('Show model-provided reasoning when available');self.reasoning_toggle.setChecked(bool(read_settings().get('show_model_reasoning',True)))
        self.reasoning_toggle.toggled.connect(self.set_reasoning_visibility);self.body.addWidget(self.reasoning_toggle)
        from ttv.ui.reasoning_preference import preference
        self.reasoning_preference=preference(owner)
        def synchronize(enabled):
            self.reasoning_toggle.blockSignals(True);self.reasoning_toggle.setChecked(enabled);self.reasoning_toggle.blockSignals(False)
        self.reasoning_preference.changed.connect(synchronize);synchronize(self.reasoning_preference.enabled)
        self.folder=QLineEdit();self.folder.setReadOnly(True);self.body.addWidget(self.folder)
        row=QHBoxLayout();button("Choose output folder…",self.choose,row);button("Use portable default",self.default,row);button("Refresh files",self.refresh,row);self.body.addLayout(row)
        host_row=QHBoxLayout();self.body.addLayout(host_row)
        button('Use this PC’s Desktop',self.use_desktop,host_row)
        button('Restore saved Windows output choice',self.restore_host_output,host_row)
        self.files=QListWidget();self.files.setMinimumHeight(280);self.files.itemDoubleClicked.connect(self.open_file);self.body.addWidget(self.files)
        button("Open selected file",self.open_file,self.body);self.refresh()
    def set_reasoning_visibility(self,enabled):
        self.reasoning_preference.set_enabled(enabled)
    def refresh(self):
        from ttv.core.output_paths import ensure_all,output_root
        from ttv.voice.ttv_core import read_settings
        try:
            configured=read_settings().get("output_root");ensure_all(configured);root=output_root(configured)
            self.folder.setText(str(root));self.files.clear()
            paths=sorted((p for p in root.rglob("*") if p.is_file()),key=lambda p:p.stat().st_mtime,reverse=True)[:500]
            for path in paths:
                item=QListWidgetItem(str(path.relative_to(root)));item.setData(Qt.ItemDataRole.UserRole,str(path));self.files.addItem(item)
            self.status.setText(f"{len(paths)} recent files · {root}")
        except Exception as error:self.error(str(error))
    def choose(self):
        path=QFileDialog.getExistingDirectory(self,"Choose where finished files are saved")
        if path:self.set_folder(path)
    def default(self):self.set_folder("")
    def use_desktop(self):
        from ttv.core.host_output import desktop_output
        try:self.set_folder(str(desktop_output()))
        except OSError as error:self.error(str(error))
    def restore_host_output(self):
        from ttv.core.host_output import saved_host_output
        chosen=saved_host_output()
        if chosen:self.set_folder(str(chosen))
        else:self.error('No explicit Windows-profile output choice was found. Choose a folder or use this PC’s Desktop.')
    def set_folder(self,path):
        from ttv.core.output_paths import ensure_all
        from ttv.voice.ttv_core import read_settings,save_settings
        try:
            ensure_all(path);settings=read_settings();settings["output_root"]=path;save_settings(settings);self.refresh()
        except Exception as error:self.error(str(error))
    def open_file(self,*_):
        item=self.files.currentItem()
        if item:QDesktopServices.openUrl(QUrl.fromLocalFile(item.data(Qt.ItemDataRole.UserRole)))


class MemeCanvas(QLabel):
    changed=Signal()
    def __init__(self,editor):
        super().__init__();self.editor=editor;self.setMinimumSize(280,280);self.setAlignment(Qt.AlignmentFlag.AlignCenter);self.drag=None
    def point(self,event):
        pix=self.pixmap()
        if not pix:return None
        scale=min(self.width()/pix.width(),self.height()/pix.height())
        w,h=pix.width()*scale,pix.height()*scale
        return (max(0,min(1,(event.position().x()-(self.width()-w)/2)/w)),max(0,min(1,(event.position().y()-(self.height()-h)/2)/h)))
    def mousePressEvent(self,event):
        point=self.point(event)
        if point is None:return
        if self.editor.draw.isChecked():
            stroke=dict(points=[point],color=self.editor.color,size=4);self.editor.drawings.append(stroke);self.drag=("draw",stroke,point,None)
        else:
            for image in reversed(self.editor.images):
                if image["x"]<=point[0]<=image["x"]+image["w"] and image["y"]<=point[1]<=image["y"]+image["h"]:
                    handle=abs(point[0]-(image["x"]+image["w"]))<.035 and abs(point[1]-(image["y"]+image["h"]))<.035
                    self.drag=("resize" if handle else "image",image,point,(image["x"],image["y"],image["w"],image["h"]))
                    return
            for index in range(len(self.editor.texts)-1,-1,-1):
                layer=self.editor.texts[index];half=layer.get("w",.94)/2
                if layer["x"]-half<=point[0]<=layer["x"]+half and layer["y"]<=point[1]<=layer["y"]+.18:
                    self.editor.layers.setCurrentRow(index)
                    handle=abs(point[0]-(layer["x"]+half))<.035 and abs(point[1]-(layer["y"]+.18))<.035
                    self.drag=("resize-text" if handle else "text",layer,point,(layer["x"],layer["y"],layer.get("w",.94),layer.get("size",48)))
                    return
        self.editor.preview()
    def mouseMoveEvent(self,event):
        point=self.point(event)
        if not self.drag or point is None:return
        mode,layer,start,original=self.drag
        if mode=="draw":layer["points"].append(point)
        elif mode=="resize":layer.update(w=max(.03,min(1-original[0],original[2]+point[0]-start[0])),h=max(.03,min(1-original[1],original[3]+point[1]-start[1])))
        elif mode=="resize-text":
            layer["w"]=max(.1,min(1,original[2]+2*(point[0]-start[0])))
            layer["size"]=max(8,min(200,round(original[3]*(1+4*(point[1]-start[1])))))
            self.editor.text_width.blockSignals(True);self.editor.text_width.setValue(round(layer["w"]*100));self.editor.text_width.blockSignals(False)
            self.editor.font_size.blockSignals(True);self.editor.font_size.setValue(layer["size"]);self.editor.font_size.blockSignals(False)
        else:layer.update(x=max(0,min(1,original[0]+point[0]-start[0])),y=max(0,min(1,original[1]+point[1]-start[1])))
        self.editor.preview()
    def mouseReleaseEvent(self,event):self.drag=None
    def paintEvent(self,event):
        pix=self.pixmap()
        if not pix:return super().paintEvent(event)
        scale=min(self.width()/pix.width(),self.height()/pix.height());w,h=pix.width()*scale,pix.height()*scale
        painter=QPainter(self);painter.drawPixmap(QRectF((self.width()-w)/2,(self.height()-h)/2,w,h),pix,QRectF(pix.rect()))
        left,top=(self.width()-w)/2,(self.height()-h)/2
        for index,layer in enumerate(self.editor.texts):
            painter.setPen(QPen(QColor("#ffd166" if index==self.editor.layers.currentRow() else "#aa82ef"),2))
            box=QRectF(left+(layer["x"]-layer.get("w",.94)/2)*w,top+layer["y"]*h,layer.get("w",.94)*w,.18*h)
            painter.drawRect(box)
            painter.fillRect(QRectF(box.right()-6,box.bottom()-6,12,12),QColor("#ffd166"))
        for layer in self.editor.images:
            painter.setPen(QPen(QColor("#57d9be"),2))
            box=QRectF(left+layer["x"]*w,top+layer["y"]*h,layer["w"]*w,layer["h"]*h)
            painter.drawRect(box);painter.fillRect(QRectF(box.right()-6,box.bottom()-6,12,12),QColor("#57d9be"))


class MemePane(NativePane):
    def __init__(self,owner):
        super().__init__(owner,"Meme Maker","1. Choose a photo or local template. 2. Edit captions and layers. 3. Generate PNG or JPEG. Drag captions/images; drag an image's right edge to resize it.")
        self.source=None;self.texts=[];self.images=[];self.drawings=[];self.color="#ffffff";self.outline="#000000";self.loading=False
        row=QHBoxLayout();button("Choose image…",self.choose,row);self.templates=QComboBox();row.addWidget(self.templates)
        for identifier,name in (("blank","Blank square"),("two-panel","Two panels"),("four-panel","Four panels"),("portrait","Portrait poster"),("comparison","Side by side"),("caption-bar","Caption strip")):self.templates.addItem(name,identifier)
        button("Use local template",self.use_template,row);self.body.addLayout(row)
        split=QSplitter();self.canvas=MemeCanvas(self);split.addWidget(self.canvas);controls=QWidget();form=QFormLayout(controls)
        self.layers=QListWidget();self.layers.setMaximumHeight(110);form.addRow("Text layers",self.layers)
        row=QHBoxLayout();button("Add text",self.add_text,row);button("Remove text",self.remove_text,row);form.addRow(row)
        self.caption=QPlainTextEdit();self.caption.setMaximumHeight(100);form.addRow("Caption",self.caption)
        self.font=QComboBox();self.font.addItems(["impact","arial","serif"]);form.addRow("Font",self.font)
        self.alignment=QComboBox();self.alignment.addItems(["Center","Left","Right"]);form.addRow("Text alignment",self.alignment)
        self.text_width=spin(10,100,94);form.addRow("Selected text box width %",self.text_width)
        self.line_spacing=spin(0,80,4);form.addRow("Selected line spacing",self.line_spacing)
        self.font_size=spin(8,200,48);form.addRow("Text size",self.font_size)
        row=QHBoxLayout();button("Text colour",self.choose_color,row);button("Outline colour",self.choose_outline,row);form.addRow(row)
        self.stroke=spin(0,12,3);form.addRow("Outline width",self.stroke)
        self.upper=QCheckBox("ALL CAPS");self.upper.setChecked(True);form.addRow(self.upper)
        self.width=spin(64,2000,600);form.addRow("Output width",self.width)
        self.rotation=QComboBox();self.rotation.addItems(["0","90","180","270"]);form.addRow("Rotation",self.rotation)
        self.flip=QCheckBox("Flip horizontal");self.gray=QCheckBox("Black and white");form.addRow(self.flip);form.addRow(self.gray)
        self.crop={}
        for key,label,value in (("x","Crop left %",0),("y","Crop top %",0),("w","Crop width %",100),("h","Crop height %",100)):
            field=spin(0 if key in ("x","y") else 1,100,value);self.crop[key]=field;form.addRow(label,field);field.valueChanged.connect(self.preview)
        row=QHBoxLayout();button("Add image layer…",self.overlay,row);button("Clear image layers",self.clear_images,row);form.addRow(row)
        self.draw=QCheckBox("Draw on canvas");form.addRow(self.draw);button("Clear drawing",self.clear_draw,form)
        self.format=QComboBox();self.format.addItems(["PNG","JPEG"]);form.addRow("Save format",self.format)
        split.addWidget(controls);self.body.addWidget(split)
        button("Generate meme",self.generate,self.body)
        self.layers.currentRowChanged.connect(self.select_layer);self.caption.textChanged.connect(self.update_layer)
        for control in (self.font,self.rotation,self.alignment):control.currentIndexChanged.connect(self.update_layer)
        for control in (self.font_size,self.stroke,self.width,self.text_width,self.line_spacing):control.valueChanged.connect(self.update_layer)
        for control in (self.upper,self.flip,self.gray):control.toggled.connect(self.update_layer)
    def set_source(self,asset):
        self.source=asset;self.texts=[dict(text="TOP TEXT",x=.5,y=.04,w=.94,size=48,font="impact",color="#ffffff",outline="#000000",stroke=3,uppercase=True),
            dict(text="BOTTOM TEXT",x=.5,y=.97,w=.94,size=48,font="impact",color="#ffffff",outline="#000000",stroke=3,uppercase=True,anchor="bottom")]
        self.images=[];self.drawings=[];self.refresh_layers();self.preview()
    def choose(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose meme image","","Images (*.png *.jpg *.jpeg *.webp *.bmp *.gif)")
        if path:self.import_paths([path],lambda a:self.set_source(a[0]))
    def use_template(self):
        try:self.set_source(self.service.template(self.templates.currentData()))
        except Exception as error:self.error(str(error))
    def refresh_layers(self):
        self.layers.clear();self.layers.addItems([t["text"][:35] or "Text" for t in self.texts]);self.layers.setCurrentRow(len(self.texts)-1)
    def add_text(self):
        self.texts.append(dict(text="YOUR TEXT",x=.5,y=.4,w=.9,size=48,font="impact",color=self.color,outline=self.outline,stroke=3,uppercase=True));self.refresh_layers();self.preview()
    def remove_text(self):
        i=self.layers.currentRow()
        if i>=0:self.texts.pop(i);self.refresh_layers();self.preview()
    def select_layer(self,index):
        if not 0<=index<len(self.texts):return
        self.loading=True;t=self.texts[index];self.caption.setPlainText(t["text"]);self.font.setCurrentText(t.get("font","impact"));self.font_size.setValue(t["size"])
        self.stroke.setValue(t.get("stroke",3));self.upper.setChecked(t.get("uppercase",True));self.color=t.get("color","#ffffff");self.outline=t.get("outline","#000000")
        self.alignment.setCurrentText(t.get("align","center").title());self.text_width.setValue(round(t.get("w",.94)*100));self.line_spacing.setValue(t.get("spacing",4));self.loading=False;self.canvas.update()
    def update_layer(self,*_):
        if self.loading:return
        i=self.layers.currentRow()
        if 0<=i<len(self.texts):
            self.texts[i].update(text=self.caption.toPlainText(),font=self.font.currentText(),size=self.font_size.value(),stroke=self.stroke.value(),uppercase=self.upper.isChecked(),color=self.color,outline=self.outline,align=self.alignment.currentText().lower(),w=self.text_width.value()/100,spacing=self.line_spacing.value())
            self.layers.item(i).setText(self.texts[i]["text"][:35] or "Text")
        self.preview()
    def choose_color(self):
        color=QColorDialog.getColor(QColor(self.color),self)
        if color.isValid():self.color=color.name();self.update_layer()
    def choose_outline(self):
        color=QColorDialog.getColor(QColor(self.outline),self)
        if color.isValid():self.outline=color.name();self.update_layer()
    def overlay(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose image layer","","Images (*.png *.jpg *.jpeg *.webp)")
        if path:self.import_paths([path],lambda a:self.add_overlay(a[0]))
    def add_overlay(self,asset):self.images.append(dict(asset=asset["id"],x=.1,y=.1,w=.25,h=.25));self.preview()
    def clear_images(self):self.images=[];self.preview()
    def clear_draw(self):self.drawings=[];self.preview()
    def settings(self):return dict(texts=self.texts,images=self.images,drawings=self.drawings,width=self.width.value(),rotate=int(self.rotation.currentText()),flip=self.flip.isChecked(),grayscale=self.gray.isChecked(),crop={k:f.value()/100 for k,f in self.crop.items()})
    def preview(self,*_):
        if not self.source:return
        try:
            from ttv.media.media_studio import edit_frame,open_image
            image=edit_frame(open_image(self.service.resolve(self.source["id"])),self.settings(),self.service.resolve).convert("RGBA")
            qimage=QImage(image.tobytes(),image.width,image.height,QImage.Format.Format_RGBA8888).copy()
            self.canvas.setPixmap(QPixmap.fromImage(qimage).scaled(600,600,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        except Exception as error:self.error(str(error))
    def generate(self):
        try:
            if not self.source:raise ValueError("Choose an image or local template first")
            self.watch(dict(kind="meme",source=self.source["id"],settings=self.settings(),format="jpg" if self.format.currentText()=="JPEG" else "png"))
        except Exception as error:self.error(str(error))


class GifPane(NativePane):
    def __init__(self,owner):
        super().__init__(owner,"GIF Maker","Choose images or a video, arrange frames and timing, then generate an animated GIF locally.")
        self.video=None;self.layers_settings={};self.layer_editor=None;self.movie=None
        row=QHBoxLayout();button("Add images…",self.add_images,row);button("Choose video…",self.add_video,row);button("Edit captions, overlays, drawing and crop…",self.edit_layers,row);self.body.addLayout(row)
        self.frames=QListWidget();self.frames.setMinimumHeight(140);self.body.addWidget(self.frames)
        row=QHBoxLayout();button("Move up",lambda:self.move(-1),row);button("Move down",lambda:self.move(1),row);button("Remove frame",self.remove,row)
        self.delay=spin(20,10000,200);row.addWidget(QLabel("Selected frame ms"));row.addWidget(self.delay);button("Apply delay",self.set_delay,row);self.body.addLayout(row)
        form=QFormLayout();self.controls={}
        for key,label,lo,hi,value,decimal in (("start","Clip start seconds",0,99999,0,True),("end","Clip end seconds",.1,99999,5,True),("width","Output width",64,960,480,False),
              ("fps","Maximum FPS",1,30,12,False),("speed","Speed multiplier",.1,4,1,True),("loop","Play count (0=forever)",0,65535,0,False)):
            control=spin(lo,hi,value,decimal);self.controls[key]=control;form.addRow(label,control)
        self.caption=QLineEdit();form.addRow("Top caption",self.caption)
        self.caption_start=spin(0,120,0,True);self.caption_end=spin(0,120,120,True);form.addRow("Caption start",self.caption_start);form.addRow("Caption end",self.caption_end)
        self.checks={}
        for key,label in (("reverse","Reverse"),("pingpong","Forward then backward"),("flip","Flip horizontal"),("grayscale","Black and white"),("dither","Dithering")):
            c=QCheckBox(label);c.setChecked(key=="dither");self.checks[key]=c;form.addRow(c)
        self.rotation=QComboBox();self.rotation.addItems(["0","90","180","270"]);form.addRow("Rotation",self.rotation)
        self.body.addLayout(form);button("Generate GIF",self.generate,self.body)
        self.preview_label=QLabel("Animated preview appears here after Generate GIF")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter);self.preview_label.setMinimumHeight(220)
        self.body.insertWidget(self.body.indexOf(self.frames)+1,self.preview_label)
    def add_images(self):
        paths,_=QFileDialog.getOpenFileNames(self,"Choose GIF frames","","Images (*.png *.jpg *.jpeg *.webp *.bmp *.gif)")
        if paths:self.import_paths(paths,self.received)
    def received(self,assets):
        self.video=None
        for asset in assets:
            item=QListWidgetItem(asset.get("original_name",asset["name"])+" · 200 ms");item.setData(Qt.ItemDataRole.UserRole,dict(asset=asset["id"],delay=200));self.frames.addItem(item)
    def add_video(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose video for GIF","","Videos (*.mp4 *.mov *.webm)")
        if path:self.import_paths([path],lambda a:self.set_video(a[0]))
    def set_video(self,asset):self.video=asset;self.frames.clear();self.status.setText("Video selected: "+asset.get("original_name",asset["name"]))
    def move(self,direction):
        index=self.frames.currentRow();target=index+direction
        if index>=0 and 0<=target<self.frames.count():item=self.frames.takeItem(index);self.frames.insertItem(target,item);self.frames.setCurrentRow(target)
    def remove(self):
        if self.frames.currentRow()>=0:self.frames.takeItem(self.frames.currentRow())
    def set_delay(self):
        item=self.frames.currentItem()
        if item:
            value=item.data(Qt.ItemDataRole.UserRole);value["delay"]=self.delay.value();item.setData(Qt.ItemDataRole.UserRole,value);item.setText(item.text().split(" · ")[0]+f" · {self.delay.value()} ms")
    def edit_layers(self):
        if self.video:
            def extract(progress,cancelled):
                import subprocess,imageio_ffmpeg
                root=self.service.root/"previews";root.mkdir(exist_ok=True);path=root/(uuid.uuid4().hex+".png")
                progress(.1,"Reading selected video frame")
                subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-hide_banner","-loglevel","error","-nostdin","-ss",str(self.controls["start"].value()),"-i",str(self.service.resolve(self.video["id"])),"-frames:v","1","-vf","scale=600:-2",str(path)],check=True,capture_output=True,timeout=60,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                return self.service.register(path)
            self.run_local(extract,self.show_layer_editor);return
        if not self.frames.count():self.error("Add a frame first");return
        self.show_layer_editor(self.service.public_asset(self.frames.item(0).data(Qt.ItemDataRole.UserRole)["asset"]))
    def show_layer_editor(self,asset):
        dialog=QDialog(self);dialog.setWindowTitle("GIF layer editor");dialog.resize(1040,820);layout=QVBoxLayout(dialog)
        editor=MemePane(self.owner);self.layer_editor=editor;editor.set_source(asset)
        if self.layers_settings:
            editor.texts=self.layers_settings.get("texts",[]);editor.images=self.layers_settings.get("images",[]);editor.drawings=self.layers_settings.get("drawings",[]);editor.refresh_layers();editor.preview()
        layout.addWidget(editor);button("Apply layers to GIF",dialog.accept,layout)
        if dialog.exec()==QDialog.DialogCode.Accepted:self.layers_settings=editor.settings()
        editor.cancel();self.layer_editor=None
    def generate(self):
        try:
            settings=dict(self.layers_settings,**{k:c.value() for k,c in self.controls.items()},**{k:c.isChecked() for k,c in self.checks.items()},rotate=int(self.rotation.currentText()))
            texts=list(settings.get("texts",[]))
            if self.caption.text():texts.append(dict(text=self.caption.text(),x=.5,y=.04,w=.94,size=40,font="impact",color="#ffffff",outline="#000000",stroke=3,uppercase=True))
            settings["texts"]=[dict(t,start=self.caption_start.value(),end=self.caption_end.value()) for t in texts]
            frames=[self.frames.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.frames.count())]
            sources=[self.video["id"]] if self.video else [f["asset"] for f in frames]
            settings.update(source_mode="video" if self.video else "images",delays=[f["delay"] for f in frames])
            self.watch(dict(kind="gif",sources=sources,settings=settings),self.finished_gif)
        except Exception as error:self.error(str(error))
    def finished_gif(self,result):
        if self.movie is not None:self.movie.stop();self.movie.setFileName("")
        path=self.service.resolve(result["assets"][0]["id"]);self.movie=QMovie(str(path));self.movie.setScaledSize(self.preview_label.size());self.preview_label.setMovie(self.movie);self.movie.start()


class ClonePane(NativePane):
    def __init__(self,owner):
        super().__init__(owner,"Voice Cloning","Create a reusable Chatterbox or OpenVoice reference profile with a model card, then render speech from it. Reference conditioning does not train new weights.")
        self.reference=None;self.engine=QComboBox();self.engine.addItems(["chatterbox","openvoice"]);self.body.addWidget(self.engine)
        button("Choose voice reference…",self.choose,self.body);self.reference_label=QLabel("No reference selected");self.body.addWidget(self.reference_label)
        row=QHBoxLayout();self.profile_name=QLineEdit();self.profile_name.setPlaceholderText("Reusable voice name");row.addWidget(self.profile_name,1)
        button("Save reusable voice + model card",self.save_profile,row);self.body.addLayout(row)
        row=QHBoxLayout();self.profiles=QComboBox();row.addWidget(self.profiles,1)
        button("Use saved voice",self.load_profile,row);self.body.addLayout(row)
        self.text=QPlainTextEdit();self.text.setPlaceholderText("Narration, including long-form speech");self.text.setMinimumHeight(220);self.body.addWidget(self.text)
        form=QFormLayout();self.speed=spin(.5,2,1,True);self.start=spin(0,99999,0,True);self.duration=spin(6,20,15,True)
        form.addRow("Speech speed",self.speed);form.addRow("Reference start seconds",self.start);form.addRow("Reference duration seconds",self.duration);self.body.addLayout(form)
        button("Clone and render MP3 + WAV",self.generate,self.body)
        self.refresh_profiles()
    def profile_root(self):
        from ttv.core.output_paths import output_dir
        from ttv.voice.ttv_core import read_settings
        root=output_dir("voice",read_settings().get("output_root"))/"profiles";root.mkdir(parents=True,exist_ok=True);return root
    def refresh_profiles(self):
        previous=self.profiles.currentData();self.profiles.clear();self.profiles.addItem("Choose a saved voice profile…","")
        for path in sorted(self.profile_root().glob("*/card.json")):
            try:
                card=json.loads(path.read_text(encoding="utf-8"))
                if card.get("extra",{}).get("asset_id"):self.profiles.addItem(card.get("name",path.parent.name),str(path))
            except (OSError,ValueError):continue
        index=self.profiles.findData(previous)
        if index>=0:self.profiles.setCurrentIndex(index)
    def save_profile(self):
        try:
            if not self.reference:raise ValueError("Choose a voice reference first")
            name=self.profile_name.text().strip()
            if not name:raise ValueError("Give this voice a name")
            from ttv.voice.voice_cards import build_card,write_card,find_ffmpeg
            path=self.service.resolve(self.reference)
            card=build_card(name=name,audio=path,engine=self.engine.currentText(),ffmpeg=find_ffmpeg(),
                            provenance={"source_type":"user-supplied reference recording"},extra={"asset_id":self.reference})
            card["audio"]["path"]=str(path.relative_to(self.service.root))
            location=self.profile_root()/card["id"]
            write_card(card,location);self.refresh_profiles();self.profiles.setCurrentIndex(self.profiles.findData(str(location/"card.json")))
            self.status.setText("Reusable reference voice saved: "+str(location/"card.json"))
        except Exception as error:self.error(str(error))
    def load_profile(self):
        try:
            selected=self.profiles.currentData()
            if not selected:raise ValueError("Choose a saved voice profile")
            card=json.loads(Path(selected).read_text(encoding="utf-8"))
            reference=card.get("extra",{}).get("asset_id","")
            self.service.resolve(reference)
            self.reference=reference;self.reference_label.setText(card["name"]+" · reusable reference")
            self.profile_name.setText(card["name"])
            index=self.engine.findText(card["engine"])
            if index>=0:self.engine.setCurrentIndex(index)
            self.status.setText("Loaded voice profile: "+str(selected))
        except Exception as error:self.error(str(error))
    def choose(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose voice recording","","Recordings (*.wav *.mp3 *.m4a *.flac *.ogg *.mp4 *.mov *.webm)")
        if path:self.import_paths([path],self.received)
    def received(self,assets):self.reference=assets[0]["id"];self.reference_label.setText(assets[0].get("original_name",assets[0]["name"]))
    def generate(self):
        try:
            if not self.reference:raise ValueError("Choose a reference recording first")
            self.watch(dict(kind="voice",voice=self.engine.currentText(),reference=self.reference,text=self.text.toPlainText(),speed=self.speed.value(),reference_start=self.start.value(),reference_duration=self.duration.value()))
        except Exception as error:self.error(str(error))
