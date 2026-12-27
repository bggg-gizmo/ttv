"""Image Studio controls for local still-image editing."""
import os
import time
from pathlib import Path
from datetime import datetime

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QTextEdit, QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox, QProgressBar,
    QGridLayout,QListWidget,QListWidgetItem,QCheckBox,QPlainTextEdit,
    QMessageBox, QScrollArea)

from image_engine import image_ready, install_image_engine, generate_image, unremember_image


class ImageJob(QThread):
    update = Signal(float, str)
    success = Signal(str)
    failure = Signal(str)

    def __init__(self, settings=None, mode="generate"):
        super().__init__()
        self.settings = settings
        self.mode = mode

    def run(self):
        try:
            if self.settings is None:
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
        except Exception as error:
            self.failure.emit(str(error))


class ImageStudio(QScrollArea):
    def __init__(self, parent=None):
        super().__init__(parent)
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
        self.install = QPushButton("Install / repair local image model")
        self.install.clicked.connect(self.install_model)
        layout.addWidget(self.install)
        self.mode = QComboBox()
        self.mode.addItem("Text → image", "text")
        self.mode.addItem("Image → image", "edit")
        self.mode.addItem("Unremembering photograph", "unremember")
        layout.addWidget(self.mode)
        batch_row = QHBoxLayout()
        self.batch_caption=QLabel("Images per batch");batch_row.addWidget(self.batch_caption)
        self.batch_count = QSpinBox()
        self.batch_count.setRange(1, 6)
        batch_row.addWidget(self.batch_count)
        batch_row.addStretch()
        layout.addLayout(batch_row)
        from style_library import (ART_STYLES, MIX_STYLES, SHOT_TYPES, COLORS, EFFECTS, SHAPES,
                                   PHOTO_STYLES, CAMERAS, FILM_STOCKS, LIGHTING)
        style_row = QGridLayout()
        style_row.setHorizontalSpacing(10)
        def _pick(label, entries, placeholder, row=None):
            box = QComboBox()
            box.addItem(placeholder, "")
            for entry in entries:
                box.addItem(entry.name if hasattr(entry, "name") else entry[0],
                            entry.name if hasattr(entry, "name") else entry[0])
            group = QVBoxLayout()
            group.addWidget(QLabel(label))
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
        from ttv_core import read_settings
        saved = read_settings()
        self.model_dir = QLineEdit(saved.get("image_model_dir", ""))
        self.model_dir.setPlaceholderText("Bundled DreamShaper 8 (or select a local SD 1.5 Diffusers folder)")
        model_pick = QPushButton("Choose model folder…")
        model_pick.clicked.connect(lambda: self.choose_asset(self.model_dir, True))
        model_row = QHBoxLayout()
        model_row.addWidget(self.model_dir, 1)
        model_row.addWidget(model_pick)
        layout.addLayout(model_row)
        self.pipeline_pick = QComboBox()
        self.pipeline_pick.addItem("Installed image pipelines / custom folder above", "")
        from studio_models import catalogue
        for model in (self.window().local_studio.catalogue()["models"] if hasattr(self.window(),"local_studio") else catalogue()):
            if model["kind"] == "image" and model["installed"]:
                self.pipeline_pick.addItem(model["name"], model["id"])
        self.pipeline_pick.currentIndexChanged.connect(self.choose_pipeline)
        layout.addWidget(self.pipeline_pick)
        self.selected_model = QLabel("Selected model: DreamShaper 8 (default)")
        layout.addWidget(self.selected_model)
        self.lora = QLineEdit(saved.get("image_lora", ""))
        self.lora.setPlaceholderText("Optional local SD 1.5 LoRA .safetensors")
        lora_pick = QPushButton("Choose LoRA…")
        lora_pick.clicked.connect(lambda: self.choose_asset(self.lora, False))
        self.lora_scale = QDoubleSpinBox()
        self.lora_scale.setRange(0, 2)
        self.lora_scale.setSingleStep(.1)
        self.lora_scale.setValue(1.)
        lora_row = QHBoxLayout()
        lora_row.addWidget(self.lora, 1)
        lora_row.addWidget(lora_pick)
        lora_row.addWidget(QLabel("Weight"))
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
        selected_adapter=self.adapter_pick.findData(self.lora.text().strip())
        if selected_adapter>=0:self.adapter_pick.setCurrentIndex(selected_adapter)
        self.embedding_pick=QListWidget();self.embedding_pick.setMaximumHeight(95)
        layout.addWidget(QLabel("Textual inversion embeddings · include the displayed token in your prompt"))
        layout.addWidget(self.embedding_pick)
        self.refresh_embeddings()
        self.save_metadata = QCheckBox("Save prompt and settings as JSON beside each image")
        layout.addWidget(self.save_metadata)
        self.pick = QPushButton("Choose source image…")
        self.pick.clicked.connect(self.choose_source)
        layout.addWidget(self.pick)
        self.filename = QLabel("No source image selected")
        layout.addWidget(self.filename)
        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumHeight(260)
        layout.addWidget(self.preview)
        layout.addWidget(QLabel("Describe the result you want"))
        self.prompt = QTextEdit()
        self.prompt.setPlaceholderText("For example: turn this portrait into a watercolor illustration")
        self.prompt.setMaximumHeight(110)
        layout.addWidget(self.prompt)
        self.check_prompt = QPushButton("Check prompt…")
        self.check_prompt.setObjectName("secondary")
        self.check_prompt.setToolTip("Flag wording this model tends to misread. Nothing is changed unless you accept it.")
        self.check_prompt.clicked.connect(self.review_prompt)
        layout.addWidget(self.check_prompt)
        self.negative = QLineEdit()
        self.negative.setPlaceholderText("Optional negative prompt")
        layout.addWidget(self.negative)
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
            group.addWidget(QLabel(label))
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
                from studio_models import model_path
                model_id=self.pipeline_pick.itemData(index)
                if model_id and not str(model_id).startswith("custom:") and str(model_path(model_id)).casefold()==saved_path.casefold():
                    self.pipeline_pick.setCurrentIndex(index)
                    break
            self.selected_model.setText("Selected model: "+self.pipeline_pick.currentText() if self.pipeline_pick.currentIndex() else "Selected custom folder: "+saved_path)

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
        from ttv_core import read_settings, save_settings
        try:
            settings = dict(read_settings())
            settings.update({"image_prompt": self.prompt.toPlainText(),
                             "image_negative": self.negative.text(),
                             "image_look": self.look.currentText()})
            save_settings(settings)
        except Exception:
            pass

    def request_findings(self):
        from request_validation import validate_image_request
        from flux_backend import is_flux_model, installed as flux_installed
        from studio_models import MODELS
        from style_library import shape
        folder=Path(self.model_dir.text().strip()) if self.model_dir.text().strip() else None
        identifier=self.pipeline_pick.currentData()
        flux=bool(folder and is_flux_model(folder))
        width,height=shape(self.shape_pick.currentData()) or (self.size.currentData(),self.size.currentData())
        return validate_image_request(prompt=self.prompt.toPlainText(),mode=self.mode.currentData(),
            source=self.source,model=folder,lora=self.lora.text().strip() or None,
            width=width,height=height,count=self.batch_count.value(),steps=self.steps.value(),
            ready=flux_installed(identifier) if flux else image_ready(folder),flux=flux,
            family=MODELS.get(identifier,{}).get('family'))

    def review_prompt(self):
        """Show what the model will misread, and let the user pick fixes."""
        import prompt_check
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
        from model_library import embeddings
        self.embedding_pick.clear()
        for embedding in embeddings():
            item=QListWidgetItem(embedding["token"]);item.setData(Qt.ItemDataRole.UserRole,embedding)
            item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable);item.setCheckState(Qt.CheckState.Unchecked);self.embedding_pick.addItem(item)

    def refresh_models(self):
        self.refresh_embeddings()
        from studio_models import catalogue
        previous=self.pipeline_pick.currentData();self.pipeline_pick.blockSignals(True);self.pipeline_pick.clear()
        self.pipeline_pick.addItem("Installed pipelines / custom folder above","")
        for model in (self.window().local_studio.catalogue()["models"] if hasattr(self.window(),"local_studio") else catalogue()):
            if model["kind"]=="image" and model["installed"]:self.pipeline_pick.addItem(model["name"],model["id"])
        found=self.pipeline_pick.findData(previous)
        if found>=0:self.pipeline_pick.setCurrentIndex(found)
        self.pipeline_pick.blockSignals(False)
        if found>=0 and previous:self.choose_pipeline()
        if hasattr(self,"adapter_pick"):
            selected=self.lora.text().strip();self.adapter_pick.blockSignals(True)
            self.adapter_pick.clear();self.adapter_pick.addItem("No LoRA (base model)","")
            for path in self.installed_loras():self.adapter_pick.addItem(path.stem,str(path))
            index=self.adapter_pick.findData(selected)
            if index>=0:self.adapter_pick.setCurrentIndex(index)
            self.adapter_pick.blockSignals(False)
            self.sync_adapter_selection()

    def choose_pipeline(self):
        from studio_models import MODELS, model_path
        identifier = self.pipeline_pick.currentData()
        if not identifier:
            self.model_dir.clear()
            self.selected_model.setText("Selected model: DreamShaper 8 (default)")
            return
        if identifier.startswith("custom:"):
            from studio_models import engines
            self.model_dir.setText(str(engines()/"image-studio/models"/identifier.removeprefix("custom:")))
            family="sd15"
        else:
            self.model_dir.setText(str(model_path(identifier)))
            family = MODELS[identifier]["family"]
        self.selected_model.setText("Selected model: "+self.pipeline_pick.currentText())
        if family != "sd15":
            self.lora.clear()
        if family == "pix2pix":
            self.scheduler = "euler"
            self.mode.setCurrentIndex(self.mode.findData("edit"))
            self.guidance.setValue(7.5)
        elif family == "sd2-turbo":
            self.scheduler = "euler"
            self.guidance.setValue(1.)
            self.steps.setValue(4)
        elif family == "flux2-klein-4b":
            self.scheduler="euler"
            self.steps.setValue(20 if identifier=="flux-klein-base-4b-q4" else 4)
            self.guidance.setValue(4. if identifier=="flux-klein-base-4b-q4" else 1.)
            self.selected_model.setText("Selected model: "+self.pipeline_pick.currentText()+" · CPU · no SD LoRA")
        self.mode_changed()

    def installed_loras(self) -> list[Path]:
        """Adapters present in the image engine's lora folder."""
        folders = []
        found: list[Path] = []
        try:
            from studio_models import MODELS,model_path
            found.extend(model_path(identifier) for identifier,item in MODELS.items() if item["kind"]=="lora" and model_path(identifier).is_file())
        except Exception:
            pass
        try:
            from image_engine import image_home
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
            from image_engine import image_home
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
        flux=str(self.pipeline_pick.currentData() or "").startswith("flux-")
        shows_source = mode in ("edit", "unremember")
        self.pick.setVisible(shows_source)
        self.filename.setVisible(shows_source)
        self.strength.setEnabled(mode == "edit" and not flux)
        instruct = self.pipeline_pick.currentData() == "instruct-pix2pix"
        self.image_guidance.setEnabled(mode == "edit" and instruct)
        for preset in self.preserve_buttons:preset.setEnabled(mode == "edit" and not instruct and not flux)
        if instruct:
            self.strength.setEnabled(False)
        self.fps.setEnabled(mode == "unremember")
        self.unmem_method.setVisible(mode == "unremember")
        self.unmem_depth.setEnabled(mode == "unremember")
        if mode == "unremember":
            # One frame per denoising step, so few steps read as corruption: keep it dense and slow.
            if self.steps.value() < 10:
                self.steps.setValue(20)
            if self.fps.value() > 4:
                self.fps.setValue(3)
        self.render.setText("Generate unremembering GIF…" if mode == "unremember" else "Generate image…")

    def choose_asset(self, field, folder):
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
        name, _ = QFileDialog.getOpenFileName(self, "Choose source image", "",
            "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if name:
            self.source = Path(name)
            self.filename.setText(name)
            self.show_preview(self.source)

    def show_preview(self, path):
        pixmap = QPixmap(str(path))
        self.preview.setPixmap(pixmap.scaled(560, 350, Qt.AspectRatioMode.KeepAspectRatio,
                                             Qt.TransformationMode.SmoothTransformation))

    def install_model(self):
        if self.job is None:
            self.start_job(ImageJob())

    def generate(self):
        if self.job is not None:
            return
        from flux_backend import is_flux_model
        folder=Path(self.model_dir.text().strip()) if self.model_dir.text().strip() else None
        if not image_ready(folder) and not (folder and is_flux_model(folder)):
            QMessageBox.information(self, "Image setup required", "Install the local image model first.")
            return
        mode = self.mode.currentData()
        editing = mode in ("edit", "unremember")
        needs_source = mode == "edit"
        if (needs_source and self.source is None) or not self.prompt.toPlainText().strip():
            QMessageBox.information(self, "Image prompt required", "Enter a prompt; image editing also needs a source image.")
            return
        from ttv_core import read_settings, save_settings
        from style_library import compose, shape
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
        width, height = shape(self.shape_pick.currentData()) or (None, None)
        from style_library import style as lookup_style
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
        if mode == "unremember":
            from output_paths import default_target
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
        from output_paths import default_target
        default = "TTV-image-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".png"
        name, _ = QFileDialog.getSaveFileName(self, "Save image",
            str(default_target("image", default, settings.get("output_root"))), "PNG (*.png)")
        if name:
            settings.update({"image_model_dir": self.model_dir.text().strip(),
                             "image_lora": self.lora.text().strip()})
            save_settings(settings)
            self.start_job(ImageJob(shared | {"output": Path(name), "count": self.batch_count.value(), "save_metadata":self.save_metadata.isChecked(), "image_guidance":self.image_guidance.value(), "embeddings":[self.embedding_pick.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.embedding_pick.count()) if self.embedding_pick.item(i).checkState()==Qt.CheckState.Checked]}))

    def start_job(self, job):
        owner = self.window()
        if getattr(owner, "worker", None) is not None:
            QMessageBox.information(self, "Voice or avatar task running", "Wait for or cancel the active task first.")
            job.deleteLater()
            return
        self.job = job
        self.progress_log.clear()
        self.save_draft()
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
        self.status.setText("Image saved: " + output if output else "Local image model installed and CPU-tested")
        if output:
            self.last_output = Path(output)
            self.persona_button.setEnabled(self.last_output.suffix.lower() != ".gif")
            self.show_preview(output)

    def failed(self, message):
        self.status.setText(message)
        QMessageBox.warning(self,"Image task failed",message)

    def released(self):
        self.progress.setProperty("ttvActive",False)
        job, self.job = self.job, None
        if job:
            job.deleteLater()
        self.install.setEnabled(True)
        self.render.setEnabled(True)
        self.pick.setEnabled(True)
        self.cancel.setEnabled(False)
        self.progress.setRange(0,100)
        self.progress.setValue(100 if image_ready() else 0)
