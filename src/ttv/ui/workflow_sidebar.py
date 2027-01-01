"""Contextual native workflow controls, using each studio's actual widgets."""
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QStackedWidget,QToolButton,QSizePolicy
from PySide6.QtCore import QSize,QTimer,QEvent,Qt


class WorkflowSidebar(QStackedWidget):
    def __init__(self,owner):
        super().__init__();self.owner=owner;self.pages={}
        self.setObjectName('workflowSidebar')
        self.setSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Fixed)
        self.extent_timer=QTimer(self);self.extent_timer.setSingleShot(True)
        self.extent_timer.timeout.connect(self.refresh_extent)
    def build(self):
        owner=self.owner
        for index in range(owner.studio_tabs.count()):
            panel=owner.studio_tabs.widget(index);name=owner.studio_tabs.tabText(index)
            page=QWidget();layout=QVBoxLayout(page);layout.setContentsMargins(0,0,0,0)
            layout.setAlignment(Qt.AlignmentFlag.AlignTop);page.installEventFilter(self)
            base=layout
            image_panel=panel in owner.image_studios
            rows=[];output_buttons=[]
            title=QLabel(name);title.setWordWrap(True);title.setObjectName('eyebrow');layout.addWidget(title)
            def control(label,widget,visible=None):
                for mapping in ('parameter_captions','style_captions'):
                    old=getattr(panel,mapping,{}).get(widget)
                    if old is not None:old.hide()
                row=QWidget();inner=QVBoxLayout(row);inner.setContentsMargins(0,0,0,0);inner.setSpacing(3)
                caption=QLabel(label);caption.setWordWrap(True);inner.addWidget(caption)
                inner.addWidget(widget);layout.addWidget(row);widget.setMinimumWidth(0)
                if visible:rows.append((row,visible))
            def action(label,handler):
                button=QPushButton(label);button.setObjectName('quiet');button.clicked.connect(handler);layout.addWidget(button)
                return button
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
                from ttv.ui.sidebar_sections import SectionDeck
                deck=SectionDeck(owner,name);base.addWidget(deck);panel.sidebar_sections=deck
                def section(label,expanded=True):return deck.add_section(label,expanded)
                panel.batch_caption.hide();panel.adapter_caption.hide()
                panel.lora_weight_caption.hide();panel.embedding_caption.hide()
                layout=section('Model and extensions')
                control('Image model',panel.pipeline_pick)
                layout.addWidget(panel.model_role)
                layout.addWidget(panel.capability_info)
                layout.addWidget(panel.install)
                control('Custom model folder',panel.model_dir);layout.addWidget(panel.model_folder_button)
                control('Conditioning · SD 1.5 LoRA',panel.adapter_pick,lambda p=panel:p.adapter_pick.isEnabled())
                control('Local LoRA file',panel.lora,lambda p=panel:p.lora.isEnabled());layout.addWidget(panel.lora_file_button)
                control('Adapter weight',panel.lora_scale,lambda p=panel:p.lora_scale.isEnabled())
                control('Additional SD 1.5 LoRAs · independent weights',panel.extra_adapters,lambda p=panel:p.extra_adapters.isEnabled())
                control('Textual inversion · use its token in the prompt',panel.embedding_pick,lambda p=panel:p.embedding_pick.isEnabled())
                layout=section('Generation')
                control('Mode',panel.mode);control('Sampling preset',panel.look,lambda p=panel:p.look.isEnabled())
                control('Steps',panel.steps,lambda p=panel:p.steps.isEnabled());control('Sampler / scheduler',panel.sampler_pick,lambda p=panel:p.sampler_pick.isEnabled())
                control('Guidance / CFG',panel.guidance,lambda p=panel:p.guidance.isEnabled());control('Seed · -1 is random',panel.seed)
                control('Images per batch',panel.batch_count)
                control('Resolution preset',panel.size)
                panel.style_captions[panel.shape_pick].hide();control('Aspect preset',panel.shape_pick)
                layout.addWidget(panel.custom_dimensions);control('Width',panel.width_px,lambda p=panel:p.custom_dimensions.isChecked());control('Height',panel.height_px,lambda p=panel:p.custom_dimensions.isChecked())
                control('CPU threads',panel.cpu_threads)
                control('GIF frames per second',panel.fps,lambda p=panel:p.mode.currentData()=='unremember')
                control('Unremembering method',panel.unmem_method,lambda p=panel:p.mode.currentData()=='unremember')
                control('Forget depth',panel.unmem_depth,lambda p=panel:p.mode.currentData()=='unremember')
                action('Check prompt / request…',panel.review_prompt)
                layout=section('Style and camera',False)
                for label,key in [('Art style','style'),('Style mixing','mix'),('Photo style','photo'),('Camera','camera'),('Film stock','film'),('Lighting','light'),('Shot','shot'),('Colour','color'),('Effect','effect')]:control(label,getattr(panel,key+'_pick'))
                layout=section('Source and mask')
                layout.addWidget(panel.pick);panel.filename.setWordWrap(True);layout.addWidget(panel.filename)
                layout.addWidget(panel.preserve_subject)
                control('Denoising strength',panel.strength,lambda p=panel:p.strength.isEnabled());control('Instruction image guidance',panel.image_guidance,lambda p=panel:p.image_guidance.isEnabled())
                source_presets=QWidget();presets=QVBoxLayout(source_presets);presets.setContentsMargins(0,0,0,0)
                for button in panel.preserve_buttons:presets.addWidget(button)
                control('Source retention presets',source_presets,lambda p=panel:p.mode.currentData()=='edit' and p.strength.isEnabled())
                layout.addWidget(panel.mask_path);layout.addWidget(panel.mask_button);layout.addWidget(panel.mask_blur)
                layout.addWidget(panel.paint_mask_button)
                layout.addWidget(panel.focus_mask)
                control('Canvas expansion margins · source uses the chosen generation size',panel.outpaint_controls,lambda p=panel:p.mode.currentData()=='outpaint')
                layout=section('Output')
                control('Saved outputs this session',panel.history,lambda p=panel:p.history.count()>0)
                control('Preview interval',panel.preview_interval,lambda p=panel:p.preview_interval.isEnabled());layout.addWidget(panel.save_intermediates)
                layout.addWidget(panel.save_metadata)
                output_buttons.extend([action('Reuse image seed',panel.reuse_last_seed),action('Open output',panel.open_last_output),action('Inspect / export…',panel.inspect_last_output)])
                action('Reset generation',panel.reset_generation_defaults)
                def refresh(p=panel,d=deck,entries=rows,buttons=output_buttons):
                    for row,predicate in entries:row.setVisible(bool(predicate()))
                    d.sections['Source and mask'][0].setVisible(p.mode.currentData()!='text')
                    p.lora_file_button.setVisible(p.lora.isEnabled())
                    p.save_intermediates.setVisible(p.preview_interval.isEnabled())
                    for button in buttons:button.setEnabled(bool(getattr(p,'last_output',None)))
                panel.sidebar_refresh=refresh
                panel.custom_dimensions.toggled.connect(panel.refresh_sidebar_layout)
                panel.mode_changed()
                panel.organize_workspace()
            elif panel in (owner.chat_studio,owner.persona_studio):
                control('Saved conversations',panel.saved)
                model=QLabel(panel.models.currentText());model.setWordWrap(True);layout.addWidget(model)
                panel.models.currentTextChanged.connect(model.setText)
                action('Select coding model',panel.select_coder)
                for widget in (panel.thinking_toggle,panel.reasoning_toggle,panel.routing,panel.unrestricted):layout.addWidget(widget)
                control('Chat component scale',panel.ui_scale)
                action('Reset 50/50 split',panel.reset_chat_split)
                layout.addWidget(panel.knowledge_button)
                action('Edit agent.md',lambda _,p=panel:p.open_instruction('agent.md'))
                action('Edit soul.md',lambda _,p=panel:p.open_instruction('soul.md'))
            elif panel is owner.agent_studio:
                control('Saved agents',panel.saved)
                control('Agent model',panel.models);control('Approved workspace',panel.workspace)
                panel.workspace_button.setText('Choose workspace…')
                layout.addWidget(panel.workspace_button);control('Execution mode',panel.mode)
                for widget in (panel.read,panel.write,panel.edit,panel.execute,panel.browser):layout.addWidget(widget)
                layout.addWidget(panel.browser_install)
                layout.addWidget(panel.inference_settings)
                layout.addWidget(panel.command_scope_note)
                layout.addWidget(panel.knowledge_button)
                layout.addWidget(panel.revoke_button)
            elif panel is owner.meme_studio:
                action('Choose image…',panel.choose);action('Add text layer',panel.add_text);action('Add image layer…',panel.overlay)
            elif panel is owner.gif_studio:
                action('Add frames…',panel.add_images);action('Import video…',panel.add_video)
            elif panel is owner.clone_studio:
                action('Choose reference…',panel.choose);action('Refresh saved voices',panel.refresh_profiles)
            elif panel is owner.models_studio:
                action('Refresh installed models',panel.refresh)
            elif panel is getattr(owner,'training_studio',None):
                layout.addWidget(panel.settings_group)
                action('Refresh datasets / adapters',panel.refresh)
            elif panel is getattr(owner,'video_studio',None):
                layout.addWidget(panel.settings_group)
                action('Refresh SD 1.5 bases',panel.refresh)
                action('Install temporal adapter',panel.install)
            elif panel is owner.outputs_studio:
                action('Refresh outputs',panel.refresh)
            elif panel is owner.web_studio:
                note=QLabel('Phone access is optional. Use the controls in this tab to enable or disable it.');note.setWordWrap(True);layout.addWidget(note)
            else:
                note=QLabel('Local workspace · use this studio’s creation and export controls.');note.setWordWrap(True);layout.addWidget(note)
            self.pages[panel]=self.addWidget(page)
    def select(self,panel):
        if panel in self.pages:
            self.setCurrentIndex(self.pages[panel]);self.refresh_extent();self.extent_timer.start(0)
    def refresh_extent(self):
        page=self.currentWidget()
        if page is None:return
        layout=page.layout();width=max(1,self.width())
        height=layout.totalHeightForWidth(width) if layout.hasHeightForWidth() else layout.sizeHint().height()
        if height<0:height=layout.sizeHint().height()
        height=max(1,height)
        if self.minimumHeight()!=height or self.maximumHeight()!=height:self.setFixedHeight(height)
    def eventFilter(self,watched,event):
        if watched is self.currentWidget() and event.type()==QEvent.Type.LayoutRequest:self.extent_timer.start(0)
        return super().eventFilter(watched,event)
    def resizeEvent(self,event):
        super().resizeEvent(event);self.extent_timer.start(0)
    def sizeHint(self):
        return self.currentWidget().sizeHint() if self.currentWidget() else QSize(190,0)
    def minimumSizeHint(self):return QSize(0,self.minimumHeight())
