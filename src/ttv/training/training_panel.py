"""Native genuine parameter training, dataset and adapter workflow."""
import json,os
from pathlib import Path
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QComboBox,QLineEdit,QPlainTextEdit,QGroupBox,QFormLayout,QHBoxLayout,QFileDialog,QLabel,QDialog,QVBoxLayout,QDialogButtonBox
from ttv.ui.native_studios import NativePane,button,spin
from ttv.training.training_data import DatasetStore
import ttv.training.model_training as backend


class TrainingPane(NativePane):
    def __init__(self,owner):
        super().__init__(owner,'Model Training','Actual LoRA/PEFT parameter updates. Retrieval and skills do not change weights. CPU defaults; compatible hardware may use CUDA.')
        self.store=DatasetStore(backend.root(self.service.root)/'datasets');self.resume=None;self.latest=None
        self.datasets=QComboBox();self.datasets.currentIndexChanged.connect(self.preview);self.body.addWidget(self.datasets)
        row=QHBoxLayout();self.body.addLayout(row)
        button('Import training data…',self.import_data,row);button('Install verified base',self.install_base,row);button('Refresh',self.refresh,row)
        editing=QHBoxLayout();self.body.addLayout(editing)
        button('New dataset…',lambda:self.edit_dataset(False),editing);button('Edit dataset copy…',lambda:self.edit_dataset(True),editing);button('Export dataset…',self.export_dataset,editing)
        self.settings_group=QGroupBox('Training settings');form=QFormLayout(self.settings_group)
        self.name=QLineEdit('Local trained adapter');form.addRow('Adapter name',self.name)
        self.steps=spin(1,100000,20);self.sequence=spin(32,2048,128);self.rank=spin(1,64,4)
        self.rate=spin(.000001,.01,.0002,True);self.rate.setDecimals(6);self.rate.setSingleStep(.00001)
        self.threads=spin(1,max(1,os.cpu_count() or 1),min(4,os.cpu_count() or 1));self.device=QComboBox();self.device.addItems(['cpu','cuda'])
        for label,field in [('Total steps',self.steps),('Sequence tokens',self.sequence),('LoRA rank',self.rank),('Learning rate',self.rate),('CPU threads',self.threads),('Device',self.device)]:form.addRow(label,field)
        note=QLabel('Initial base: Qwen2.5 0.5B Instruct, verified HF safetensors. GGUF inference files are not directly trainable. CUDA requires a compatible runtime.');note.setWordWrap(True);form.addRow(note)
        self.body.addWidget(self.settings_group)
        self.preview_text=QPlainTextEdit();self.preview_text.setReadOnly(True);self.preview_text.setMaximumHeight(180);self.body.addWidget(self.preview_text)
        row=QHBoxLayout();self.body.addLayout(row);button('Resume checkpoint…',self.choose_resume,row);button('Clear checkpoint',self.clear_resume,row)
        self.resume_label=QLabel('New training run');self.resume_label.setWordWrap(True);self.body.addWidget(self.resume_label)
        self.start_button=button('Start genuine training',self.start,self.body);self.start_button.setObjectName('primary')
        self.result=QPlainTextEdit();self.result.setReadOnly(True);self.body.addWidget(self.result)
        self.adapters=QComboBox();self.body.addWidget(self.adapters)
        row=QHBoxLayout();self.body.addLayout(row)
        button('Use adapter in chat',self.use_adapter,row);button('Import trained adapter…',self.import_adapter,row);button('Export adapter…',self.export_adapter,row);button('Open training files',self.open_training,row)
        self.refresh()
    def refresh(self):
        selected=self.datasets.currentData();self.datasets.blockSignals(True);self.datasets.clear()
        for item in self.store.list():self.datasets.addItem(f"{item['name']} · {item['examples']} examples",item['id'])
        index=self.datasets.findData(selected)
        if index>=0:self.datasets.setCurrentIndex(index)
        self.datasets.blockSignals(False);self.preview();self.adapters.clear()
        for model in backend.trained_models(self.service.root):self.adapters.addItem(model['name'],model['id'])
    def preview(self,*_):
        if not self.datasets.currentData():self.preview_text.setPlainText('Import JSONL, JSON, TXT or Markdown data. Chat examples require assistant targets.');return
        try:
            text=self.store.path(self.datasets.currentData()).read_text(encoding='utf-8');self.preview_text.setPlainText(text[:6000]+('\n[Preview only; all validated examples remain in the dataset.]' if len(text)>6000 else ''))
        except Exception as error:self.error(str(error))
    def import_data(self):
        if self.active:return
        path,_=QFileDialog.getOpenFileName(self,'Import actual training data','','Training data (*.jsonl *.json *.txt *.md)')
        if path:
            try:item=self.store.import_file(path);self.refresh();self.datasets.setCurrentIndex(self.datasets.findData(item['id']))
            except Exception as error:self.error(str(error))
    def edit_dataset(self,existing=False):
        if self.active:return
        parent=self.datasets.currentData() if existing else None
        if existing and not parent:self.status.setText('Choose a dataset to edit');return
        dialog=QDialog(self);dialog.setWindowTitle('Edit a new dataset version' if existing else 'Create training dataset');dialog.resize(760,560)
        layout=QVBoxLayout(dialog);name=QLineEdit('Edited dataset' if existing else 'My training dataset');layout.addWidget(name)
        help=QLabel('One JSON object per line. Text example: {"text":"Your training text"}. Chat example: {"prompt":"Your question","completion":"Your desired answer"}. Saving creates a new validated dataset; the original remains unchanged.');help.setWordWrap(True);layout.addWidget(help)
        editor=QPlainTextEdit();editor.setObjectName('trainingDatasetEditor');layout.addWidget(editor,1)
        if parent:editor.setPlainText(self.store.path(parent).read_text(encoding='utf-8'))
        error=QLabel();error.setWordWrap(True);layout.addWidget(error)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel);layout.addWidget(buttons)
        def save():
            try:
                records=[json.loads(line) for line in editor.toPlainText().splitlines() if line.strip()]
                item=self.store.create(records,name.text(),parent);self.refresh();self.datasets.setCurrentIndex(self.datasets.findData(item['id']))
                self.status.setText('Validated dataset saved: '+item['name']+f" · {item['examples']} examples");dialog.accept()
            except (ValueError,OSError) as problem:error.setText(str(problem))
        buttons.accepted.connect(save);buttons.rejected.connect(dialog.reject);dialog.exec()
    def export_dataset(self):
        if self.active or not self.datasets.currentData():return
        path,_=QFileDialog.getSaveFileName(self,'Export validated dataset','training-data.jsonl','Training JSONL (*.jsonl)')
        if path:
            try:
                target=Path(path)
                if target.suffix.lower()!='.jsonl':target=target.with_suffix('.jsonl')
                target.write_bytes(self.store.path(self.datasets.currentData()).read_bytes());self.status.setText('Dataset exported: '+str(target))
            except (ValueError,OSError) as error:self.error(str(error))
    def install_base(self):
        if self.active:return
        from ttv.training.training_provision import provision
        self.run_local(lambda progress,cancelled:provision(backend.base_path(),progress,cancelled),lambda _:self.status.setText('Trainable base verified. Choose data and start training.'))
    def choose_resume(self):
        if self.active:return
        path=QFileDialog.getExistingDirectory(self,'Choose a saved step checkpoint')
        if not path:return
        try:
            state=json.loads((Path(path)/'training-state.json').read_text(encoding='utf-8'));self.resume=path;self.rank.setValue(state['rank']);self.steps.setValue(max(self.steps.value(),state['step']+10));self.resume_label.setText(f"Resume step {state['step']}: {path}")
        except Exception as error:self.error(str(error))
    def clear_resume(self):
        if not self.active:self.resume=None;self.resume_label.setText('New training run')
    def start(self):
        if self.active:return
        try:
            dataset=self.store.path(self.datasets.currentData() or '')
            options=dict(steps=self.steps.value(),sequence=self.sequence.value(),rank=self.rank.value(),learning_rate=self.rate.value(),threads=self.threads.value(),device=self.device.currentText(),seed=42,base_id='qwen25-05b',resume=self.resume)
            self.run_local(lambda progress,cancelled:backend.train(self.service.root,dataset,self.name.text(),options,progress,cancelled),self.finished_training)
        except Exception as error:self.error(str(error))
    def local_done(self,result,callback):
        if isinstance(result,dict) and result.get('status')=='paused':
            self.progress.setValue(round(100*result['step']/max(1,result['steps'])));self.status.setText('Paused; checkpoint retained for resume')
            if callback:callback(result)
        else:super().local_done(result,callback)
    def finished_training(self,result):
        self.latest=result;self.result.setPlainText(json.dumps(result,indent=2));self.refresh()
        if result.get('checkpoint'):self.resume=result['checkpoint'];self.resume_label.setText('Latest checkpoint: '+self.resume)
        if result.get('status')=='completed':self.status.setText('Actual weight adaptation completed. Adapter is available in local chat; generation verification and quality are separate.')
    def use_adapter(self):
        if not self.adapters.currentData():return
        pane=self.owner.chat_studio;pane.refresh_models();index=pane.models.findData(self.adapters.currentData())
        if index<0:self.error('Install the compatible base before using this adapter');return
        pane.models.setCurrentIndex(index);self.owner.studio_tabs.setCurrentWidget(pane)
    def import_adapter(self):
        if self.active:return
        path=QFileDialog.getExistingDirectory(self,'Import an exported trained adapter')
        if path:
            try:backend.import_adapter(self.service.root,path);self.refresh()
            except Exception as error:self.error(str(error))
    def export_adapter(self):
        if not self.adapters.currentData():return
        path=QFileDialog.getExistingDirectory(self,'Choose parent folder for a new adapter export')
        if path:
            try:self.status.setText('Exported: '+str(backend.export_adapter(self.service.root,self.adapters.currentData().removeprefix('trained:'),path)))
            except Exception as error:self.error(str(error))
    def open_training(self):QDesktopServices.openUrl(QUrl.fromLocalFile(str(backend.root(self.service.root).resolve())))
