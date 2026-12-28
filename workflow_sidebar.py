"""Contextual native workflow controls, using each studio's actual widgets."""
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QStackedWidget,QToolButton
from PySide6.QtCore import QSize


class WorkflowSidebar(QStackedWidget):
    def __init__(self,owner):
        super().__init__();self.owner=owner;self.pages={}
        self.setObjectName('workflowSidebar')
    def build(self):
        owner=self.owner
        for index in range(owner.studio_tabs.count()):
            panel=owner.studio_tabs.widget(index);name=owner.studio_tabs.tabText(index)
            page=QWidget();layout=QVBoxLayout(page);layout.setContentsMargins(0,0,0,0)
            base=layout
            title=QLabel(name);title.setWordWrap(True);title.setObjectName('eyebrow');layout.addWidget(title)
            def control(label,widget):
                for mapping in ('parameter_captions','style_captions'):
                    old=getattr(panel,mapping,{}).get(widget)
                    if old is not None:old.hide()
                caption=QLabel(label);caption.setWordWrap(True);layout.addWidget(caption)
                layout.addWidget(widget);widget.setMinimumWidth(0)
            def action(label,handler):
                button=QPushButton(label);button.setObjectName('quiet');button.clicked.connect(handler);layout.addWidget(button)
            def section(label):
                key=name+'/'+label
                toggle=QToolButton();toggle.setText(label);toggle.setCheckable(True)
                expanded=owner.config.get('sidebar_sections',{}).get(key,True);toggle.setChecked(expanded)
                content=QWidget();inner=QVBoxLayout(content);inner.setContentsMargins(0,2,0,4)
                content.setVisible(expanded);base.addWidget(toggle);base.addWidget(content)
                toggle.toggled.connect(content.setVisible)
                toggle.toggled.connect(lambda value,k=key:owner.persist_sidebar_section(k,value))
                return inner
            if panel in owner.image_studios:
                panel.batch_caption.hide();panel.adapter_caption.hide()
                layout=section('Model and extensions')
                control('Image model',panel.pipeline_pick)
                layout.addWidget(panel.capability_info)
                control('Installed adapter',panel.adapter_pick)
                control('Adapter weight',panel.lora_scale)
                control('Additional SD 1.5 LoRAs · independent weights',panel.extra_adapters)
                layout=section('Generation')
                control('Mode',panel.mode);control('Steps',panel.steps);control('Sampler / scheduler',panel.sampler_pick)
                control('CFG',panel.guidance);control('Seed · -1 is random',panel.seed)
                control('Images per batch',panel.batch_count)
                panel.style_captions[panel.shape_pick].hide();control('Aspect preset',panel.shape_pick)
                layout.addWidget(panel.custom_dimensions);control('Width',panel.width_px);control('Height',panel.height_px)
                control('CPU threads',panel.cpu_threads)
                layout=section('Source and mask')
                action('Check prompt…',panel.review_prompt)
                action('Choose source image…',panel.choose_source)
                control('Denoising strength',panel.strength);control('Instruction image guidance',panel.image_guidance)
                layout.addWidget(panel.mask_path);layout.addWidget(panel.mask_button);layout.addWidget(panel.mask_blur)
                layout.addWidget(panel.paint_mask_button)
                control('Canvas expansion margins · source uses the chosen generation size',panel.outpaint_controls)
                layout=section('Output')
                control('Saved outputs this session',panel.history)
                control('Preview interval',panel.preview_interval);layout.addWidget(panel.save_intermediates)
                layout.addWidget(panel.save_metadata)
                action('Reuse selected image seed',panel.reuse_last_seed)
                action('Open selected output',panel.open_last_output)
                action('Inspect / compare / export…',panel.inspect_last_output)
                action('Reset generation defaults',panel.reset_generation_defaults)
                panel.mode_changed()
            elif panel in (owner.chat_studio,owner.persona_studio):
                control('Saved conversations',panel.saved)
                model=QLabel(panel.models.currentText());model.setWordWrap(True);layout.addWidget(model)
                panel.models.currentTextChanged.connect(model.setText)
                action('Select coding model',panel.select_coder)
                action('Edit agent.md',lambda _,p=panel:p.open_instruction('agent.md'))
                action('Edit soul.md',lambda _,p=panel:p.open_instruction('soul.md'))
            elif panel is owner.agent_studio:
                control('Saved agents',panel.saved)
                control('Agent model',panel.models);control('Approved workspace',panel.workspace)
                panel.workspace_button.setText('Choose workspace…')
                layout.addWidget(panel.workspace_button);control('Execution mode',panel.mode)
                for widget in (panel.read,panel.write,panel.edit):layout.addWidget(widget)
                layout.addWidget(panel.revoke_button)
            elif panel is owner.meme_studio:
                action('Choose image…',panel.choose);action('Add text layer',panel.add_text);action('Add image layer…',panel.overlay)
            elif panel is owner.gif_studio:
                action('Add frames…',panel.add_images);action('Import video…',panel.add_video)
            elif panel is owner.clone_studio:
                action('Choose reference…',panel.choose);action('Refresh saved voices',panel.refresh_profiles)
            elif panel is owner.models_studio:
                action('Refresh installed models',panel.refresh)
            elif panel is owner.outputs_studio:
                action('Refresh outputs',panel.refresh)
            elif panel is owner.web_studio:
                note=QLabel('Phone access is optional. Use the controls in this tab to enable or disable it.');note.setWordWrap(True);layout.addWidget(note)
            else:
                note=QLabel('Local workspace · use this studio’s creation and export controls.');note.setWordWrap(True);layout.addWidget(note)
            base.addStretch();self.pages[panel]=self.addWidget(page)
    def select(self,panel):
        if panel in self.pages:self.setCurrentIndex(self.pages[panel]);self.updateGeometry()
    def sizeHint(self):
        return self.currentWidget().sizeHint() if self.currentWidget() else QSize(190,0)
    def minimumSizeHint(self):return self.sizeHint()
