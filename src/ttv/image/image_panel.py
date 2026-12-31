"""Image Studio controls for local still-image editing."""
import os
import time
from pathlib import Path
from datetime import datetime

from PySide6.QtCore import Qt, QThread, Signal, QTimer, QUrl
from PySide6.QtGui import QPixmap, QDesktopServices
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QTextEdit, QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox, QProgressBar,
    QGridLayout,QListWidget,QListWidgetItem,QCheckBox,QPlainTextEdit,
    QMessageBox, QScrollArea,QSplitter,QSizePolicy)

from ttv.image.image_engine import image_ready, install_image_engine, generate_image, unremember_image


class ImagePreview(QLabel):
    def set_preview(self,pixmap):
        self.original=pixmap;self.fit_image()
    def fit_image(self):
        original=getattr(self,'original',None)
        if original is not None and not original.isNull():
            self.setPixmap(original.scaled(self.contentsRect().size(),Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
    def resizeEvent(self,event):
        super().resizeEvent(event);self.fit_image()


class ImageJob(QThread):
    update = Signal(float, str)
    success = Signal(str)
    failure = Signal(str)
    cancelled = Signal()

    def __init__(self, settings=None, mode="generate"):
        super().__init__()
        self.settings = settings
        self.mode = mode

    def run(self):
        try:
            if self.mode=='install-model':
                from ttv.models.studio_models import install
                install(self.settings['id'],self.update.emit,self.isInterruptionRequested)
                self.success.emit('')
            elif self.settings is None:
                install_image_engine(self.update.emit, self.isInterruptionRequested)
                self.success.emit("")
            elif self.mode == "unremember":
                unremember_image(**self.settings, progress=self.update.emit,
                                 cancelled=self.isInterruptionRequested)
                self.success.emit(str(self.settings["gif"]))
            else:
                generate_image(**self.settings, progress=self.update.emit,
                               cancelled=self.isInterruptionRequested)
                self.success.emit(str(self.settings["output"]))
        except InterruptedError:
            self.cancelled.emit()
        except Exception as error:
            self.failure.emit(str(error))


class ImageStudio(QScrollArea):
    def __init__(self, parent=None, workflow_id='image', default_mode='text'):
        super().__init__(parent)
        self.workflow_id=workflow_id
        self.output_seeds={};self.output_sources={};self.last_seed=None
        self.setWidgetResizable(True)
        self.source = None
        self.job = None
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 24, 24, 24)
        title = QLabel("Image Studio")
        title.setObjectName("heading")
        layout.addWidget(title)
        note = QLabel("Create or edit images locally on CPU. Choose a bundled SD or FLUX model below. SD 1.5 supports its own LoRAs; FLUX 4B uses a separate CPU runtime and reference editing.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.status = QLabel("Local CPU model: " + ("ready" if image_ready() else "setup required"))
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.install = QPushButton("Install / repair model")
        self.install.clicked.connect(self.install_model)
        layout.addWidget(self.install)
        self.mode = QComboBox()
        self.mode.addItem("Text → image", "text")
        self.mode.addItem("Image → image", "edit")
        self.mode.addItem('Masked image editing','masked')
        self.mode.addItem('Expand canvas / outpaint','outpaint')
        self.mode.addItem("Unremembering photograph", "unremember")
        layout.addWidget(self.mode)
        batch_row = QHBoxLayout()
        self.batch_caption=QLabel("Images per batch");batch_row.addWidget(self.batch_caption)
        self.batch_count = QSpinBox()
        self.batch_count.setRange(1, 6)
        batch_row.addWidget(self.batch_count)
        batch_row.addStretch()
        layout.addLayout(batch_row)
        from ttv.image.style_library import (ART_STYLES, MIX_STYLES, SHOT_TYPES, COLORS, EFFECTS, SHAPES,
                                   PHOTO_STYLES, CAMERAS, FILM_STOCKS, LIGHTING)
        style_row = QGridLayout()
        self.style_captions={}
        style_row.setHorizontalSpacing(10)
        def _pick(label, entries, placeholder, row=None):
            box = QComboBox()
            box.addItem(placeholder, "")
            for entry in entries:
                box.addItem(entry.name if hasattr(entry, "name") else entry[0],
                            entry.name if hasattr(entry, "name") else entry[0])
            group = QVBoxLayout()
            caption=QLabel(label);self.style_captions[box]=caption;group.addWidget(caption)
            group.addWidget(box)
            target = row if row is not None else style_row
            if isinstance(target, QGridLayout):
                target.addLayout(group, len(getattr(target, "_ttv_cells", [])) // 3 % 2,
                                 len(getattr(target, "_ttv_cells", [])) % 3)
                target._ttv_cells = getattr(target, "_ttv_cells", []) + [label]
            else:
                target.addLayout(group)
            return box
        self.shot_pick = _pick("Shot", SHOT_TYPES, "No shot")
        self.color_pick = _pick("Colour", COLORS, "No colour")
        self.effect_pick = _pick("Effect", EFFECTS, "No effect")
        self.style_pick = _pick("Art style", ART_STYLES, "No style")
        self.mix_pick = _pick("Style mixing", MIX_STYLES, "Not mix")
        self.shape_pick = _pick("Shape", SHAPES, "Square 512x512")
        self.shape_pick.insertItem(1,'Match source proportions','__source__')
        if default_mode=='edit':self.shape_pick.setCurrentIndex(1)
        layout.addLayout(style_row)
        # Photographic dials. Every one defaults to "none": nothing is appended to
        # the user's prompt unless they choose it, and a choice that merely repeats
        # words already in the prompt is dropped by compose().
        photo_row = QHBoxLayout()
        self.photo_pick = _pick("Photo style", PHOTO_STYLES, "No photo style", photo_row)
        self.camera_pick = _pick("Camera", CAMERAS, "No camera", photo_row)
        self.film_pick = _pick("Film", FILM_STOCKS, "No film", photo_row)
        self.light_pick = _pick("Light", LIGHTING, "No lighting", photo_row)
        layout.addLayout(photo_row)
        from ttv.voice.ttv_core import read_settings
        saved = read_settings()
        options=saved.get('image_workflows',{}).get(self.workflow_id,{})
        self.saved_workspace_sizes=options.get('workspace_sizes',[200,330,150])
        for old,new in [('image_prompt','prompt'),('image_negative','negative'),('image_look','look'),('image_model_dir','model_dir'),('image_lora','lora')]:
            if new in options:saved[old]=options[new]
        self.model_dir = QLineEdit(saved.get("image_model_dir", ""))
        self.model_dir.setPlaceholderText("Bundled DreamShaper 8 (or select a local SD 1.5 Diffusers folder)")
        model_pick = QPushButton("Choose model folder…")
        self.model_folder_button=model_pick
        model_pick.clicked.connect(lambda: self.choose_asset(self.model_dir, True))
        model_row = QHBoxLayout()
        model_row.addWidget(self.model_dir, 1)
        model_row.addWidget(model_pick)
        layout.addLayout(model_row)
        self.pipeline_pick = QComboBox()
        self.populate_model_choices()
        self.pipeline_pick.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.pipeline_pick.setMinimumContentsLength(18);self.pipeline_pick.view().setMinimumWidth(560)
        self.pipeline_pick.currentIndexChanged.connect(self.choose_pipeline)
        layout.addWidget(self.pipeline_pick)
        self.selected_model = QLabel("Selected model: DreamShaper 8 (default)")
        layout.addWidget(self.selected_model)
        self.model_role=QLabel();self.model_role.setWordWrap(True);layout.addWidget(self.model_role)
        self.lora = QLineEdit(saved.get("image_lora", ""))
        self.lora.setPlaceholderText("Optional local SD 1.5 LoRA .safetensors")
        lora_pick = QPushButton("Choose LoRA…")
        self.lora_file_button=lora_pick
        lora_pick.clicked.connect(lambda: self.choose_asset(self.lora, False))
        self.lora_scale = QDoubleSpinBox()
        self.lora_scale.setRange(0, 2)
        self.lora_scale.setSingleStep(.1)
        self.lora_scale.setValue(1.)
        lora_row = QHBoxLayout()
        lora_row.addWidget(self.lora, 1)
        lora_row.addWidget(lora_pick)
        self.lora_weight_caption=QLabel('Weight');lora_row.addWidget(self.lora_weight_caption)
        lora_row.addWidget(self.lora_scale)
        layout.addLayout(lora_row)
        # Every adapter sitting in the engine's lora folder, so a downloaded LoRA
        # is one click away instead of a trip through a file dialog.
        adapters = self.installed_loras()
        adapter_row = QHBoxLayout()
        self.adapter_caption=QLabel("Installed adapters");adapter_row.addWidget(self.adapter_caption)
        self.adapter_pick = QComboBox()
        self.adapter_pick.addItem("No LoRA (base model)", "")
        for path in adapters:
            self.adapter_pick.addItem(path.stem, str(path))
        self.adapter_pick.currentIndexChanged.connect(
            lambda: self.lora.setText(self.adapter_pick.currentData() or ""))
        self.lora.textChanged.connect(self.sync_adapter_selection)
        adapter_row.addWidget(self.adapter_pick, 1)
        layout.addLayout(adapter_row)
        from ttv.image.image_adapter_controls import AdapterStack
        self.extra_adapters=AdapterStack(self.installed_loras)
        for entry in options.get('adapters',[]):self.extra_adapters.add_row(entry)
        layout.addWidget(self.extra_adapters)
        selected_adapter=self.adapter_pick.findData(self.lora.text().strip())
        if selected_adapter>=0:self.adapter_pick.setCurrentIndex(selected_adapter)
        self.embedding_pick=QListWidget();self.embedding_pick.setMaximumHeight(95)
        self.embedding_caption=QLabel('Textual inversion embeddings · include the displayed token in your prompt')
        layout.addWidget(self.embedding_caption)
        layout.addWidget(self.embedding_pick)
        self.refresh_embeddings()
        self.save_metadata = QCheckBox("Save prompt and settings as JSON beside each image")
        layout.addWidget(self.save_metadata)
        self.mask_path=QLineEdit();self.mask_path.setReadOnly(True);self.mask_path.setPlaceholderText('White edits; black preserves the source')
        self.mask_button=QPushButton('Choose edit mask…');self.mask_button.clicked.connect(self.choose_mask)
        self.paint_mask_button=QPushButton('Paint / edit mask…');self.paint_mask_button.clicked.connect(self.paint_mask)
        layout.addWidget(self.mask_path);layout.addWidget(self.mask_button)
        layout.addWidget(self.paint_mask_button)
        self.mask_blur=QDoubleSpinBox();self.mask_blur.setRange(0,64);self.mask_blur.setSuffix(' px feather');layout.addWidget(self.mask_blur)
        self.focus_mask=QCheckBox('Focus Mage on the selected area');self.focus_mask.setToolTip('Give Mage a cropped reference around the painted area, then return it to the original canvas. Pixels outside the effective mask stay protected.');layout.addWidget(self.focus_mask)
        self.outpaint_controls=QWidget();margin_layout=QGridLayout(self.outpaint_controls);margin_layout.setContentsMargins(0,0,0,0)
        self.outpaint_margins={}
        for index,side in enumerate(('left','top','right','bottom')):
            field=QSpinBox();field.setRange(0,512);field.setSingleStep(8);field.setValue(64);field.setSuffix(' px')
            margin_layout.addWidget(QLabel(side.title()),index//2*2,index%2);margin_layout.addWidget(field,index//2*2+1,index%2)
            self.outpaint_margins[side]=field
        layout.addWidget(self.outpaint_controls)
        self.cpu_threads=QSpinBox();self.cpu_threads.setRange(1,max(1,os.cpu_count() or 1));self.cpu_threads.setValue(max(1,min(7,(os.cpu_count() or 4)-1)))
        self.custom_dimensions=QCheckBox('Use custom width and height')
        self.width_px=QSpinBox();self.height_px=QSpinBox()
        for field in (self.width_px,self.height_px):field.setRange(64,1024);field.setSingleStep(8);field.setValue(512)
        self.custom_dimensions.toggled.connect(self.width_px.setEnabled);self.custom_dimensions.toggled.connect(self.height_px.setEnabled)
        self.width_px.setEnabled(False);self.height_px.setEnabled(False)
        for widget in (self.cpu_threads,self.custom_dimensions,self.width_px,self.height_px):layout.addWidget(widget)
        self.capability_info=QLabel();self.capability_info.setWordWrap(True);layout.addWidget(self.capability_info)
        self.preview_interval=QSpinBox();self.preview_interval.setRange(0,60);self.preview_interval.setSpecialValueText('Off');self.preview_interval.setSuffix(' steps')
        self.save_intermediates=QCheckBox('Save actual intermediate frames')
        layout.addWidget(self.preview_interval);layout.addWidget(self.save_intermediates)
        self.sampler_pick=QComboBox()
        for label,value in [('DPM++ 2M Karras','dpmpp2m'),('Euler','euler'),('Euler ancestral','euler_a'),('LCM · requires compatible adapter','lcm')]:self.sampler_pick.addItem(label,value)
        self.sampler_pick.currentIndexChanged.connect(lambda:self.set_sampler())
        layout.addWidget(self.sampler_pick)
        self.pick = QPushButton("Choose source image…")
        self.pick.clicked.connect(self.choose_source)
        layout.addWidget(self.pick)
        self.filename = QLabel("No source image selected")
        layout.addWidget(self.filename)
        self.preview = ImagePreview()
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumHeight(260)
        layout.addWidget(self.preview)
        self.history=QListWidget();self.history.setMaximumHeight(95);self.history.currentItemChanged.connect(self.select_history);layout.addWidget(self.history)
        layout.addWidget(QLabel("Describe the result you want"))
        from ttv.image.image_edit_widgets import ProgressivePrompt,EDIT_EXAMPLES
        self.edit_workflow=QWidget();flow=QVBoxLayout(self.edit_workflow);flow.setContentsMargins(0,0,0,0)
        self.edit_workflow.setMinimumHeight(96)
        tools=QHBoxLayout();self.edit_source_action=QPushButton('1 · Choose image…');self.edit_source_action.clicked.connect(self.choose_source);tools.addWidget(self.edit_source_action)
        self.edit_intent=QComboBox()
        for key,(name,example) in EDIT_EXAMPLES.items():self.edit_intent.addItem(name,key)
        tools.addWidget(QLabel('2 · Edit type'));tools.addWidget(self.edit_intent,1)
        self.edit_region_action=QPushButton('Paint edit area…');self.edit_region_action.clicked.connect(self.paint_mask);tools.addWidget(self.edit_region_action)
        for control in (self.edit_source_action,self.edit_region_action,self.edit_intent):control.setMinimumHeight(40)
        self.edit_source_action.setMinimumWidth(170);self.edit_region_action.setMinimumWidth(155)
        flow.addLayout(tools);self.edit_help=QLabel();self.edit_help.setWordWrap(True);flow.addWidget(self.edit_help)
        self.edit_workflow.setVisible(self.workflow_id=='image-edit');layout.addWidget(self.edit_workflow)
        self.prompt = ProgressivePrompt() if self.workflow_id=='image-edit' or default_mode=='edit' else QTextEdit()
        if isinstance(self.prompt,ProgressivePrompt):self.prompt.set_example(EDIT_EXAMPLES['describe'][1])
        else:self.prompt.setPlaceholderText('For example: turn this portrait into a watercolor illustration')
        self.prompt.setMaximumHeight(110)
        layout.addWidget(self.prompt)
        self.check_prompt = QPushButton("Check prompt…")
        self.check_prompt.setObjectName("secondary")
        self.check_prompt.setToolTip("Flag wording this model tends to misread. Nothing is changed unless you accept it.")
        self.check_prompt.clicked.connect(self.review_prompt)
        layout.addWidget(self.check_prompt)
        self.save_prompt_button=QPushButton('Save prompt JSON…');self.save_prompt_button.clicked.connect(self.save_prompt_json);layout.addWidget(self.save_prompt_button)
        self.negative = QLineEdit()
        self.negative.setPlaceholderText("Optional negative prompt")
        layout.addWidget(self.negative)
        self.preserve_subject=QCheckBox('Preserve subject and composition')
        self.preserve_subject.setChecked(True)
        self.preserve_subject.setToolTip('Adds a preservation instruction to native reference editors; requested changes still take precedence. This is not an identity guarantee.')
        layout.addWidget(self.preserve_subject)
        controls = QGridLayout()
        controls.setHorizontalSpacing(10)
        self.strength = QDoubleSpinBox()
        self.strength.setRange(.1, .95)
        self.strength.setSingleStep(.05)
        self.strength.setValue(.35)
        self.steps = QSpinBox()
        self.steps.setRange(4, 60)
        self.steps.setValue(20)
        self.guidance = QDoubleSpinBox()
        self.guidance.setRange(1, 15)
        self.guidance.setValue(7)
        self.image_guidance = QDoubleSpinBox()
        self.image_guidance.setRange(1, 3)
        self.image_guidance.setSingleStep(.1)
        self.image_guidance.setValue(1.5)
        self.image_guidance.setToolTip("InstructPix2Pix: higher values preserve more of the source image")
        self.seed = QSpinBox()
        self.seed.setRange(-1, 2**31 - 1)
        self.seed.setSpecialValueText("Random")
        self.seed.setValue(-1)
        self.size = QComboBox()
        for label, edge in (("256 · fastest",256),("384 · quick",384),("512 · standard",512),
                            ("640 · large",640),("768 · detailed",768)):
            self.size.addItem(label,edge)
        self.size.setCurrentIndex(2)
        self.fps = QSpinBox()
        self.fps.setRange(2, 30)
        self.fps.setValue(8)
        self.unmem_depth = QSpinBox()
        self.unmem_depth.setRange(10, 95)
        self.unmem_depth.setValue(50)
        self.unmem_depth.setSuffix(" %")
        self.unmem_depth.setToolTip(
            "How far back into the render the unremembering goes. Lower keeps only the "
            "steps where the face still exists, so the whole sequence is the photo "
            "fading rather than the end of it being flat noise.")
        self.unmem_method = QComboBox()
        self.unmem_method.addItem("Remembered steps, played back", "capture")
        self.unmem_method.addItem("Fading memory · fewer steps each frame", "ladder")
        self.unmem_method.addItem("Same photo, re-remembered wrong (chain)", "drift")
        self.unmem_method.setToolTip(
            "Remembered steps: the real denoising steps of one render, played in reverse. "
            "Fading memory: separate complete renders, each given fewer steps to remember with.")
        self.parameter_captions={}
        for position, (label, widget) in enumerate((("Change strength", self.strength),
                                                    ("Steps", self.steps),
                                                    ("Guidance", self.guidance),
                                                    ("Instruction image guidance", self.image_guidance),
                                                    ("Seed", self.seed),
                                                    ("Max edge", self.size),
                                                    ("GIF fps", self.fps),
                                                    ("Unremembering", self.unmem_method),
                                                    ("Forget depth", self.unmem_depth))):
            group = QVBoxLayout()
            caption=QLabel(label);self.parameter_captions[widget]=caption;group.addWidget(caption)
            group.addWidget(widget)
            # Two rows of three: a single row clipped "GIF fps" off the right edge.
            controls.addLayout(group, position // 3, position % 3)
        layout.addLayout(controls)
        source_row=QHBoxLayout();source_row.addWidget(QLabel("Keep source:"))
        self.preserve_buttons=[]
        for label,value in (("Strongly · 0.20",.20),("Balanced · 0.35",.35),("Loose · 0.65",.65)):
            preset=QPushButton(label);preset.clicked.connect(lambda _,v=value:self.strength.setValue(v))
            source_row.addWidget(preset);self.preserve_buttons.append(preset)
        layout.addLayout(source_row)
        looks = QHBoxLayout()
        looks.addWidget(QLabel("Look"))
        self.look = QComboBox()
        # Photographic looks use DPM++ 2M Karras at a size SD 1.5 can resolve.
        # The uncanny look is the old-model flavour on purpose: Euler Ancestral
        # at low steps and no photo negative, which is what produced it.
        for label, edge, step_count, preset_fps, scheduler, photo in (
                ("Turbo · 512 / 6 steps (LCM-LoRA)", 512, 6, None, "lcm", True),
                ("Photo · 512 / 22 steps", 512, 22, None, "dpmpp2m", True),
                ("Photo HQ · 640 / 28 steps", 640, 28, None, "dpmpp2m", True),
                ("Uncanny · 512 / 10 steps (old SD look)", 512, 10, None, "euler_a", False),
                ("Draft · 256 / 6 steps", 256, 6, None, "dpmpp2m", False),
                ("Forget a face · 384 / 40 steps", 384, 40, 3, "dpmpp2m", False)):
            self.look.addItem(label, (edge, step_count, preset_fps, scheduler, photo))
        self.look.currentIndexChanged.connect(self.apply_look)
        self.look.currentIndexChanged.connect(self.sync_sampler)
        self.apply_look()  # the shown look must be the applied look from the first render
        looks.addWidget(self.look, 1)
        layout.addLayout(looks)
        self.render = QPushButton("Generate image…")
        self.render.clicked.connect(self.generate)
        layout.addWidget(self.render)
        self.persona_button = QPushButton("Use this image · persona / chat")
        self.persona_button.setEnabled(False)
        self.persona_button.clicked.connect(lambda: self.window().web_studio.open("personas", getattr(self,"last_output",None)))
        layout.addWidget(self.persona_button)
        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        self.progress_log=QPlainTextEdit();self.progress_log.setReadOnly(True)
        self.progress_log.setMaximumHeight(125);self.progress_log.setPlaceholderText("Generation steps and saved paths appear here")
        layout.addWidget(self.progress_log)
        self.cancel = QPushButton("Cancel image task")
        self.cancel.setEnabled(False)
        self.cancel.clicked.connect(lambda: self.job.requestInterruption() if self.job else None)
        layout.addWidget(self.cancel)
        layout.addWidget(QLabel("Local CPU inference · PNG export"))
        layout.addStretch()
        self.setWidget(content)
        self.mode.currentIndexChanged.connect(self.mode_changed)
        self.mode_changed()
        self.restore_draft(saved)
        self.sync_adapter_selection()
        saved_path = self.model_dir.text().strip()
        if saved_path:
            for index in range(1,self.pipeline_pick.count()):
                from ttv.models.studio_models import model_path
                model_id=self.pipeline_pick.itemData(index)
                if model_id and not str(model_id).startswith("custom:") and str(model_path(model_id)).casefold()==saved_path.casefold():
                    self.pipeline_pick.setCurrentIndex(index)
                    break
            self.selected_model.setText("Selected model: "+self.pipeline_pick.currentText() if self.pipeline_pick.currentIndex() else "Selected custom folder: "+saved_path)
        elif self.pipeline_pick.count()>1:
            default_index=self.pipeline_pick.findData('dreamshaper-8')
            self.pipeline_pick.setCurrentIndex(default_index if default_index>=0 else 1)
        self.mode.setCurrentIndex(max(0,self.mode.findData(options.get('mode',default_mode))))
        self.option_fields={'steps':self.steps,'guidance':self.guidance,'strength':self.strength,'seed':self.seed,
                            'batch_count':self.batch_count,'mask_blur':self.mask_blur,'cpu_threads':self.cpu_threads,
                            'width':self.width_px,'height':self.height_px,'image_guidance':self.image_guidance,'lora_scale':self.lora_scale,'preview_interval':self.preview_interval}
        self.option_fields.update({'outpaint_'+side:field for side,field in self.outpaint_margins.items()})
        for key,field in self.option_fields.items():
            if key in options:field.setValue(options[key])
        self.custom_dimensions.setChecked(bool(options.get('custom_dimensions',False)))
        self.save_metadata.setChecked(bool(options.get('save_metadata',False)))
        self.save_intermediates.setChecked(bool(options.get('save_intermediates',False)))
        self.preserve_subject.setChecked(bool(options.get('preserve_subject',True)))
        self.focus_mask.setChecked(bool(options.get('focus_mask',False)))
        self.mask_path.setText(options.get('mask',''))
        if options.get('source'):
            self.source=Path(options['source']);self.filename.setText(str(self.source))
        if options.get('scheduler'):self.scheduler=options['scheduler']
        self.option_combos={key:getattr(self,key+'_pick') for key in ('shape','shot','color','effect','style','mix','photo','camera','film','light')}
        for key,field in self.option_combos.items():
            value=options.get(key)
            if key=='shape' and default_mode=='edit' and value=='':value='__source__'
            index=field.findData(value)
            if index>=0:field.setCurrentIndex(index)
        self.edit_intent.setCurrentIndex(max(0,self.edit_intent.findData(options.get('edit_intent','describe'))))
        self.edit_intent.currentIndexChanged.connect(self.apply_edit_intent)
        self.apply_edit_intent(configure=False)
        self.mode_changed()
        self.draft_timer=QTimer(self);self.draft_timer.setSingleShot(True);self.draft_timer.timeout.connect(self.save_draft)
        def schedule(*_):self.draft_timer.start(400)
        for field in self.option_fields.values():field.valueChanged.connect(schedule)
        for field in (self.prompt,self.negative,self.model_dir,self.lora,self.mask_path):field.textChanged.connect(schedule)
        for field in (self.mode,self.look,self.sampler_pick,*self.option_combos.values()):field.currentIndexChanged.connect(schedule)
        self.custom_dimensions.toggled.connect(schedule);self.save_metadata.toggled.connect(schedule)
        self.custom_dimensions.toggled.connect(self.mode_changed);self.shape_pick.currentIndexChanged.connect(self.mode_changed)
        self.save_intermediates.toggled.connect(schedule)
        self.preserve_subject.toggled.connect(schedule)
        self.focus_mask.toggled.connect(schedule)
        self.extra_adapters.changed.connect(schedule)

    def sync_adapter_selection(self, *_):
        """Keep preset/manual adapter changes visible in the model selector."""
        selected=self.lora.text().strip()
        self.adapter_pick.blockSignals(True)
        try:
            index=self.adapter_pick.findData(selected)
            if index<0:
                self.adapter_pick.addItem('Custom · '+Path(selected).name,selected)
                index=self.adapter_pick.count()-1
            self.adapter_pick.setCurrentIndex(index)
        finally:self.adapter_pick.blockSignals(False)

    def paint_mask(self):
        if self.job is not None:return
        if not self.source or not Path(self.source).is_file():
            QMessageBox.information(self,'Source image required','Choose the source image before painting its edit mask.');return
        from ttv.image.mask_editor import MaskEditor
        try:
            editor=MaskEditor(self.source,self.mask_path.text() or None,self)
            if editor.exec()!=editor.DialogCode.Accepted:return
            from ttv.core.output_paths import default_target
            from ttv.voice.ttv_core import read_settings
            name,_=QFileDialog.getSaveFileName(self,'Save edit mask',str(default_target('image','TTV-mask-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.png',read_settings().get('output_root'))),'PNG mask (*.png)')
            if name:
                target=Path(name)
                if target.resolve()==Path(self.source).resolve():raise ValueError('Save the mask separately from the source image')
                target.parent.mkdir(parents=True,exist_ok=True);editor.canvas.save_mask(target);self.mask_path.setText(str(target))
        except Exception as error:QMessageBox.warning(self,'Mask editor',str(error))

    def restore_draft(self, saved: dict) -> None:
        """Bring back the prompt and negative text from the last session.

        Restarting the program used to lose whatever had been typed, which cost real
        work when a restart happened mid-session.
        """
        try:
            self.prompt.setPlainText(saved.get("image_prompt", "") or "")
            self.negative.setText(saved.get("image_negative", "") or "")
            if saved.get("image_look"):
                index = self.look.findText(saved["image_look"])
                if index >= 0:
                    self.look.setCurrentIndex(index)
        except Exception:
            pass

    def save_draft(self) -> None:
        from ttv.voice.ttv_core import read_settings, save_settings
        try:
            if hasattr(self,'draft_timer'):self.draft_timer.stop()
            settings = dict(read_settings())
            if self.workflow_id=='image':settings.update({"image_prompt": self.prompt.toPlainText(),
                             "image_negative": self.negative.text(),
                             "image_look": self.look.currentText()})
            workflows=dict(settings.get('image_workflows',{}))
            workflows[self.workflow_id]=dict(prompt=self.prompt.toPlainText(),negative=self.negative.text(),look=self.look.currentText(),
                model_dir=self.model_dir.text().strip(),lora=self.lora.text().strip(),adapters=self.extra_adapters.draft_entries(),mode=self.mode.currentData(),
                scheduler=getattr(self,'scheduler','dpmpp2m'),mask=self.mask_path.text(),source=str(self.source) if self.source else '',
                custom_dimensions=self.custom_dimensions.isChecked(),save_metadata=self.save_metadata.isChecked(),save_intermediates=self.save_intermediates.isChecked(),preserve_subject=self.preserve_subject.isChecked(),focus_mask=self.focus_mask.isChecked(),edit_intent=self.edit_intent.currentData(),
                **{key:field.currentData() for key,field in getattr(self,'option_combos',{}).items()},
                **{key:field.value() for key,field in getattr(self,'option_fields',{}).items()})
            if hasattr(self,'workspace_splitter'):workflows[self.workflow_id]['workspace_sizes']=self.workspace_splitter.sizes()
            settings['image_workflows']=workflows
            save_settings(settings)
            owner=self.window()
            if hasattr(owner,'config'):owner.config.update(settings)
        except Exception:
            pass

    def request_findings(self):
        from ttv.core.request_validation import validate_image_request
        from ttv.image.flux_backend import is_flux_model, installed as flux_installed
        from ttv.models.studio_models import MODELS
        from ttv.image.style_library import shape
        folder=Path(self.model_dir.text().strip()) if self.model_dir.text().strip() else None
        identifier=self.pipeline_pick.currentData()
        flux=bool(folder and is_flux_model(folder))
        from ttv.image.image_capabilities import describe
        cap=describe(identifier,folder)
        native_edit=cap.get('native_edit',False)
        width,height=self.dimensions() or (self.size.currentData(),self.size.currentData())
        findings=validate_image_request(prompt=self.prompt.toPlainText(),mode=self.mode.currentData(),
            source=self.source,model=folder,lora=(self.lora.text().strip() or None) if self.lora.isEnabled() else None,
            width=width,height=height,count=self.batch_count.value(),steps=self.steps.value(),
            ready=flux_installed(identifier) if flux else image_ready(folder),flux=flux or native_edit,
            family=MODELS.get(identifier,{}).get('family'),mask=self.mask_path.text() if self.mode.currentData()=='masked' else None)
        if native_edit and not cap['negative'] and self.negative.text().strip():
            findings.append('This distilled editor does not apply a negative prompt; clear it or select a compatible editor.')
        try:
            from ttv.image.image_worker import normalize_adapters,prepare_source,outpaint_canvas
            if self.extra_adapters.isEnabled():normalize_adapters(self.lora.text().strip() or None,self.lora_scale.value(),self.extra_adapters.entries())
            if self.mode.currentData()=='outpaint' and self.source and Path(self.source).is_file():
                outpaint_canvas(prepare_source(self.source,self.size.currentData(),width,height),{side:field.value() for side,field in self.outpaint_margins.items()})
        except ValueError as error:findings.append(str(error))
        return list(dict.fromkeys(findings))

    def dimensions(self):
        from ttv.image.style_library import shape
        if not self.custom_dimensions.isChecked() and self.shape_pick.currentData()=='__source__' and self.source:
            from ttv.image.image_edit_operations import source_dimensions
            return source_dimensions(self.source)
        return (self.width_px.value(),self.height_px.value()) if self.custom_dimensions.isChecked() else shape(self.shape_pick.currentData())

    def apply_edit_intent(self,*_,configure=True):
        from ttv.image.image_edit_widgets import EDIT_EXAMPLES
        intent=self.edit_intent.currentData() or 'describe'
        if hasattr(self.prompt,'set_example'):self.prompt.set_example(EDIT_EXAMPLES[intent][1])
        region=intent=='region';self.edit_region_action.setVisible(region)
        self.edit_help.setText('Paint white over the old and intended new object area; black areas stay protected. Then describe the correction.' if region else ('Use a wide/full-body instruction, describe clothing and props, and keep head and feet inside the frame.' if intent=='fullbody' else 'Choose your model, then describe the change below. Faint examples are guidance only and are never submitted.'))
        if configure and self.workflow_id=='image-edit' and hasattr(self,'mode'):
            self.mode.setCurrentIndex(self.mode.findData('masked' if region else 'edit'))
            self.preserve_subject.setChecked(intent!='fullbody')
            if intent=='fullbody':
                self.custom_dimensions.setChecked(True);self.width_px.setValue(768);self.height_px.setValue(1024)

    def save_prompt_json(self):
        from ttv.image.image_edit_operations import export_prompt
        from ttv.core.output_paths import default_target
        from ttv.voice.ttv_core import read_settings
        if not self.prompt.toPlainText().strip():
            QMessageBox.information(self,'Write a prompt','Type your own instructions before saving a prompt.');return
        path,_=QFileDialog.getSaveFileName(self,'Save current prompt as JSON',str(default_target('image','TTV-prompt-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.json',read_settings().get('output_root'))),'JSON (*.json)')
        if not path:return
        if not Path(path).suffix:path+='.json'
        try:
            parameters=dict(model=self.pipeline_pick.currentData(),mode=self.mode.currentData(),seed=self.seed.value(),
                steps=self.steps.value(),guidance=self.guidance.value(),dimensions=self.dimensions(),preserve_subject=self.preserve_subject.isChecked(),focus_mask=self.focus_mask.isChecked(),mask=self.mask_path.text(),mask_blur=self.mask_blur.value(),
                styles={key:field.currentData() for key,field in self.option_combos.items()})
            export_prompt(path,self.prompt.toPlainText(),self.negative.text(),parameters)
            self.status.setText('Prompt JSON saved: '+path+' · automatic image metadata settings unchanged')
        except (OSError,ValueError) as error:QMessageBox.warning(self,'Prompt save failed',str(error))

    def set_sampler(self):self.scheduler=self.sampler_pick.currentData() or 'dpmpp2m'
    def sync_sampler(self,*_):
        self.sampler_pick.blockSignals(True)
        self.sampler_pick.setCurrentIndex(max(0,self.sampler_pick.findData(getattr(self,'scheduler','dpmpp2m'))))
        self.sampler_pick.blockSignals(False)
    def reset_generation_defaults(self):
        if self.job is not None:return
        self.steps.setValue(20);self.guidance.setValue(7.);self.strength.setValue(.35);self.seed.setValue(-1)
        self.batch_count.setValue(1);self.mask_blur.setValue(0);self.custom_dimensions.setChecked(False)
        self.cpu_threads.setValue(max(1,min(7,(os.cpu_count() or 4)-1)));self.preview_interval.setValue(0);self.save_intermediates.setChecked(False)
        self.width_px.setValue(512);self.height_px.setValue(512);self.save_metadata.setChecked(False)
        self.scheduler='dpmpp2m';self.mode_changed();self.sync_sampler()

    def select_history(self,item,*_):
        if item is None:return
        path=Path(item.data(Qt.ItemDataRole.UserRole))
        if path.is_file():
            self.last_output=path;self.last_seed=self.output_seeds.get(str(path));self.show_preview(path)
            self.refresh_sidebar_layout()
    def reuse_last_seed(self):
        if self.last_seed is not None:self.seed.setValue(self.last_seed)
        else:self.status.setText('No resolved image seed is available yet. Generate or select an output first.')
    def open_last_output(self):
        path=getattr(self,'last_output',None)
        if path and Path(path).is_file():QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).resolve())))
        else:self.status.setText('No saved output is selected.')

    def inspect_last_output(self):
        path=getattr(self,'last_output',None)
        if not path or not Path(path).is_file():self.status.setText('Select a saved image output first.');return
        from ttv.image.image_inspector import ImageInspector
        try:ImageInspector(path,self.output_sources.get(str(path)),self).exec()
        except Exception as error:QMessageBox.warning(self,'Image inspection',str(error))

    def choose_mask(self):
        if self.job is not None:return
        path,_=QFileDialog.getOpenFileName(self,'Choose mask · white edits, black preserves','','Images (*.png *.jpg *.bmp *.webp)')
        if path:self.mask_path.setText(path)

    def review_prompt(self):
        """Show what the model will misread, and let the user pick fixes."""
        import ttv.image.prompt_check as prompt_check
        from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox
        text = self.prompt.toPlainText()
        findings = prompt_check.check(text)
        dialog = QDialog(self)
        dialog.setWindowTitle("Prompt check")
        dialog.setMinimumWidth(560)
        layout = QVBoxLayout(dialog)
        problems=self.request_findings()
        for problem in problems:
            notice=QLabel(problem);notice.setWordWrap(True);layout.addWidget(notice)
        if not findings:
            layout.addWidget(QLabel("No wording suggestions. Review the request checks above." if problems
                                   else "No request issues or wording suggestions found. Generation quality still depends on the selected model."))
        else:
            layout.addWidget(QLabel("This model reads these loosely. Tick the ones you want added — "
                                   "nothing is changed unless you accept it."))
            boxes = []
            for finding in findings:
                box = QCheckBox(f"“{finding.found}” → {finding.replacement}")
                box.setChecked(True)
                box.setToolTip(finding.why)
                layout.addWidget(box)
                note = QLabel(finding.why)
                note.setWordWrap(True)
                note.setStyleSheet("color: #A99EB7; font-size: 11px; margin-left: 22px;")
                layout.addWidget(note)
                boxes.append((finding, box))
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
            accept = buttons.addButton("Add selected", QDialogButtonBox.ButtonRole.AcceptRole)
            layout.addWidget(buttons)
            buttons.rejected.connect(dialog.reject)

            def apply_selected():
                chosen = [finding for finding, box in boxes if box.isChecked()]
                if chosen:
                    self.prompt.setPlainText(prompt_check.apply(text, chosen))
                dialog.accept()

            accept.clicked.connect(apply_selected)
            dialog.exec()
            return
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)
        buttons.accepted.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()

    def apply_look(self, index=None):
        data = self.look.currentData()
        if not data:
            return
        edge, steps, fps, scheduler, photo = data
        self.apply_preset(edge, steps, fps)
        self.scheduler = scheduler
        self.photo = bool(photo)
        note = ""
        if scheduler == "lcm":
            found = self.bundled_lcm_lora()
            if not found:
                # LCM without its adapter produces noise, so fall back to a look
                # that works rather than rendering something unusable.
                self.scheduler = "dpmpp2m"
                self.guidance.setValue(7.0)
                self.steps.setValue(12)
                self.status.setText(
                    f"Look: {self.look.currentText()} — LCM-LoRA is not installed, "
                    "using DPM++ at 12 steps instead")
                return
            self.lora.setText(str(found))
            note = " · LCM-LoRA armed"
            # LCM wants a low classifier-free guidance; 7 makes it muddy.
            self.guidance.setValue(1.5)
        else:
            # Leaving LCM set guidance at 1.5, which flattens every later render.
            lcm = self.bundled_lcm_lora()
            if lcm and self.lora.text().strip() == str(lcm):
                self.lora.clear()
            self.guidance.setValue(7.0)
        self.status.setText(f"Look: {self.look.currentText()}{note}")

    def refresh_embeddings(self):
        from ttv.models.model_library import embeddings
        checked={self.embedding_pick.item(i).data(Qt.ItemDataRole.UserRole)['token'] for i in range(self.embedding_pick.count()) if self.embedding_pick.item(i).checkState()==Qt.CheckState.Checked}
        self.embedding_pick.clear()
        for embedding in embeddings():
            item=QListWidgetItem(embedding["token"]);item.setData(Qt.ItemDataRole.UserRole,embedding)
            item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable);item.setCheckState(Qt.CheckState.Checked if embedding['token'] in checked else Qt.CheckState.Unchecked);self.embedding_pick.addItem(item)

    def populate_model_choices(self):
        from ttv.models.studio_models import catalogue
        from ttv.image.image_model_status import role,status
        models=self.window().local_studio.catalogue()['models'] if hasattr(self.window(),'local_studio') else catalogue()
        self.pipeline_pick.addItem('Choose an image model / custom folder','')
        groups={}
        for model in models:
            if model['kind']=='image':groups.setdefault(role(model),[]).append(model)
        order=['Instruction / reference editors','Masked inpainting models','Conventional image-to-image / generation']
        for group in order:
            if group not in groups:continue
            self.pipeline_pick.addItem(group,None);self.pipeline_pick.model().item(self.pipeline_pick.count()-1).setEnabled(False)
            for model in sorted(groups[group],key=lambda m:(m['id']!='mage-flow-edit-turbo-q6',m['name'])):
                label=model['name']+(' · recommended' if model['id']=='mage-flow-edit-turbo-q6' else '')
                if not model['installed']:label+=' · not installed'
                self.pipeline_pick.addItem(label,model['id'])
                self.pipeline_pick.setItemData(self.pipeline_pick.count()-1,role(model)+'\n'+status(model),Qt.ItemDataRole.ToolTipRole)

    def refresh_models(self):
        if self.job is not None:return
        self.refresh_embeddings()
        from ttv.models.studio_models import catalogue
        previous=self.pipeline_pick.currentData();self.pipeline_pick.blockSignals(True);self.pipeline_pick.clear()
        self.populate_model_choices()
        found=self.pipeline_pick.findData(previous)
        if found>=0:self.pipeline_pick.setCurrentIndex(found)
        self.pipeline_pick.blockSignals(False)
        if found>=0 and previous:
            from ttv.models.studio_models import model_path
            if not str(previous).startswith('custom:') and Path(self.model_dir.text()).resolve()!=model_path(previous).resolve():self.choose_pipeline()
            else:self.mode_changed()
        if hasattr(self,"adapter_pick"):
            selected=self.lora.text().strip();self.adapter_pick.blockSignals(True)
            self.adapter_pick.clear();self.adapter_pick.addItem("No LoRA (base model)","")
            for path in self.installed_loras():self.adapter_pick.addItem(path.stem,str(path))
            index=self.adapter_pick.findData(selected)
            if index>=0:self.adapter_pick.setCurrentIndex(index)
            self.adapter_pick.blockSignals(False)
            self.sync_adapter_selection()

    def choose_pipeline(self):
        from ttv.models.studio_models import MODELS, model_path
        identifier = self.pipeline_pick.currentData()
        if not identifier:
            self.model_dir.clear()
            self.selected_model.setText("Selected model: DreamShaper 8 (default)")
            return
        if identifier.startswith("custom:"):
            from ttv.models.studio_models import engines
            self.model_dir.setText(str(engines()/"image-studio/models"/identifier.removeprefix("custom:")))
            family="sd15"
        else:
            self.model_dir.setText(str(model_path(identifier)))
            family = MODELS[identifier]["family"]
        self.selected_model.setText("Selected model: "+self.pipeline_pick.currentText())
        self.steps.setRange(1,60)
        if family != "sd15":
            self.lora.clear()
        if family == "pix2pix":
            self.scheduler = "euler"
            self.mode.setCurrentIndex(self.mode.findData("edit"))
            self.guidance.setValue(7.5)
        elif family=='sd15-inpaint':
            self.scheduler='dpmpp2m';self.steps.setValue(20);self.guidance.setValue(7.5);self.strength.setValue(.95)
            self.mode.setCurrentIndex(self.mode.findData('masked'))
        elif family == "sd2-turbo":
            self.scheduler = "euler"
            self.guidance.setValue(1.)
            self.steps.setValue(4)
        elif family == "flux2-klein-4b":
            self.scheduler="euler"
            self.steps.setValue(20 if identifier=="flux-klein-base-4b-q4" else 4)
            self.guidance.setValue(4. if identifier=="flux-klein-base-4b-q4" else 1.)
            self.selected_model.setText("Selected model: "+self.pipeline_pick.currentText()+" · CPU · no SD LoRA")
        else:
            from ttv.image.instruction_edit_backend import IDS,manifest
            if identifier in IDS:
                item=manifest()['models'][identifier];defaults=item.get('defaults',item.get('trial_defaults'))
                self.scheduler='euler';self.mode.setCurrentIndex(self.mode.findData('edit'))
                self.steps.setValue(defaults['steps'])
                self.guidance.setValue(defaults.get('guidance',defaults['cfg']))
        self.mode_changed()

    def installed_loras(self) -> list[Path]:
        """Adapters present in the image engine's lora folder."""
        folders = []
        found: list[Path] = []
        try:
            from ttv.models.studio_models import MODELS,model_path
            found.extend(model_path(identifier) for identifier,item in MODELS.items() if item["kind"]=="lora" and model_path(identifier).is_file())
        except Exception:
            pass
        try:
            from ttv.image.image_engine import image_home
            folders.append(image_home() / "lora")
        except Exception:
            pass
        local = Path(os.environ.get("LOCALAPPDATA") or "")
        folders.append(local / "BGGremlinGroup" / "TTV" / "engines" / "image-studio" / "lora")
        for folder in folders:
            if folder.is_dir():
                found.extend(sorted(path for path in folder.glob("*.safetensors") if path.is_file()))
        return list(dict.fromkeys(found))

    def bundled_lcm_lora(self) -> Path | None:
        """The LCM adapter that makes the Turbo look work, if it is installed."""
        candidates = []
        try:
            from ttv.image.image_engine import image_home
            candidates.append(image_home() / "lora" / "lcm-sd15.safetensors")
        except Exception:
            pass
        local = Path(os.environ.get("LOCALAPPDATA") or "")
        candidates.append(local / "BGGremlinGroup" / "TTV" / "engines" / "image-studio"
                          / "lora" / "lcm-sd15.safetensors")
        return next((path for path in candidates if path.is_file()), None)

    def apply_preset(self, edge, steps, fps=None):
        index = self.size.findData(edge)
        if index >= 0:
            self.size.setCurrentIndex(index)
        self.steps.setValue(steps)
        if fps is not None:
            self.fps.setValue(fps)
        self.status.setText(f"Preset applied: {edge} px · {steps} steps"
                            + (f" · {fps} fps" if fps is not None else ""))

    def mode_changed(self):
        mode = self.mode.currentData()
        from ttv.image.image_capabilities import describe
        cap=describe(self.pipeline_pick.currentData(),self.model_dir.text().strip() or None)
        self.guidance.setRange(0 if cap['family']=='sd2-turbo' else 1,1 if cap['family']=='sd2-turbo' else 15)
        native_edit=cap.get('native_edit',False)
        flux=cap['family']=='flux2-klein-4b' or native_edit
        self.preserve_subject.setVisible(mode=='edit' and native_edit)
        self.size.setEnabled(not self.custom_dimensions.isChecked() and self.shape_pick.currentData()!='__source__')
        shows_source = mode in ("edit", "masked", "outpaint", "unremember")
        self.pick.setVisible(shows_source)
        self.filename.setVisible(shows_source)
        self.strength.setEnabled(mode in ("edit","masked","outpaint") and cap['strength'])
        instruct = self.pipeline_pick.currentData() == "instruct-pix2pix"
        self.image_guidance.setEnabled(mode == "edit" and instruct)
        for preset in self.preserve_buttons:preset.setEnabled(mode == "edit" and not instruct and not flux)
        if instruct:
            self.strength.setEnabled(False)
        self.fps.setEnabled(mode == "unremember")
        self.unmem_method.setVisible(mode == "unremember")
        self.unmem_depth.setEnabled(mode == "unremember")
        self.mask_path.setVisible(mode=='masked');self.mask_button.setVisible(mode=='masked');self.mask_blur.setVisible(mode in ('masked','outpaint'))
        self.focus_mask.setVisible(mode=='masked' and self.pipeline_pick.currentData()=='mage-flow-edit-turbo-q6')
        self.outpaint_controls.setVisible(mode=='outpaint');self.outpaint_controls.setEnabled(cap.get('outpaint',cap['mask']))
        self.mask_button.setEnabled(cap['mask']);self.mask_blur.setEnabled(cap['mask'])
        self.paint_mask_button.setVisible(mode=='masked');self.paint_mask_button.setEnabled(cap['mask'])
        self.guidance.setEnabled(cap['guidance']);self.look.setEnabled(cap['scheduler'])
        self.sampler_pick.setEnabled(cap['scheduler'])
        self.preview_interval.setEnabled(not flux and mode!='unremember');self.save_intermediates.setEnabled(not flux and mode!='unremember')
        self.cpu_threads.setEnabled(mode!='unremember')
        if cap['family']=='flux2-klein-4b':self.guidance.setValue(4. if self.pipeline_pick.currentData()=='flux-klein-base-4b-q4' else 1.)
        if cap['family']=='mage-flow-edit':self.guidance.setValue(1.)
        self.steps.setEnabled(cap['steps']);self.steps.setRange(cap['step_min'],cap['step_max'])
        self.lora.setEnabled(cap['lora']);self.adapter_pick.setEnabled(cap['lora']);self.lora_scale.setEnabled(cap['lora']);self.embedding_pick.setEnabled(cap['embeddings'])
        self.lora_file_button.setEnabled(cap['lora'])
        self.lora_file_button.setVisible(cap['lora'])
        self.extra_adapters.setEnabled(cap['lora'] and mode!='unremember')
        if not cap['steps']:self.steps.setValue(4)
        self.capability_info.setText(f"{cap['backend']}\n{cap['family']} · {cap['quantization']}\nRevision: {cap['revision']}")
        from ttv.models.studio_models import MODELS,installed
        from ttv.image.image_model_status import role,status
        identifier=self.pipeline_pick.currentData()
        entry=dict(id=identifier,**MODELS[identifier],installed=installed(identifier)) if identifier in MODELS else dict(id=identifier,kind='image',family=cap['family'],installed=image_ready(self.model_dir.text() or None))
        category=role(entry)
        short_category={'Instruction / reference editors':'Instruction editor','Masked inpainting models':'Inpainting model','Conventional image-to-image / generation':'Conventional img2img'}.get(category,category)
        self.model_role.setText(short_category+'\n'+status(entry).replace(' · ','\n'))
        self.model_role.setToolTip(category+'\n'+status(entry))
        if not cap['lora']:self.capability_info.setText(self.capability_info.text()+'\nSD 1.5 adapters are unavailable here; disabled selections are not applied.')
        if native_edit:
            self.capability_info.setText(self.capability_info.text()+'\nSelected-area edits protect pixels outside the mask using a source-conditioned proposal. Unfiltered status remains unverified.')
        unsupported=cap['family']=='unsupported' or (mode=='masked' and not cap['mask']) or (mode=='outpaint' and not cap.get('outpaint',cap['mask'])) or (mode=='unremember' and (flux or not cap['text'])) or (mode=='text' and not cap['text']) or (mode=='edit' and not cap['edit'])
        self.render.setEnabled(not unsupported and self.job is None and entry['installed'])
        if unsupported:self.capability_info.setText(self.capability_info.text()+('\nThis instruction editor requires Edit image mode and a source image.' if native_edit else ('\nThis dedicated inpainting model requires a source and mask, or canvas expansion.' if not cap['text'] else '\nSelect a compatible SD 1.5 model for this workflow.')))
        if self.workflow_id=='image-edit':
            self.capability_info.setToolTip(self.capability_info.text())
            self.capability_info.setText('CPU · '+cap['quantization']+('\nProtected-area editing' if native_edit else '')+('\nChoose a compatible mode' if unsupported else ''))
        if mode == "unremember":
            # One frame per denoising step, so few steps read as corruption: keep it dense and slow.
            if self.steps.value() < 10:
                self.steps.setValue(20)
            if self.fps.value() > 4:
                self.fps.setValue(3)
        self.render.setText("Generate unremembering GIF…" if mode == "unremember" else ('4 · Create edit…' if self.workflow_id=='image-edit' else 'Generate image…'))
        self.sync_sampler()
        self.refresh_sidebar_layout()

    def refresh_sidebar_layout(self,*_):
        callback=getattr(self,'sidebar_refresh',None)
        if callback:callback()

    def choose_asset(self, field, folder):
        if self.job is not None:return
        if folder:
            name = QFileDialog.getExistingDirectory(self, "Choose local SD 1.5 Diffusers folder", field.text())
        else:
            name, _ = QFileDialog.getOpenFileName(self, "Choose local SD 1.5 LoRA", field.text(),
                                                 "LoRA (*.safetensors)")
        if name:
            field.setText(name)
            if field is self.model_dir:
                self.pipeline_pick.blockSignals(True)
                self.pipeline_pick.setCurrentIndex(0)
                self.pipeline_pick.blockSignals(False)
                self.selected_model.setText("Selected custom folder: "+name)

    def choose_source(self):
        if self.job is not None:return
        name, _ = QFileDialog.getOpenFileName(self, "Choose source image", "",
            "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if name:
            self.source = Path(name)
            self.filename.setText(name)
            self.show_preview(self.source)
            if self.workflow_id=='image-edit':
                width,height=self.dimensions() or (self.size.currentData(),self.size.currentData())
                self.edit_help.setText(self.edit_help.text().split(' Output:')[0]+f' Output: {width} × {height}.')
            self.save_draft()

    def show_preview(self, path):
        pixmap = QPixmap(str(path))
        self.preview.set_preview(pixmap)

    def organize_workspace(self):
        """Keep settings in the sidebar; resize only the main working surfaces."""
        if hasattr(self,'workspace_splitter'):return
        old=self.takeWidget();content=QWidget();outer=QVBoxLayout(content);outer.setContentsMargins(16,12,16,12)
        self.legacy_form=old;old.setParent(content);old.hide()
        title=QLabel({'image':'Image Studio','image-edit':'Image to Image','unremember':'Unremembering'}.get(self.workflow_id,'Image Studio'))
        title.setObjectName('heading');outer.addWidget(title)
        self.selected_model.setWordWrap(True);outer.addWidget(self.selected_model)
        self.workspace_splitter=QSplitter(Qt.Orientation.Vertical);self.workspace_splitter.setObjectName('imageWorkspaceSplitter')
        self.workspace_splitter.setChildrenCollapsible(False);self.workspace_splitter.setHandleWidth(8)
        self.workspace_splitter.setStyleSheet('QSplitter#imageWorkspaceSplitter::handle:vertical { background: #3A284D; border-top: 2px solid #100D17; border-bottom: 2px solid #100D17; }')
        composer=QWidget();form=QVBoxLayout(composer);form.setContentsMargins(0,0,0,0);form.addWidget(QLabel('3 · Describe your edit' if self.workflow_id=='image-edit' else 'Prompt'))
        self.prompt.setMaximumHeight(16777215);self.prompt.setMinimumHeight(60);form.addWidget(self.prompt,1);form.addWidget(self.negative)
        if self.workflow_id=='image-edit':form.insertWidget(0,self.edit_workflow)
        actions=QHBoxLayout()
        for button in (self.render,self.check_prompt,self.save_prompt_button,self.cancel):actions.addWidget(button)
        form.addLayout(actions);composer.setMinimumHeight(300 if self.workflow_id=='image-edit' else 155)
        preview=QWidget();viewer=QVBoxLayout(preview);viewer.setContentsMargins(0,0,0,0);viewer.addWidget(QLabel('Image preview'))
        self.preview.setMinimumHeight(70);self.preview.setMinimumWidth(0);self.preview.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Ignored)
        viewer.addWidget(self.preview,1);viewer.addWidget(self.persona_button);preview.setMinimumHeight(125)
        details=QWidget();progress=QVBoxLayout(details);progress.setContentsMargins(0,0,0,0)
        progress.addWidget(self.status);progress.addWidget(self.progress)
        self.progress_log.setMaximumHeight(16777215);self.progress_log.setMinimumHeight(40);progress.addWidget(self.progress_log,1);details.setMinimumHeight(95)
        for index,pane in enumerate((composer,preview,details)):
            self.workspace_splitter.addWidget(pane);self.workspace_splitter.setStretchFactor(index,3 if index==1 else 1)
        outer.addWidget(self.workspace_splitter,1);self.setWidget(content)
        self.workspace_restore_timer=QTimer(self);self.workspace_restore_timer.setSingleShot(True)
        self.workspace_restore_timer.timeout.connect(lambda:self.workspace_splitter.setSizes(self.saved_workspace_sizes));self.workspace_restore_timer.start(0)
        self.workspace_splitter.splitterMoved.connect(lambda *_:self.draft_timer.start(400))

    def install_model(self):
        if self.job is None:
            identifier=self.pipeline_pick.currentData()
            from ttv.models.studio_models import MODELS
            self.start_job(ImageJob({'id':identifier},'install-model') if identifier in MODELS else ImageJob())

    def generate(self):
        if self.job is not None:
            return
        from ttv.image.flux_backend import is_flux_model
        folder=Path(self.model_dir.text().strip()) if self.model_dir.text().strip() else None
        if not image_ready(folder) and not (folder and is_flux_model(folder)):
            QMessageBox.information(self, "Image setup required", "Install the local image model first.")
            return
        mode = self.mode.currentData()
        editing = mode in ("edit", "masked", "outpaint", "unremember")
        needs_source = mode in ("edit","masked","outpaint")
        if (needs_source and self.source is None) or not self.prompt.toPlainText().strip():
            QMessageBox.information(self, "Image prompt required", "Enter a prompt; image editing also needs a source image.")
            return
        from ttv.voice.ttv_core import read_settings, save_settings
        from ttv.image.style_library import compose, shape
        settings = {key: value for key, value in read_settings().items()}
        picked = {"shot": self.shot_pick.currentData(), "color": self.color_pick.currentData(),
                  "effect": self.effect_pick.currentData(), "style": self.style_pick.currentData(),
                  "mix": self.mix_pick.currentData()}
        composed = compose(self.prompt.toPlainText(), picked["style"], picked["mix"],
                           picked["shot"], picked["color"], picked["effect"],
                           self.photo_pick.currentData() or "",
                           self.camera_pick.currentData() or "",
                           self.film_pick.currentData() or "",
                           self.light_pick.currentData() or "")
        width, height = self.dimensions() or (None, None)
        from ttv.image.style_library import style as lookup_style
        chosen_style = lookup_style(picked["style"])
        photographic = ("photo" in chosen_style.tags) if chosen_style else bool(getattr(self, "photo", False))
        shared = {"source": self.source if editing else None,
                  "prompt": composed, "negative": self.negative.text(),
                  "strength": self.strength.value(), "steps": self.steps.value(),
                  "guidance": self.guidance.value(), "seed": self.seed.value(),
                  "scheduler": getattr(self, "scheduler", "dpmpp2m"),
                  "photo": photographic,
                  "max_edge": self.size.currentData(), "width": width, "height": height,
                  "model_dir": Path(self.model_dir.text().strip()) if self.model_dir.text().strip() else None,
                  "lora": Path(self.lora.text().strip()) if self.lora.text().strip() else None,
                  "lora_scale": self.lora_scale.value()}
        if mode!='unremember':
            shared.update(mask=Path(self.mask_path.text()) if mode=='masked' and self.mask_path.text() else None,
                          mask_blur=self.mask_blur.value(),cpu_threads=self.cpu_threads.value())
            if mode=='outpaint':shared['outpaint']={side:field.value() for side,field in self.outpaint_margins.items()}
            from ttv.image.image_capabilities import describe
            cap=describe(self.pipeline_pick.currentData(),self.model_dir.text() or None)
            if not cap['lora']:shared['lora']=None
            try:
                shared['adapters']=self.extra_adapters.entries() if cap['lora'] else []
            except ValueError as error:
                QMessageBox.information(self,'Adapter selection required',str(error));return
            shared['preserve_subject']=self.preserve_subject.isChecked()
            if mode=='masked' and self.pipeline_pick.currentData()=='mage-flow-edit-turbo-q6':shared['focus_mask']=self.focus_mask.isChecked()
            if cap['family']!='flux2-klein-4b' and not cap.get('native_edit'):shared.update(preview_interval=self.preview_interval.value() or (1 if self.save_intermediates.isChecked() else 0),save_intermediates=self.save_intermediates.isChecked())
        if mode=='masked':
            from ttv.image.image_capabilities import describe
            if not self.mask_path.text() or not describe(self.pipeline_pick.currentData(),self.model_dir.text() or None)['mask']:
                QMessageBox.information(self,'Mask setup required','Choose an inpainting model or instruction editor, then paint an edit area.');return
        if mode == "unremember":
            from ttv.core.output_paths import default_target
            default = "TTV-unremember-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".gif"
            name, _ = QFileDialog.getSaveFileName(self, "Save unremembering GIF",
                str(default_target("image", default, settings.get("output_root"))), "GIF (*.gif)")
            if name:
                settings.update({"image_model_dir": self.model_dir.text().strip(),
                                 "image_lora": self.lora.text().strip()})
                save_settings(settings)
                self.start_job(ImageJob(shared | {"gif": Path(name), "fps": self.fps.value(),
                                                 "method": self.unmem_method.currentData() or "capture",
                                                 "depth": self.unmem_depth.value() / 100},
                                        mode="unremember"))
            return
        from ttv.core.output_paths import default_target
        default = "TTV-image-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".png"
        name, _ = QFileDialog.getSaveFileName(self, "Save image",
            str(default_target("image", default, settings.get("output_root"))), "PNG (*.png)")
        if name:
            settings.update({"image_model_dir": self.model_dir.text().strip(),
                             "image_lora": self.lora.text().strip()})
            save_settings(settings)
            self.start_job(ImageJob(shared | {"output": Path(name), "count": self.batch_count.value(), "save_metadata":self.save_metadata.isChecked(), "image_guidance":self.image_guidance.value(), "embeddings":[self.embedding_pick.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.embedding_pick.count()) if self.embedding_pick.item(i).checkState()==Qt.CheckState.Checked and self.embedding_pick.isEnabled()]}))

    def start_job(self, job):
        owner = self.window()
        if getattr(owner, "worker", None) is not None:
            QMessageBox.information(self, "Voice or avatar task running", "Wait for or cancel the active task first.")
            job.deleteLater()
            return
        self.job = job
        self.job_succeeded=False
        self.progress_log.clear()
        self.save_draft()
        controls=[self.pipeline_pick,self.model_dir,self.lora,self.adapter_pick,self.extra_adapters,self.embedding_pick,
                  self.mode,self.look,self.sampler_pick,self.save_metadata,self.save_intermediates,self.custom_dimensions,self.preserve_subject,
                  self.mask_button,self.paint_mask_button,self.outpaint_controls,self.unmem_method,self.unmem_depth,
                  self.model_folder_button,self.lora_file_button,*self.preserve_buttons,
                  *self.option_fields.values(),*self.option_combos.values()]
        self.busy_controls=[(control,control.isEnabled()) for control in controls]
        for control,_ in self.busy_controls:control.setEnabled(False)
        self.install.setEnabled(False)
        self.render.setEnabled(False)
        self.pick.setEnabled(False)
        self.cancel.setEnabled(True)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setProperty("ttvActive",True)
        self.job_started = time.monotonic()
        job.update.connect(self.update_job_progress)
        job.success.connect(self.completed)
        job.failure.connect(self.failed)
        job.cancelled.connect(self.cancelled_job)
        job.finished.connect(self.released)
        job.start()

    def update_job_progress(self, fraction: float, message: str) -> None:
        """Show a determinate bar with elapsed time and an estimate of what is left.

        The fraction used to be discarded here, so the bar sat at whatever value it
        had while the worker worked through every denoising step. It now follows the
        real step count, and the estimate only appears once there is a measurement to
        base it on rather than a guess from nothing.
        """
        fraction = max(0.0, min(1.0, float(fraction or 0.0)))
        self.progress_log.appendPlainText(message)
        if message.startswith('TTV_IMAGE_INFO '):
            import json
            try:
                info=json.loads(message[len('TTV_IMAGE_INFO '):]);self.output_seeds[info['output']]=int(info['seed'])
            except (ValueError,KeyError,TypeError):pass
        if message.startswith('TTV_PREVIEW '):
            path=Path(message[len('TTV_PREVIEW '):])
            if path.is_file():self.show_preview(path)
        self.progress.setValue(int(fraction * 100))
        started = getattr(self, "job_started", None)
        if started is None:
            self.status.setText(f"{int(fraction * 100)}% · {message}")
            return
        elapsed = time.monotonic() - started
        elapsed_text = f"{int(elapsed // 60)}:{int(elapsed % 60):02d}"
        if fraction > 0.03:
            remaining = elapsed * (1.0 - fraction) / fraction
            estimate = f" · ~{int(remaining // 60)}:{int(remaining % 60):02d} left"
        else:
            estimate = ""
        self.status.setText(f"{int(fraction * 100)}% · {message} · {elapsed_text} elapsed{estimate}")

    def completed(self, output):
        self.job_succeeded=True
        self.status.setText("Image saved: " + output if output else ('Selected model assets verified; inference quality testing is separate' if self.job and self.job.mode=='install-model' else 'Local image model installed and CPU-tested'))
        if output:
            self.last_output = Path(output)
            self.persona_button.setEnabled(self.last_output.suffix.lower() != ".gif")
            self.show_preview(output)
            first=Path(output);count=self.job.settings.get('count',1) if self.job and self.job.settings else 1
            start=self.history.count()
            for index in range(count):
                path=first if index==0 else first.with_name(f'{first.stem}-{index+1:02d}.png')
                if path.is_file():
                    self.output_sources[str(path)]=self.job.settings.get('source') if self.job and self.job.settings else None
                    item=QListWidgetItem(path.name);item.setData(Qt.ItemDataRole.UserRole,str(path));self.history.addItem(item)
            if self.history.count()>start:self.history.setCurrentRow(start)
        self.refresh_sidebar_layout()

    def failed(self, message):
        self.job_succeeded=False
        self.status.setText(message)
        QMessageBox.warning(self,"Image task failed",message)

    def cancelled_job(self):
        self.job_succeeded=False
        self.status.setText('Cancelled · completed batch images, if any, remain saved. No completion is claimed for the interrupted image.')

    def released(self):
        self.progress.setProperty("ttvActive",False)
        job, self.job = self.job, None
        if job:
            job.deleteLater()
        for control,enabled in getattr(self,'busy_controls',[]):control.setEnabled(enabled)
        self.busy_controls=[]
        self.install.setEnabled(True)
        self.render.setEnabled(True)
        self.pick.setEnabled(True)
        self.cancel.setEnabled(False)
        self.progress.setRange(0,100)
        self.progress.setValue(100 if getattr(self,'job_succeeded',False) else min(99,self.progress.value()))
        self.mode_changed()
        if job and job.mode=='install-model':self.refresh_models()
