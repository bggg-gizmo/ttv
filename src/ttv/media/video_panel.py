"""Native prompt-to-temporal-diffusion MP4 workflow."""
import json,uuid
from pathlib import Path
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QComboBox,QFormLayout,QGroupBox,QPlainTextEdit,QCheckBox
from ttv.ui.native_studios import NativePane,button,spin
import ttv.media.video_backend as backend

class VideoPane(NativePane):
    def __init__(self,owner):
        super().__init__(owner,'Text to Video','Genuine AnimateDiff temporal diffusion. CPU baseline: short 4–16-frame clips; output quality and speed depend on the selected SD 1.5 base.')
        self.last=None;self.prompt=QPlainTextEdit();self.prompt.setPlaceholderText('Describe a scene and its motion, for example: a small sailboat rocking gently on a lake, soft sunset light.');self.body.addWidget(self.prompt)
        self.settings_group=QGroupBox('Temporal generation settings');form=QFormLayout(self.settings_group)
        self.models=QComboBox();self.width=spin(128,512,256);self.height=spin(128,512,256)
        self.width.setSingleStep(64);self.height.setSingleStep(64);self.frames=spin(4,16,8);self.fps=spin(1,30,4);self.seed=spin(0,2147483647,42)
        for label,field in [('Exact SD 1.5 base',self.models),('Width',self.width),('Height',self.height),('Generated frames',self.frames),('Playback FPS',self.fps),('Seed',self.seed)]:form.addRow(label,field)
        self.body.addWidget(self.settings_group);self.save_prompt=QCheckBox('Save prompt/settings JSON alongside MP4');self.body.addWidget(self.save_prompt)
        button('Install verified temporal adapter (~0.85 GiB)',self.install,self.body);button('Refresh installed bases',self.refresh,self.body)
        button('Generate temporal video',self.generate,self.body).setObjectName('primary');button('Play last MP4',self.play,self.body)
        self.refresh()
    def refresh(self):
        from ttv.models.studio_models import catalogue
        selected=self.models.currentData();self.models.clear()
        for model in catalogue():
            if model['family']=='sd15' and model['installed']:self.models.addItem(model['name'],model['id'])
        index=self.models.findData(selected)
        if index>=0:self.models.setCurrentIndex(index)
        self.status.setText('Temporal adapter ready; select an installed SD 1.5 base' if backend.installed() else 'Install the temporal adapter; existing image bases and CPU runtime are reused')
    def install(self):
        if not self.active:self.run_local(backend.install,lambda _:self.refresh())
    def generate(self):
        if self.active:return
        try:
            from ttv.core.output_paths import default_target
            from ttv.voice.ttv_core import read_settings
            options=backend.validate(dict(prompt=self.prompt.toPlainText(),base=self.models.currentData(),width=self.width.value(),height=self.height.value(),frames=self.frames.value(),fps=self.fps.value(),seed=self.seed.value()))
            target=default_target('video','TTV-temporal-'+uuid.uuid4().hex[:12]+'.mp4',read_settings().get('output_root'));sidecar=self.save_prompt.isChecked()
            def render(progress,cancelled):
                result=backend.generate(options,target,progress,cancelled)
                if sidecar:target.with_suffix('.json').write_text(json.dumps(dict(options,result=result),indent=2),encoding='utf-8')
                return result
            self.run_local(render,self.finished_video)
        except Exception as error:self.error(str(error))
    def finished_video(self,result):self.last=Path(result['output']);self.status.setText('Saved temporal MP4: '+str(self.last));self.log.appendPlainText(json.dumps(result,indent=2))
    def play(self):
        if self.last and self.last.is_file():QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.last)))
