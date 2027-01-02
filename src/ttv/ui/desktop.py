"""BG Gremlin Group — TTV desktop application (Qt, CPU only)."""
from __future__ import annotations

from ttv.core.paths import resource_root

import base64
import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

from ttv.core.portable_state import configure as configure_portable_storage
configure_portable_storage()

from PySide6.QtCore import Qt, QThread, QTimer, QUrl, Signal, QPropertyAnimation
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QLinearGradient
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog,
    QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QInputDialog,
    QMessageBox, QProgressBar, QPushButton, QScrollArea, QSizePolicy,
    QSpacerItem, QSplitter, QTabWidget, QTextEdit, QToolButton, QVBoxLayout, QWidget,
)

from ttv.voice.ttv_core import (
    CATALOGUE, VOICE_BY_KEY, Voice, export_audio, install_voice,
    model_files, new_preview_path, read_settings, ready, save_settings,
    rescan_voice_library, speaker_options, synthesize,
)
from ttv.core.optional_engines import (
    engine_ready, import_kokoro_pt, install_engine, pt_style_environment, run_engine, normalise_reference,
)
from ttv.voice.ttv_core import imported_voice_catalogue, imported_style_root
from ttv.voice.character_studio import ActorLibrary, parse_dialogue, render_dialogue
from ttv.media.avatar_studio import AvatarLibrary, portrait_image, render_avatar
from ttv.media.neural_avatar import install_neural_avatar, neural_ready
from ttv.voice.voice_discovery import choose_voice_source
from ttv.voice.optional_worker import SUPPORTED_NANO_TAGS
from ttv.image.image_panel import ImageStudio
from ttv.phone.web_panel import WebStudioPanel
from ttv.phone.phone_panel import PhoneAccessController, PhoneAccessDialog
from ttv.printing.print_panel import PrintStudio
from ttv.ui.ui_controls import install_combo_wheel_guard

ADVANCED = [
    Voice("chatterbox_nano", "Nano · Reference voice", "Chatterbox", "English",
          description="CPU cloning · your reference recording"),
    Voice("openvoice_v2", "OpenVoice V2 · Voice conversion", "OpenVoice", "English",
          description="CPU timbre conversion · choose a Kokoro base"),
]
ALL_UI_VOICES = CATALOGUE + ADVANCED
UI_VOICE_BY_KEY = {v.key: v for v in ALL_UI_VOICES}
ENGINE_IDS = {"Chatterbox": "chatterbox", "OpenVoice": "openvoice"}


APP_TITLE = "TTV · Text to Various | BG Gremlin Group"
PURPLE = "#A96AFF"
CSS = """
QWidget { color: #F1ECFA; font-family: 'Segoe UI', Arial, sans-serif; font-size: 13px; }
QWidget#sidebar { background-color: #100D17; border-right: 1px solid #3A284D; }
QFrame#panel { background-color: rgba(22, 17, 32, 238); border: 1px solid #372A4B; border-radius: 17px; }
QFrame#mini { background-color: #21172F; border: 1px solid #403054; border-radius: 12px; }
QLabel#eyebrow { font-size: 11px; font-weight: 800; color: #AE80EA; letter-spacing: 2px; }
QLabel#heading { font-size: 29px; font-weight: 800; color: #FFFFFF; }
QLabel#title { font-size: 19px; font-weight: 750; color: #F5EEFF; }
QLabel#muted { color: #A99EB7; }
QLabel#stat { color: #D9C2FF; font-size: 19px; font-weight: 750; }
QTextEdit, QLineEdit, QComboBox, QDoubleSpinBox {
    background-color: #100E19; color: #F4EDFF; border: 1px solid #48335F;
    border-radius: 9px; padding: 10px 12px; selection-background-color: #6E39B5;
}
QTextEdit:focus, QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus { border: 1px solid #B782FF; }
QTextEdit { font-size: 14px; line-height: 1.5; }
QComboBox { min-height: 18px; }
QComboBox::drop-down { border: none; width: 25px; }
QComboBox QAbstractItemView { background: #1E152C; border: 1px solid #8257AD; selection-background-color: #513276; }
QPushButton {
    border: 1px solid #4B375F; border-radius: 10px; background: #251A35;
    padding: 11px 16px; font-weight: 650; color: #EEE5F9;
}
QPushButton:hover { background-color: #3B2853; border-color: #9861D2; }
QPushButton:pressed { background-color: #563573; }
QPushButton:disabled { color: #736883; background: #1B1722; border-color: #33283E; }
QPushButton#primary { background: #8244CE; color: #FFFFFF; border: 1px solid #AC72F4; }
QPushButton#primary:hover { background: #9B59E3; }
QPushButton#secondary { background: #311D49; border-color: #7045A0; }
QPushButton#quiet { background: transparent; border-color: #3C2E4B; }
QProgressBar { background: #130F1E; border: 1px solid #3D2C51; border-radius: 6px; height: 12px; text-align: center; color: transparent; }
QProgressBar::chunk { background: #AD70F5; border-radius: 5px; }
QCheckBox { spacing: 10px; color: #D7CDE4; }
QCheckBox::indicator { height: 15px; width: 15px; border: 1px solid #8163A4; border-radius: 4px; background: #181022; }
QCheckBox::indicator:checked { background: #9451D7; }
QTabBar::tab { background: #171121; color: #A99EB7; padding: 7px 14px; border: 1px solid #2A2038; border-bottom: none; border-top-left-radius: 6px; border-top-right-radius: 6px; margin-right: 3px; }
QTabBar::tab:selected { background: #241A33; color: #F1ECFA; border-color: #4B375F; }
QTabBar::tab:hover { color: #D9C2FF; }
QTabWidget::pane { border: 1px solid #2A2038; border-radius: 6px; top: -1px; }
QScrollBar:horizontal { background: #171121; height: 9px; border: none; }
QScrollBar::handle:horizontal { background: #59416B; border-radius: 4px; min-width: 26px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; }
QHeaderView::section { background: #1E152C; color: #F1ECFA; border: none; padding: 4px; }
QScrollBar:vertical { background: #171121; width: 9px; border: none; }
QScrollBar::handle:vertical { background: #59416B; border-radius: 4px; min-height: 26px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
"""

def bundled_asset(filename: str) -> Path:
    root = resource_root()
    return root / "assets" / filename


def branded_pixmap() -> QPixmap:
    """Load the user-provided logo shipped in the EXE without external files."""
    pix = QPixmap()
    try:
        encoded = bundled_asset("brand_logo.b64").read_text(encoding="ascii").strip()
        pix.loadFromData(base64.b64decode(encoded, validate=True), "PNG")
    except (OSError, ValueError):
        pass
    return pix


class CarbonBackground(QWidget):
    """Subtle procedural woven-carbon texture; no external image dependency."""
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, QColor("#140F1D"))
        gradient.setColorAt(1, QColor("#07060B"))
        painter.fillRect(self.rect(), gradient)
        painter.setPen(QPen(QColor(104, 72, 134, 18), 1))
        for y in range(0, self.height(), 12):
            offset = 6 if (y // 12) % 2 else 0
            for x in range(-12 + offset, self.width(), 12):
                painter.drawLine(x, y, x + 7, y + 7)
                painter.drawLine(x + 7, y, x, y + 7)
        painter.end()

class Job(QThread):
    update = Signal(float, str)
    success = Signal(object)
    failure = Signal(str)

    def __init__(self, kind: str, **params):
        super().__init__()
        self.kind, self.params = kind, params

    def run(self):
        try:
            if self.kind == "download":
                install_voice(self.params["voice"], self.params["directory"],
                              self.update.emit, self.isInterruptionRequested)
                self.success.emit("download")
            elif self.kind == "engine_install":
                kind = self.params["engine"]
                install_engine(kind, self.update.emit, self.isInterruptionRequested)
                self.success.emit(("engine_install", kind))
            elif self.kind == "import_pt":
                try:
                    pt_style_environment()
                except RuntimeError:
                    install_engine("ptstyle", lambda p, s: self.update.emit(p * .7, s),
                                   self.isInterruptionRequested)
                name = import_kokoro_pt(
                    self.params["source"], lambda p, s: self.update.emit(.7 + p * .3, s),
                    self.isInterruptionRequested)
                self.success.emit(("import_pt", name))
            elif self.kind == "generate":
                voice = self.params["voice"]
                directory = self.params["directory"]
                kind = ENGINE_IDS.get(voice.engine)
                if not kind and not ready(voice, directory):
                    self.update.emit(0, "Installing voice model files (first use)")
                    install_voice(voice, directory, lambda p, s: self.update.emit(p * 0.6, s),
                                  self.isInterruptionRequested)
                if self.isInterruptionRequested():
                    raise InterruptedError("Generation cancelled")
                wav = new_preview_path()
                try:
                    if kind:
                        base = None
                        if kind == "openvoice":
                            base_voice = VOICE_BY_KEY[self.params["base_voice"]]
                            base = new_preview_path()
                            synthesize(base_voice, directory, self.params["text"],
                                       self.params["speed"], base, None,
                                       lambda p, s: self.update.emit(p * 0.3, s),
                                       self.isInterruptionRequested)
                        try:
                            run_engine(kind, self.params["text"],
                                       self.params["reference"], wav, self.params["speed"],
                                       lambda p, s: self.update.emit(0.3 + p * 0.7, s),
                                       self.isInterruptionRequested, base_audio=base,
                                       reference_start=self.params.get("reference_start", 0),
                                       reference_duration=self.params.get("reference_duration", 20))
                        finally:
                            if base:
                                base.unlink(missing_ok=True)
                    else:
                        synthesize(voice, directory, self.params["text"], self.params["speed"],
                                   wav, self.params["speaker_id"],
                                   lambda p, s: self.update.emit(0.6 + p * 0.4, s),
                                   self.isInterruptionRequested)
                except Exception:
                    wav.unlink(missing_ok=True)
                    raise
                self.success.emit(("generate", str(wav)))
            elif self.kind == "reference_preview":
                wav = new_preview_path()
                try:
                    normalise_reference(self.params["reference"], wav, self.update.emit,
                        self.isInterruptionRequested, start_seconds=self.params["start"],
                        duration_seconds=self.params["duration"])
                except Exception:
                    wav.unlink(missing_ok=True)
                    raise
                self.success.emit(("reference_preview", str(wav)))
            elif self.kind == "actor_profile":
                profile = self.params["library"].add_profile(
                    self.params["name"], self.params["recording"],
                    self.params["engine"], self.params["base_voice"],
                    self.update.emit, self.isInterruptionRequested,
                    start_seconds=self.params.get("reference_start", 0),
                    duration_seconds=self.params.get("reference_duration", 20))
                self.success.emit(("actor_profile", profile.id, profile.name))
            elif self.kind == "neural_install":
                install_neural_avatar(self.update.emit, self.isInterruptionRequested)
                self.success.emit(("neural_install", "Neural CPU talking-head engine installed"))
            elif self.kind == "avatar_render":
                output = render_avatar(
                    self.params["photo"], self.params["audio"], self.params["output"],
                    mouth_x=self.params["mouth_x"], mouth_y=self.params["mouth_y"],
                    mouth_width=self.params["mouth_width"],
                    intensity=self.params["intensity"],
                    style=self.params["style"], resolution=self.params["resolution"],
                    fps=self.params["fps"],
                    progress=self.update.emit, cancelled=self.isInterruptionRequested)
                self.success.emit(("avatar_render", str(output)))
            elif self.kind == "render_project":
                result = render_dialogue(
                    self.params["library"], self.params["script"],
                    self.params["output"], self.params["directory"],
                    self.update.emit, self.isInterruptionRequested)
                self.success.emit(("render_project", str(result.directory), str(result.master_wav)))
            elif self.kind == "export":
                export_audio(self.params["wav"], self.params["output"])
                self.success.emit(("export", str(self.params["output"])))
            elif self.kind == "dependencies":
                if getattr(sys, "frozen", False):
                    raise RuntimeError("Packaged builds include Python dependencies. Rebuild if a module is missing.")
                commands = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check",
                            "kokoro-onnx", "piper-tts", "soundfile", "imageio-ffmpeg", "Pillow"]
                self.update.emit(0.1, "Installing missing Python packages into this interpreter")
                subprocess.run(commands, check=True, capture_output=True, text=True,
                               timeout=1800, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                self.update.emit(1, "Runtime dependencies installed")
                self.success.emit("dependencies")
            elif self.kind == "voice_dataset":
                from ttv.voice.voice_training import prepare_dataset
                report = prepare_dataset(self.params["folder"], self.params["out"],
                                         speaker=self.params["speaker"],
                                         transcribe_with=self.params.get("transcribe"),
                                         progress=self.update.emit,
                                         cancelled=self.isInterruptionRequested)
                self.success.emit(("voice_dataset", report["segments"], report["minutes"],
                                   report["advice"], str(self.params["out"])))
            elif self.kind == "voice_import":
                from ttv.voice.voice_import import import_folder
                report = import_folder(self.params["library"], self.params["folder"],
                                       engine=self.params["engine"],
                                       base_voice=self.params["base_voice"],
                                       catalog_csv=self.params.get("catalog"),
                                       progress=self.update.emit,
                                       cancelled=self.isInterruptionRequested)
                self.success.emit(("voice_import", len(report["imported"]),
                                   len(report["skipped"]), len(report["failed"])))
            elif self.kind == "voice_cards":
                from ttv.voice.voice_cards import cards_from_folder, find_ffmpeg
                cards = cards_from_folder(self.params["folder"], self.params["out"],
                                          ffmpeg=find_ffmpeg(), progress=self.update.emit,
                                          cancelled=self.isInterruptionRequested)
                self.success.emit(("voice_cards", len(cards), str(self.params["out"])))
            else:
                raise ValueError(f"Unknown task: {self.kind}")
        except InterruptedError as exc:
            self.failure.emit(str(exc))
        except subprocess.CalledProcessError as exc:
            details = (exc.stderr or exc.stdout or str(exc)).strip()
            self.failure.emit(details[-3000:])
        except Exception as exc:
            self.failure.emit(f"{type(exc).__name__}: {exc}")

class AvatarPhotoPreview(QLabel):
    """Click the mouth center on the exact square crop used for MP4 output."""

    mouthClicked = Signal(float, float)

    def __init__(self):
        super().__init__()
        self.setObjectName("avatarPhotoPreview")
        self.setFixedSize(360, 360)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(
            "QLabel#avatarPhotoPreview { background: #120E1D; "
            "border: 1px solid #6C4792; border-radius: 9px; }")
        self.setText("Import your portrait to position its mouth")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.pixmap() is not None:
            point = event.position()
            self.mouthClicked.emit(
                max(.04, min(.96, point.x() / self.width())),
                max(.04, min(.96, point.y() / self.height())))
            event.accept()
        else:
            super().mousePressEvent(event)


class Studio(QMainWindow):
    def __init__(self, *, playback_device=True):
        install_combo_wheel_guard()
        super().__init__()
        self.config = read_settings()
        self._voice_dir = Path(str(self.config["voice_dir"])).expanduser()
        if os.environ.get("TTV_VOICE_SOURCE"):
            # Explicit per-session override for a different user's voice folder.
            self._voice_dir = Path(os.environ["TTV_VOICE_SOURCE"]).expanduser()
        elif not self._voice_dir.is_dir():
            # Stale settings must not hide already installed models in a
            # redirected Windows Desktop, OneDrive or repository voices folder.
            found = choose_voice_source()
            if found.is_dir():
                self._voice_dir = found
        self.preview: Path | None = None
        self.worker: Job | None = None
        # Phone access is OFF until the sidebar toggle is used, and it is stopped when
        # the window closes, so a closed app never leaves a listener behind.
        from ttv.core.studio_service import StudioService
        from ttv.phone.phone_panel import phone_root
        self.local_studio = StudioService(phone_root() / "studio")
        self.phone = PhoneAccessController(service=self.local_studio)
        self._reference_audio: Path | None = None
        self.actor_reference: Path | None = None
        self.actor_project_id: str | None = None
        self.actor_last_render_dir: Path | None = None
        self.actor_library: ActorLibrary | None = None
        self.actor_library_error = ""
        try:
            self.actor_library = ActorLibrary()
        except (ValueError, OSError, TypeError, KeyError) as error:
            # A damaged character library must never prevent existing TTV use.
            self.actor_library_error = str(error)
        self.avatar_library: AvatarLibrary | None = None
        self.avatar_library_error = ""
        self.avatar_external_audio: Path | None = None
        self.avatar_last_video: Path | None = None
        try:
            self.avatar_library = AvatarLibrary()
        except (ValueError, OSError, TypeError, KeyError) as error:
            # An invalid avatar index must not break voice and actor rendering.
            self.avatar_library_error = str(error)
        # Headless/visual QA can exercise unrelated studios without repeatedly
        # opening physical Windows audio endpoints. Normal launches keep playback.
        self.audio_output = QAudioOutput(self) if playback_device else None
        if self.audio_output is not None:self.audio_output.setVolume(0.9)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.audio_output)
        self.player.playbackStateChanged.connect(self._playback_changed)
        self.player.mediaStatusChanged.connect(self._media_status_changed)
        self.player.positionChanged.connect(self._position_changed)
        self.player.durationChanged.connect(self._duration_changed)
        self.player.errorOccurred.connect(self._player_error)
        self._media_duration = 0
        self._task_progress = False
        self.setWindowTitle(APP_TITLE)
        brand = branded_pixmap()
        if not brand.isNull():
            self.setWindowIcon(QIcon(brand))
        self.resize(1200, 760)
        self.setMinimumSize(900, 540)
        self._construct()
        self._refresh_voices()
        self._refresh_state()
        self._status("Ready · CPU inference · No GPU required")
        QTimer.singleShot(400, self._check_dependencies)

    def _label(self, text: str, role: str = "muted") -> QLabel:
        item = QLabel(text)
        item.setObjectName(role)
        item.setWordWrap(True)
        return item

    def _panel(self, layout: QVBoxLayout | QHBoxLayout) -> QFrame:
        card = QFrame()
        card.setObjectName("panel")
        card.setLayout(layout)
        return card

    def _construct(self):
        canvas = CarbonBackground()
        self.setCentralWidget(canvas)
        outer = QHBoxLayout(canvas)
        self.workflow_splitter=QSplitter(Qt.Orientation.Horizontal)
        self.workflow_splitter.setChildrenCollapsible(False);outer.addWidget(self.workflow_splitter)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        sidebar = QWidget(objectName="sidebar")
        sidebar.setMinimumWidth(180)
        side = QVBoxLayout(sidebar)
        self.sidebar_layout=side
        side.setContentsMargins(24, 26, 24, 25)
        side.setSpacing(17)
        side.setAlignment(Qt.AlignmentFlag.AlignTop)
        logo = QLabel()
        self.sidebar_logo=logo
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pix = branded_pixmap()
        self.sidebar_brand_pixmap=pix
        if not pix.isNull():
            logo.setPixmap(pix.scaled(184, 184, Qt.AspectRatioMode.KeepAspectRatio,
                                      Qt.TransformationMode.SmoothTransformation))
        else:
            logo.setText("BG\nGREMLIN\nGROUP")
        logo.setFixedHeight(184)
        side.addWidget(logo)
        side.addWidget(self._label("BG GREMLIN GROUP", "eyebrow"))
        self.sidebar_title=self._label('TEXT TO VARIOUS','title');side.addWidget(self.sidebar_title)
        self.sidebar_tagline=self._label('Offline creative and intelligence workflows.');side.addWidget(self.sidebar_tagline)
        from ttv.ui.workflow_sidebar import WorkflowSidebar
        self.workflow_sidebar=WorkflowSidebar(self);side.addWidget(self.workflow_sidebar)
        self.voice_sidebar=QWidget();voice_side=QVBoxLayout(self.voice_sidebar);voice_side.setContentsMargins(0,0,0,0)
        side.addWidget(self.voice_sidebar)
        voice_side.addWidget(self._label("VOICE LIBRARY", "eyebrow"))
        self.library_count = self._label("", "stat")
        voice_side.addWidget(self.library_count)
        self.storage_label = self._label("")
        self.storage_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        voice_side.addWidget(self.storage_label)
        change = QPushButton("Change voice folder")
        change.setObjectName("quiet")
        change.clicked.connect(self._change_directory)
        voice_side.addWidget(change)
        open_folder = QPushButton("Open voice folder")
        open_folder.setObjectName("quiet")
        open_folder.clicked.connect(self._open_directory)
        voice_side.addWidget(open_folder)
        import_pt = QPushButton("Import Kokoro .pt voice")
        import_pt.setObjectName("quiet")
        import_pt.clicked.connect(self._choose_pt_import)
        voice_side.addWidget(import_pt)
        self.phone_sidebar_toggle=QPushButton('Phone access · optional');self.phone_sidebar_toggle.setObjectName('quiet')
        self.phone_sidebar_toggle.setCheckable(True);self.phone_sidebar_toggle.setChecked(False)
        self.phone_sidebar_toggle.toggled.connect(self.toggle_sidebar_phone);side.addWidget(self.phone_sidebar_toggle)
        self.phone_sidebar_group=QWidget();phone_side=QVBoxLayout(self.phone_sidebar_group);phone_side.setContentsMargins(0,0,0,0)
        side.addWidget(self.phone_sidebar_group)
        phone_side.addWidget(self._label("PHONE ACCESS", "eyebrow"))
        self.phone_status = self._label(self.phone.status())
        self.phone_status.setWordWrap(True)
        phone_side.addWidget(self.phone_status)
        self.phone_toggle = QPushButton("Turn phone access on")
        self.phone_toggle.setObjectName("quiet")
        self.phone_toggle.clicked.connect(self._toggle_phone_access)
        phone_side.addWidget(self.phone_toggle)
        phone = QPushButton("Phone access settings…")
        phone.setObjectName("quiet")
        phone.clicked.connect(self._open_phone_access)
        phone_side.addWidget(phone)
        self.sidebar_tail_stretch_index=side.count();side.addSpacing(8)
        side.addWidget(self._label("MODEL SOURCES", "eyebrow"))
        self.context_sources=self._label("Local CPU engines and installed models.")
        side.addWidget(self.context_sources)
        side.addWidget(self._label("TTV / BG Gremlin Group  •  v1.0"))
        sidebar_scroll = QScrollArea()
        self.sidebar_scroll=sidebar_scroll
        sidebar_scroll.setObjectName("sidebarScroll")
        sidebar_scroll.setWidgetResizable(True)
        sidebar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sidebar_scroll.setFrameShape(QFrame.Shape.NoFrame)
        sidebar_scroll.setMinimumWidth(210);sidebar_scroll.setMaximumWidth(560)
        sidebar_scroll.setWidget(sidebar)
        # The sidebar can scroll vertically at 125-200% display scaling or
        # when the window is shortened; logo and controls are never clipped.
        sidebar_scroll.setStyleSheet(
            "QScrollArea#sidebarScroll { background: #100D17; border: none;"
            " border-right: 1px solid #3A284D; }"
        )
        self.workflow_splitter.addWidget(sidebar_scroll)

        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setStyleSheet("QScrollArea { background: transparent; border: none; } QScrollArea > QWidget > QWidget { background: transparent; }")
        main = QWidget()
        main_layout = QVBoxLayout(main)
        main_layout.setContentsMargins(35, 29, 35, 27)
        main_layout.setSpacing(22)

        header = QHBoxLayout()
        headline = QVBoxLayout()
        headline.setSpacing(3)
        headline.addWidget(self._label("CREATION DESK  /  TTV", "eyebrow"))
        headline.addWidget(self._label("Voiceover Studio", "heading"))
        headline.addWidget(self._label("Write, audition, and export broadcast-ready narration."))
        header.addLayout(headline)
        header.addStretch()
        badge = self._label("●  LOCAL CPU MODE", "eyebrow")
        badge.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        header.addWidget(badge)
        main_layout.addLayout(header)

        content = QHBoxLayout()
        content.setSpacing(18)
        editor_layout = QVBoxLayout()
        editor_layout.setContentsMargins(21, 22, 21, 22)
        editor_layout.setSpacing(14)
        editor_layout.addWidget(self._label("NARRATION SCRIPT", "eyebrow"))
        editor_layout.addWidget(self._label("Your text", "title"))
        self.text = QTextEdit()
        self.text.setPlaceholderText("Type or paste the exact narration you want spoken…")
        self.text.setMinimumHeight(310)
        self.text.textChanged.connect(self._text_changed)
        editor_layout.addWidget(self.text, stretch=1)
        editor_layout.addWidget(self._label(
            "CHATTERBOX NANO EXPRESSIONS · exact supported tags", "eyebrow"))
        self.expression_tag = QComboBox()
        self.expression_tag.addItems(SUPPORTED_NANO_TAGS)
        editor_layout.addWidget(self.expression_tag)
        insert_expression = QPushButton("Insert expression in narration")
        insert_expression.setObjectName("quiet")
        insert_expression.clicked.connect(
            lambda: self._insert_expression(self.text, self.expression_tag))
        editor_layout.addWidget(insert_expression)
        editor_layout.addWidget(self._label(
            "Expression tokens work with Chatterbox Nano; other engines "
            "may pronounce them as text."))
        self.char_count = self._label("0 characters")
        editor_layout.addWidget(self.char_count)
        content.addWidget(self._panel(editor_layout), stretch=3)

        choices = QVBoxLayout()
        choices.setContentsMargins(20, 22, 20, 22)
        choices.setSpacing(12)
        choices.addWidget(self._label("VOICE ENGINE", "eyebrow"))
        choices.addWidget(self._label("Choose a narrator", "title"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search name, accent, or engine")
        self.search.textChanged.connect(self._refresh_voices)
        choices.addWidget(self.search)
        self.voice_combo = QComboBox()
        self.voice_combo.currentIndexChanged.connect(self._voice_changed)
        choices.addWidget(self.voice_combo)
        self.voice_description = self._label("")
        choices.addWidget(self.voice_description)
        self.advanced_settings = QWidget()
        advanced_layout = QVBoxLayout(self.advanced_settings)
        advanced_layout.setContentsMargins(0, 2, 0, 5)
        advanced_layout.setSpacing(9)
        advanced_layout.addWidget(self._label("REFERENCE SPEAKER RECORDING", "eyebrow"))
        self.ref_name = self._label("No reference recording selected")
        self.ref_name.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        advanced_layout.addWidget(self.ref_name)
        pick_audio = QPushButton("Choose MP3 / MP4 / WAV reference…")
        pick_audio.setObjectName("quiet")
        pick_audio.clicked.connect(self._choose_reference)
        advanced_layout.addWidget(pick_audio)
        self.reference_start = QDoubleSpinBox()
        self.reference_start.setRange(0, 86400)
        self.reference_start.setSuffix(" s")
        self.reference_duration = QDoubleSpinBox()
        self.reference_duration.setRange(6, 20)
        self.reference_duration.setValue(15)
        self.reference_duration.setSuffix(" s")
        advanced_layout.addWidget(self._label("Reference start / excerpt length"))
        advanced_layout.addWidget(self.reference_start)
        advanced_layout.addWidget(self.reference_duration)
        preview_reference = QPushButton("Preview selected reference excerpt")
        preview_reference.clicked.connect(self._preview_reference)
        advanced_layout.addWidget(preview_reference)
        self.base_label = self._label("OPENVOICE BASE NARRATOR", "eyebrow")
        advanced_layout.addWidget(self.base_label)
        self.base_voice = QComboBox()
        for preset in CATALOGUE:
            if preset.engine == "Kokoro":
                self.base_voice.addItem(f"{preset.name} · {preset.accent}", preset.key)
        self.base_voice.setCurrentIndex(max(0, self.base_voice.findData("bf_emma")))
        advanced_layout.addWidget(self.base_voice)
        self.advanced_tip = self._label(
            "For Chatterbox, choose 6–20 seconds of one speaker without music or another voice. "
            "Use the start control to skip an interviewer or introduction, then preview the excerpt.")
        advanced_layout.addWidget(self.advanced_tip)
        self.advanced_settings.setVisible(False)
        choices.addWidget(self.advanced_settings)
        self.download_button = QPushButton("Download selected voice")
        self.download_button.setObjectName("secondary")
        self.download_button.clicked.connect(self._download)
        choices.addWidget(self.download_button)
        choices.addSpacing(5)
        choices.addWidget(self._label("SPEAKER", "eyebrow"))
        self.speaker_combo = QComboBox()
        choices.addWidget(self.speaker_combo)
        choices.addWidget(self._label("SPEAKING SPEED", "eyebrow"))
        self.speed = QDoubleSpinBox()
        self.speed.setMinimum(0.7)
        self.speed.setMaximum(1.3)
        self.speed.setSingleStep(0.05)
        self.speed.setDecimals(2)
        self.speed.setSuffix(" ×")
        try:
            self.speed.setValue(float(self.config["speed"]))
        except (ValueError, TypeError):
            self.speed.setValue(1.0)
        self.speed.valueChanged.connect(self._save_preferences)
        choices.addWidget(self.speed)
        choices.addStretch()
        self.generate_button = QPushButton("✦  Generate voiceover")
        self.generate_button.setObjectName("primary")
        self.generate_button.clicked.connect(self._generate)
        choices.addWidget(self.generate_button)
        content.addWidget(self._panel(choices), stretch=2)
        main_layout.addLayout(content, stretch=1)

        foot = QHBoxLayout()
        foot.setSpacing(15)
        player = QVBoxLayout()
        player.setContentsMargins(19, 17, 19, 17)
        player.setSpacing(11)
        player.addWidget(self._label("PLAYBACK & TASK STATUS", "eyebrow"))
        playback = QHBoxLayout()
        self.play_button = QPushButton("▶  Play")
        self.play_button.clicked.connect(self._play)
        self.stop_button = QPushButton("■  Stop")
        self.stop_button.setObjectName("quiet")
        self.stop_button.clicked.connect(self._stop_playback)
        self.cancel_button = QPushButton("Cancel task")
        self.cancel_button.setObjectName("quiet")
        self.cancel_button.clicked.connect(self._cancel)
        playback.addWidget(self.play_button)
        playback.addWidget(self.stop_button)
        playback.addWidget(self.cancel_button)
        playback.addStretch()
        player.addLayout(playback)
        player.addWidget(self._label("TASK PROGRESS", "eyebrow"))
        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("taskProgress")
        self.progress_bar.setValue(0)
        self.progress_bar.setProperty("ttvActive",False)
        self.progress_bar.setAccessibleName("Task progress")
        player.addWidget(self.progress_bar)
        player.addWidget(self._label("PLAYBACK POSITION", "eyebrow"))
        self.playback_bar = QProgressBar()
        self.playback_bar.setObjectName("playbackProgress")
        self.playback_bar.setValue(0)
        self.playback_bar.setAccessibleName("Audio playback position")
        player.addWidget(self.playback_bar)
        self.status = self._label("Ready")
        player.addWidget(self.status)
        foot.addWidget(self._panel(player), stretch=3)

        export = QVBoxLayout()
        export.setContentsMargins(19, 17, 19, 17)
        export.setSpacing(11)
        export.addWidget(self._label("EXPORT AUDIO", "eyebrow"))
        self.format = QComboBox()
        self.format.addItem("MP3 · High quality", "mp3")
        self.format.addItem("WAV · Lossless", "wav")
        self.format.setCurrentIndex(0 if self.config.get("format") != "wav" else 1)
        self.format.currentIndexChanged.connect(self._save_preferences)
        export.addWidget(self.format)
        self.export_button = QPushButton("Export to file")
        self.export_button.setObjectName("primary")
        self.export_button.clicked.connect(self._export)
        export.addWidget(self.export_button)
        foot.addWidget(self._panel(export), stretch=2)
        main_layout.addLayout(foot)

        area.setWidget(main)
        tabs = QTabWidget()
        tabs.setObjectName("studioTabs")
        tabs.addTab(area, "Voiceover Studio")
        tabs.addTab(self._build_actor_tab(), "Character Actor Studio")
        tabs.addTab(self._build_avatar_tab(), "Avatar Studio")
        self.image_studio = ImageStudio(self)
        tabs.addTab(self.image_studio, "Image Studio")
        self.print_studio = PrintStudio(self)
        tabs.addTab(self.print_studio, "Print Studio")
        self.web_studio = WebStudioPanel(self)
        from ttv.ui.native_studios import ChatPane,ModelsPane,OutputsPane,MemePane,GifPane,ClonePane
        self.clone_studio=ClonePane(self);tabs.addTab(self.clone_studio,"Voice Cloning")
        self.image_edit_studio=ImageStudio(self,workflow_id='image-edit',default_mode='edit');tabs.addTab(self.image_edit_studio,"Image to Image")
        self.unremember_studio=ImageStudio(self,workflow_id='unremember',default_mode='unremember');tabs.addTab(self.unremember_studio,"Unremembering")
        self.image_studios=[self.image_studio,self.image_edit_studio,self.unremember_studio]
        self.chat_studio=ChatPane(self);tabs.addTab(self.chat_studio,"GGUF Chat")
        self.persona_studio=ChatPane(self,persona=True);tabs.addTab(self.persona_studio,"Personas")
        from ttv.agents.agent_panel import AgentPane
        self.agent_studio=AgentPane(self);tabs.addTab(self.agent_studio,"Agent Studio")
        from ttv.training.training_panel import TrainingPane
        self.training_studio=TrainingPane(self);tabs.addTab(self.training_studio,'Model Training')
        from ttv.media.video_panel import VideoPane
        self.video_studio=VideoPane(self);tabs.addTab(self.video_studio,'Text to Video')
        self.meme_studio=MemePane(self);tabs.addTab(self.meme_studio,"Meme Maker")
        self.gif_studio=GifPane(self);tabs.addTab(self.gif_studio,"GIF Maker")
        self.models_studio=ModelsPane(self);tabs.addTab(self.models_studio,"Models")
        self.outputs_studio=OutputsPane(self);tabs.addTab(self.outputs_studio,"Outputs")
        tabs.addTab(self.web_studio,"Phone Access")
        # Keep all fifteen direct native tabs while putting related work together.
        from ttv.ui.native_studios import TAB_NAMES
        for label in TAB_NAMES:
            index=next(i for i in range(tabs.count()) if tabs.tabText(i)==label)
            panel=tabs.widget(index);tabs.removeTab(index);tabs.addTab(panel,label)
        self.studio_tabs=tabs
        self.workflow_sidebar.build()
        self.native_panels=[self.clone_studio,self.chat_studio,self.persona_studio,self.meme_studio,self.gif_studio,self.models_studio,self.outputs_studio,self.agent_studio,self.training_studio,self.video_studio]
        from ttv.ui.progress_feedback import install as install_progress_feedback
        install_progress_feedback(self)
        workspace=QWidget();workspace_layout=QVBoxLayout(workspace);workspace_layout.setContentsMargins(0,0,0,0)
        tool_row=QHBoxLayout();tool_row.addWidget(QLabel("Choose a tool"));self.tool_picker=QComboBox()
        groups={"Voiceover Studio":"Voice","Voice Cloning":"Voice","Character Actor Studio":"Voice",
                "Image Studio":"Image","Image to Image":"Image","Avatar Studio":"Image / video","Text to Video":"Image / video",
                "Meme Maker":"Creative","GIF Maker":"Creative","Unremembering":"Creative",
                "GGUF Chat":"Chat","Personas":"Chat","Agent Studio":"Intelligence","Model Training":"Intelligence","Print Studio":"Print",
                "Models":"Settings","Outputs":"Settings","Phone Access":"Settings"}
        for i in range(tabs.count()):
            name=tabs.tabText(i);self.tool_picker.addItem(groups[name]+" · "+name)
        tool_row.addWidget(self.tool_picker,1);workspace_layout.addLayout(tool_row);workspace_layout.addWidget(tabs,1)
        self.tool_picker.currentIndexChanged.connect(tabs.setCurrentIndex)
        tabs.currentChanged.connect(self.tool_picker.setCurrentIndex)
        tabs.currentChanged.connect(self.refresh_active_tool)
        self.workflow_splitter.addWidget(workspace)
        self.workflow_splitter.setStretchFactor(0,0);self.workflow_splitter.setStretchFactor(1,1)
        self.update_workflow_sidebar(tabs.currentIndex())
        self.workflow_splitter.splitterMoved.connect(self.persist_sidebar_width)
        self.sidebar_restore_timer=QTimer(self);self.sidebar_restore_timer.setSingleShot(True)
        self.sidebar_restore_timer.timeout.connect(lambda:self.update_workflow_sidebar(self.studio_tabs.currentIndex()))
        self.sidebar_restore_timer.start(0)


    def refresh_active_tool(self,index):
        self.update_workflow_sidebar(index)
        panel=self.studio_tabs.widget(index)
        if panel in (self.chat_studio,self.persona_studio):panel.refresh_models()
        elif panel in self.image_studios and panel.job is None:panel.refresh_models()
        elif panel is self.outputs_studio:panel.refresh()
        elif panel is self.models_studio:panel.refresh()

    def update_workflow_sidebar(self,index):
        panel=self.studio_tabs.widget(index)
        self.workflow_sidebar.select(panel)
        label=self.studio_tabs.tabText(index)
        image_mode=panel in self.image_studios
        self.sidebar_layout.setSpacing(8)
        self.sidebar_layout.setStretchFactor(self.workflow_sidebar,0)
        self.sidebar_layout.setStretch(self.sidebar_tail_stretch_index,0)
        self.sidebar_logo.setFixedHeight(52)
        if not self.sidebar_brand_pixmap.isNull():self.sidebar_logo.setPixmap(self.sidebar_brand_pixmap.scaled(52,52,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        self.sidebar_title.hide();self.sidebar_tagline.hide()
        self.phone_sidebar_toggle.show()
        expanded=self.config.get('sidebar_sections',{}).get(label+'/Phone controls',False)
        self.phone_sidebar_toggle.blockSignals(True);self.phone_sidebar_toggle.setChecked(expanded);self.phone_sidebar_toggle.blockSignals(False)
        self.phone_sidebar_group.setVisible(expanded)
        self.voice_sidebar.setVisible(label in ('Voiceover Studio','Voice Cloning','Character Actor Studio','Avatar Studio'))
        if panel in self.image_studios:text='Installed SD and FLUX CPU pipelines. This studio uses the model and adapter selected above.'
        elif panel in (self.chat_studio,self.persona_studio):text='Installed GGUF models with persistent conversation memory. No image is required.'
        elif panel is self.agent_studio:text='Local GGUF model and independently checked workspace file grants. Shell and desktop tools are not enabled.'
        elif label in ('Meme Maker','GIF Maker'):text='Local media editing and export. No image-generation model or phone connection is needed.'
        elif label=='Print Studio':text='Local relief/lithophane tools and installed depth model. Full 3D reconstruction remains separate.'
        elif label in ('Models','Outputs','Phone Access'):text='Local models, visible outputs and optional user-enabled remote access.'
        else:text='Kokoro, Piper, Chatterbox, OpenVoice and local avatar engines. Existing voice assets are preserved.'
        self.context_sources.setText(text)
        if self.workflow_splitter.count()==2:
            width=int(self.config.get('sidebar_widths',{}).get(label,237))
            available=self.workflow_splitter.width()-self.workflow_splitter.handleWidth()
            if available>=610:self.workflow_splitter.setSizes([max(210,min(560,width)),max(360,available-width)])

    def toggle_sidebar_phone(self,expanded):
        label=self.studio_tabs.tabText(self.studio_tabs.currentIndex())
        self.phone_sidebar_group.setVisible(expanded)
        self.persist_sidebar_section(label+'/Phone controls',expanded)

    def persist_sidebar_width(self,*_):
        name=self.studio_tabs.tabText(self.studio_tabs.currentIndex())
        from ttv.voice.ttv_core import read_settings,save_settings
        settings=dict(read_settings());widths=dict(settings.get('sidebar_widths',{}));widths[name]=self.workflow_splitter.sizes()[0]
        settings['sidebar_widths']=widths;self.config['sidebar_widths']=widths;save_settings(settings)

    def persist_sidebar_section(self,key,expanded):
        from ttv.voice.ttv_core import read_settings,save_settings
        settings=dict(read_settings());sections=dict(settings.get('sidebar_sections',{}));sections[key]=bool(expanded)
        settings['sidebar_sections']=sections;self.config['sidebar_sections']=sections;save_settings(settings)

    def focus_tool(self,page,image=None):
        panels={"images":self.image_studio,"personas":self.persona_studio,"chat":self.chat_studio,"meme":self.meme_studio,"gif":self.gif_studio,"models":self.models_studio,"gallery":self.outputs_studio,"voice":self.clone_studio}
        panel=panels.get(page,self.chat_studio)
        self.studio_tabs.setCurrentWidget(panel)
        if image and panel is self.persona_studio:panel.use_image(image)

    def refresh_local_models(self):
        for panel in (self.chat_studio,self.persona_studio):panel.refresh_models()
        for panel in self.image_studios:panel.refresh_models()

    def _build_actor_tab(self) -> QScrollArea:
        """Keep the original narrator studio untouched in its own tab."""
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        main = QWidget()
        layout = QVBoxLayout(main)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(16)
        layout.addWidget(self._label("CHARACTER ACTOR STUDIO  /  LOCAL CPU", "eyebrow"))
        layout.addWidget(self._label("Voice profiles, actors and vlog dialogue", "heading"))
        layout.addWidget(self._label(
            "Clone from recordings you control, assign named actors, then render "
            "individual tracks and a finished WAV/MP3 with subtitle timings."))

        profiles = QVBoxLayout()
        profiles.setContentsMargins(18, 18, 18, 18)
        profiles.setSpacing(9)
        profiles.addWidget(self._label("PERSISTENT VOICE PROFILES", "eyebrow"))
        profiles.addWidget(self._label("Add a reusable reference voice", "title"))
        self.actor_profile_name = QLineEdit()
        self.actor_profile_name.setPlaceholderText("Voice profile name")
        profiles.addWidget(self.actor_profile_name)
        self.actor_profile_engine = QComboBox()
        self.actor_profile_engine.addItem("Chatterbox Nano · direct cloning", "chatterbox")
        self.actor_profile_engine.addItem("OpenVoice V2 · timbre conversion", "openvoice")
        profiles.addWidget(self.actor_profile_engine)
        profiles.addWidget(self._label("OpenVoice Kokoro base narrator", "muted"))
        self.actor_base_voice = QComboBox()
        for voice in CATALOGUE:
            if voice.engine == "Kokoro":
                self.actor_base_voice.addItem(f"{voice.name} · {voice.accent}", voice.key)
        self.actor_base_voice.setCurrentIndex(max(0, self.actor_base_voice.findData("bf_emma")))
        profiles.addWidget(self.actor_base_voice)
        self.actor_reference_label = self._label("No reference audio chosen")
        profiles.addWidget(self.actor_reference_label)
        select_reference = QPushButton("Choose voice reference (MP3 / MP4 / WAV / FLAC / OGG / M4A)")
        select_reference.clicked.connect(self._actor_choose_reference)
        profiles.addWidget(select_reference)
        self.actor_reference_start = QDoubleSpinBox()
        self.actor_reference_start.setRange(0, 86400)
        self.actor_reference_start.setSuffix(" s")
        self.actor_reference_duration = QDoubleSpinBox()
        self.actor_reference_duration.setRange(6, 20)
        self.actor_reference_duration.setValue(20)
        self.actor_reference_duration.setSuffix(" s")
        profiles.addWidget(self._label("Reference start / excerpt length"))
        profiles.addWidget(self.actor_reference_start)
        profiles.addWidget(self.actor_reference_duration)
        add_profile = QPushButton("Save cloned voice profile")
        add_profile.setObjectName("secondary")
        add_profile.clicked.connect(self._actor_add_profile)
        profiles.addWidget(add_profile)
        profiles.addWidget(self._label("Saved voice profiles", "eyebrow"))
        self.actor_profile_list = QComboBox()
        profiles.addWidget(self.actor_profile_list)
        remove_profile = QPushButton("Delete selected profile copy")
        remove_profile.clicked.connect(self._actor_remove_profile)
        profiles.addWidget(remove_profile)
        export_cards = QPushButton("Export voice model cards…")
        export_cards.setObjectName("secondary")
        export_cards.clicked.connect(self._actor_export_cards)
        profiles.addWidget(export_cards)
        import_folder_button = QPushButton("Import a whole voice folder…")
        import_folder_button.setObjectName("secondary")
        import_folder_button.clicked.connect(self._actor_import_folder)
        profiles.addWidget(import_folder_button)
        dataset_button = QPushButton("Prepare voice training dataset…")
        dataset_button.setObjectName("secondary")
        dataset_button.clicked.connect(self._actor_prepare_dataset)
        profiles.addWidget(dataset_button)
        layout.addWidget(self._panel(profiles))

        actors = QVBoxLayout()
        actors.setContentsMargins(18, 18, 18, 18)
        actors.setSpacing(9)
        actors.addWidget(self._label("CHARACTER CAST", "eyebrow"))
        actors.addWidget(self._label("Assign any cloned or built-in voice", "title"))
        self.actor_character_name = QLineEdit()
        self.actor_character_name.setPlaceholderText("Character name · used in script labels")
        actors.addWidget(self.actor_character_name)
        self.actor_source = QComboBox()
        self.actor_source.currentIndexChanged.connect(self._actor_update_speakers)
        actors.addWidget(self.actor_source)
        actors.addWidget(self._label("Piper VCTK speaker profile", "muted"))
        self.actor_speaker = QComboBox()
        actors.addWidget(self.actor_speaker)
        actors.addWidget(self._label("Character speaking speed", "muted"))
        self.actor_speed = QDoubleSpinBox()
        self.actor_speed.setMinimum(0.7)
        self.actor_speed.setMaximum(1.3)
        self.actor_speed.setDecimals(2)
        self.actor_speed.setSingleStep(0.05)
        self.actor_speed.setValue(1.0)
        actors.addWidget(self.actor_speed)
        add_actor = QPushButton("Add character to cast")
        add_actor.setObjectName("secondary")
        add_actor.clicked.connect(self._actor_add_character)
        actors.addWidget(add_actor)
        actors.addWidget(self._label("Current cast", "eyebrow"))
        self.actor_cast = QComboBox()
        actors.addWidget(self.actor_cast)
        remove_actor = QPushButton("Remove selected character")
        remove_actor.clicked.connect(self._actor_remove_character)
        actors.addWidget(remove_actor)
        layout.addWidget(self._panel(actors))

        scripts = QVBoxLayout()
        scripts.setContentsMargins(18, 18, 18, 18)
        scripts.setSpacing(9)
        scripts.addWidget(self._label("VLOG PROJECT", "eyebrow"))
        scripts.addWidget(self._label("Multi-character dialogue", "title"))
        self.actor_project_name = QLineEdit("Vlog project")
        scripts.addWidget(self.actor_project_name)
        self.actor_script = QTextEdit()
        self.actor_script.setMinimumHeight(250)
        self.actor_script.setPlaceholderText(
            "Character Name: Spoken dialogue\n"
            "Second Character: Reply, with [laugh] for Chatterbox expression")
        scripts.addWidget(self.actor_script)
        scripts.addWidget(self._label(
            "CHATTERBOX NANO ACTING TAGS · exact supported vocabulary", "eyebrow"))
        self.actor_expression_tag = QComboBox()
        self.actor_expression_tag.addItems(SUPPORTED_NANO_TAGS)
        scripts.addWidget(self.actor_expression_tag)
        actor_insert_expression = QPushButton("Insert acting tag at cursor")
        actor_insert_expression.clicked.connect(
            lambda: self._insert_expression(self.actor_script, self.actor_expression_tag))
        scripts.addWidget(actor_insert_expression)
        scripts.addWidget(self._label(
            "Use these native expressions with cloned Chatterbox Nano characters. "
            "For other engines, the tags may be spoken aloud."))
        scripts.addWidget(self._label(
            "Each dialogue starts with an existing character name and a colon. "
            "Following lines continue the same speaker. Chatterbox understands "
            "supported performance tags such as [laugh] and [chuckle]."))
        commands = QHBoxLayout()
        create_project = QPushButton("New")
        create_project.clicked.connect(self._actor_new_project)
        commands.addWidget(create_project)
        open_project = QPushButton("Open")
        open_project.clicked.connect(self._actor_open_project)
        commands.addWidget(open_project)
        save_project = QPushButton("Save project")
        save_project.clicked.connect(self._actor_save_project)
        commands.addWidget(save_project)
        scripts.addLayout(commands)
        self.actor_render_button = QPushButton("Render dialogue · CPU only")
        self.actor_render_button.setObjectName("primary")
        self.actor_render_button.clicked.connect(self._actor_render)
        scripts.addWidget(self.actor_render_button)
        replay = QPushButton("Play last generated dialogue")
        replay.clicked.connect(self._play)
        scripts.addWidget(replay)
        open_render = QPushButton("Open last render folder")
        open_render.clicked.connect(self._actor_open_render_folder)
        scripts.addWidget(open_render)
        cancel_project = QPushButton("Cancel active render")
        cancel_project.clicked.connect(self._cancel)
        scripts.addWidget(cancel_project)
        self.actor_progress_bar = QProgressBar()
        self.actor_progress_bar.setValue(0)
        scripts.addWidget(self.actor_progress_bar)
        self.actor_status = self._label(
            "Exports: dialogue.wav, dialogue.mp3, dialogue.srt, individual tracks and manifest.json")
        scripts.addWidget(self.actor_status)
        layout.addWidget(self._panel(scripts))
        if self.actor_library is None:
            self.actor_status.setText(
                "Character library unavailable; original voiceover studio still works. "
                + self.actor_library_error)
            self.actor_render_button.setEnabled(False)
        else:
            self._actor_refresh()
        layout.addStretch()
        area.setWidget(main)
        return area

    def _build_avatar_tab(self) -> QScrollArea:
        """Photo-first CPU avatar creator; existing voice tabs remain intact."""
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        main = QWidget()
        layout = QVBoxLayout(main)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(16)
        layout.addWidget(self._label("AVATAR STUDIO  /  PHOTO-FIRST CPU", "eyebrow"))
        layout.addWidget(self._label("Make your own photo speak", "heading"))
        layout.addWidget(self._label(
            "Create a neural talking-head video from your own photo and cloned "
            "TTV voice. SadTalker runs on CPU for lip expressions, "
            "head movement and blinking. Use the lightweight option only as "
            "an explicit fallback, or image + narration for long-form MP4. No GPU or cloud service is required."))

        controls = QHBoxLayout()
        controls.setSpacing(16)
        left = QVBoxLayout()
        left.setContentsMargins(18, 18, 18, 18)
        left.setSpacing(10)
        left.addWidget(self._label("YOUR SAVED PORTRAITS", "eyebrow"))
        self.avatar_list = QComboBox()
        self.avatar_list.currentIndexChanged.connect(self._avatar_selected)
        left.addWidget(self.avatar_list)
        import_photo = QPushButton("Import my photo (JPG / PNG / WEBP / BMP)")
        import_photo.setObjectName("secondary")
        import_photo.clicked.connect(self._avatar_import_photo)
        left.addWidget(import_photo)
        delete_photo = QPushButton("Delete saved portrait copy")
        delete_photo.clicked.connect(self._avatar_delete_photo)
        left.addWidget(delete_photo)
        left.addWidget(self._label(
            "Use a front-facing portrait with visible lips. "
            "TTV stores a private copy; the original photo is untouched. "
            "The lip marker is used only by lightweight fallback animation."))
        self.avatar_preview = AvatarPhotoPreview()
        self.avatar_preview.mouthClicked.connect(self._avatar_place_mouth)
        left.addWidget(self.avatar_preview)
        self.avatar_mouth_position = self._label(
            "Click the middle of your closed lips to position the mouth")
        left.addWidget(self.avatar_mouth_position)
        left.addStretch()
        controls.addWidget(self._panel(left), stretch=1)

        right = QVBoxLayout()
        right.setContentsMargins(18, 18, 18, 18)
        right.setSpacing(12)
        right.addWidget(self._label("PHOTO ANIMATION", "eyebrow"))
        right.addWidget(self._label("Choose animation appearance", "title"))
        self.avatar_style = QComboBox()
        self.avatar_style.addItem(
            "NEURAL · 512px facial animation / most detail (CPU)", "neural512")
        self.avatar_style.addItem(
            "NEURAL · 256px facial animation / lower RAM (CPU)", "neural256")
        self.avatar_style.addItem(
            "Lightweight mouth-only photo animation · fallback", "photo")
        self.avatar_style.addItem(
            "Illustrated photo animation · fallback", "illustrated")
        self.avatar_style.addItem("Image + narration · fast long-form MP4", "still")
        self.avatar_style.setCurrentIndex(1)
        self.avatar_style.currentIndexChanged.connect(self._avatar_selected)
        right.addWidget(self.avatar_style)
        self.avatar_neural_status = self._label(
            "Neural model status: " +
            ("installed and ready" if neural_ready()
             else "needs first-time CPU model installation"))
        right.addWidget(self.avatar_neural_status)
        self.avatar_install_neural_button = QPushButton(
            "Install / repair realistic neural avatar CPU engine")
        self.avatar_install_neural_button.clicked.connect(
            lambda: self._begin("neural_install"))
        right.addWidget(self.avatar_install_neural_button)
        right.addWidget(self._label(
            "Neural mode predicts eye blinks, face expressions "
            "and head motion from the audio. 512px inference is slower; "
            "the 256px option uses less memory."))
        right.addWidget(self._label(
            "Mouth-region width (used only by lightweight fallback)"))
        self.avatar_mouth_width = QDoubleSpinBox()
        self.avatar_mouth_width.setMinimum(.06)
        self.avatar_mouth_width.setMaximum(.42)
        self.avatar_mouth_width.setDecimals(2)
        self.avatar_mouth_width.setSingleStep(.01)
        self.avatar_mouth_width.setValue(.19)
        self.avatar_mouth_width.valueChanged.connect(self._avatar_change_width)
        right.addWidget(self.avatar_mouth_width)
        right.addWidget(self._label(
            "Mouth animation intensity (used only by fallback)"))
        self.avatar_intensity = QDoubleSpinBox()
        self.avatar_intensity.setMinimum(.1)
        self.avatar_intensity.setMaximum(1.6)
        self.avatar_intensity.setSingleStep(.1)
        self.avatar_intensity.setDecimals(1)
        self.avatar_intensity.setValue(1.0)
        right.addWidget(self.avatar_intensity)
        right.addWidget(self._label("Video size"))
        self.avatar_resolution = QComboBox()
        self.avatar_resolution.addItem("512 × 512 · faster CPU render", 512)
        self.avatar_resolution.addItem("640 × 640 · sharper CPU render", 640)
        self.avatar_resolution.addItem("720 × 720 · highest resolution", 720)
        right.addWidget(self.avatar_resolution)
        right.addWidget(self._label("Frames per second"))
        self.avatar_fps = QComboBox()
        self.avatar_fps.addItem("20 FPS · CPU recommended", 20)
        self.avatar_fps.addItem("15 FPS · faster", 15)
        self.avatar_fps.addItem("24 FPS · smoother", 24)
        right.addWidget(self.avatar_fps)
        right.addWidget(self._label("AUDIO SOURCE", "eyebrow"))
        self.avatar_audio_label = self._label(
            "Uses the last generated TTV voiceover or character dialogue by default.")
        right.addWidget(self.avatar_audio_label)
        use_voice = QPushButton("Use last generated TTV audio")
        use_voice.clicked.connect(self._avatar_use_ttv_audio)
        right.addWidget(use_voice)
        choose_audio = QPushButton("Choose existing WAV / MP3 / MP4 audio")
        choose_audio.clicked.connect(self._avatar_choose_audio)
        right.addWidget(choose_audio)
        right.addWidget(self._label(
            "Neural mode animates your face from the voice recording using "
            "an isolated CPU neural model. Longer scenes render sequentially "
            "in short sections to control memory. Interrupted neural jobs resume when you retry the same output and settings. Up to 12 hours of audio is supported; neural animation can take days on CPU. The original photo and "
            "audio never leave your PC."))
        self.avatar_render_button = QPushButton("Render my talking photo · MP4")
        self.avatar_render_button.setObjectName("primary")
        self.avatar_render_button.clicked.connect(self._avatar_render)
        right.addWidget(self.avatar_render_button)
        open_video = QPushButton("Open last avatar video")
        open_video.clicked.connect(self._avatar_open_video)
        right.addWidget(open_video)
        self.avatar_progress = QProgressBar()
        self.avatar_progress.setValue(0)
        right.addWidget(self.avatar_progress)
        self.avatar_status = self._label(
            "Import a portrait, choose its mouth position, then generate "
            "voice audio in TTV or choose an existing recording.")
        right.addWidget(self.avatar_status)
        right.addStretch()
        controls.addWidget(self._panel(right), stretch=1)
        layout.addLayout(controls)
        layout.addStretch()
        area.setWidget(main)
        if self.avatar_library is None:
            self.avatar_status.setText("Avatar library unavailable: " + self.avatar_library_error)
            self.avatar_render_button.setEnabled(False)
        else:
            self._avatar_refresh()
        return area

    def _avatar_refresh(self, select_id: str | None = None):
        library = self.avatar_library
        if library is None:
            return
        current = select_id or self.avatar_list.currentData()
        self.avatar_list.blockSignals(True)
        self.avatar_list.clear()
        for avatar in library.avatars:
            self.avatar_list.addItem(avatar.name, avatar.id)
        found = self.avatar_list.findData(current)
        self.avatar_list.setCurrentIndex(
            found if found >= 0 else (0 if self.avatar_list.count() else -1))
        self.avatar_list.blockSignals(False)
        self._avatar_selected()

    def _avatar_selected(self, *_):
        library = self.avatar_library
        if library is None:
            return
        avatar = library.get(self.avatar_list.currentData()) if self.avatar_list.currentData() else None
        if avatar is None:
            self.avatar_preview.clear()
            self.avatar_preview.setText("Import a portrait to position its mouth")
            self.avatar_mouth_position.setText(
                "Click the middle of your lips after importing a portrait")
            return
        try:
            photo = library.photo_path(avatar)
            portrait = portrait_image(photo, 360, self.avatar_style.currentData())
            memory = io.BytesIO()
            portrait.save(memory, format="PNG")
            picture = QPixmap()
            if not picture.loadFromData(memory.getvalue(), "PNG"):
                raise ValueError("Could not display imported portrait")
            painter = QPainter(picture)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(QColor("#B477FF"), 3))
            point_x, point_y = avatar.mouth_x * 360, avatar.mouth_y * 360
            painter.drawEllipse(
                int(point_x - 8), int(point_y - 8), 16, 16)
            painter.drawLine(int(point_x - 13), int(point_y),
                             int(point_x + 13), int(point_y))
            painter.end()
            self.avatar_preview.setPixmap(picture)
            self.avatar_mouth_width.blockSignals(True)
            self.avatar_mouth_width.setValue(avatar.mouth_width)
            self.avatar_mouth_width.blockSignals(False)
            self.avatar_mouth_position.setText(
                f"Mouth: X {avatar.mouth_x:.2f}, Y {avatar.mouth_y:.2f}; "
                "click the lip center to change it")
        except Exception as error:
            self.avatar_preview.clear()
            self.avatar_preview.setText("Cannot display this portrait")
            self.avatar_status.setText(f"Portrait preview failed: {error}")

    def _avatar_import_photo(self):
        if self.avatar_library is None or self.worker is not None:
            return
        filename, _ = QFileDialog.getOpenFileName(
            self, "Choose your portrait photograph",
            str(Path.home() / "Pictures"),
            "Portrait photos (*.jpg *.jpeg *.png *.webp *.bmp)")
        if not filename:
            return
        label, accepted = QInputDialog.getText(
            self, "Save local avatar", "Avatar profile name:",
            text=Path(filename).stem[:64])
        if not accepted:
            return
        try:
            avatar = self.avatar_library.add_photo(label, Path(filename))
            self._avatar_refresh(avatar.id)
            self.avatar_status.setText(
                f"Saved your portrait locally as {avatar.name}. "
                "Click the center of your lips in the preview.")
        except Exception as error:
            QMessageBox.warning(self, "Could not import portrait", str(error))

    def _avatar_delete_photo(self):
        library = self.avatar_library
        if library is None or self.worker is not None:
            return
        identifier = self.avatar_list.currentData()
        if not identifier:
            return
        if QMessageBox.question(
                self, "Delete managed avatar photo?",
                "Delete this TTV avatar profile and its private photo copy? "
                "Your original photo is never deleted.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        try:
            library.remove(identifier)
            self._avatar_refresh()
            self.avatar_status.setText("Avatar profile removed; original photo preserved")
        except Exception as error:
            QMessageBox.warning(self, "Could not remove avatar", str(error))

    def _avatar_place_mouth(self, x: float, y: float):
        if self.avatar_library is None or self.worker is not None:
            return
        identifier = self.avatar_list.currentData()
        if not identifier:
            return
        try:
            self.avatar_library.set_mouth(
                identifier, x, y, self.avatar_mouth_width.value())
            self._avatar_selected()
            self.avatar_status.setText("Mouth location saved for this avatar")
        except Exception as error:
            QMessageBox.warning(self, "Could not place mouth", str(error))

    def _avatar_change_width(self, value: float):
        if self.avatar_library is None or self.worker is not None:
            return
        identifier = self.avatar_list.currentData()
        if not identifier:
            return
        try:
            avatar = self.avatar_library.get(identifier)
            if avatar:
                self.avatar_library.set_mouth(
                    identifier, avatar.mouth_x, avatar.mouth_y, value)
                self._avatar_selected()
        except Exception as error:
            self.avatar_status.setText("Mouth-width update failed: " + str(error))

    def _avatar_use_ttv_audio(self):
        self.avatar_external_audio = None
        self.avatar_audio_label.setText(
            "Using the latest voiceover or rendered character dialogue from TTV")

    def _avatar_choose_audio(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Choose audio for the talking avatar",
            str(self.config.get("last_export_dir") or Path.home() / "Documents"),
            "Voice audio (*.wav *.mp3 *.mp4 *.flac *.ogg *.m4a)")
        if filename:
            self.avatar_external_audio = Path(filename)
            self.avatar_audio_label.setText(filename)

    def _avatar_render(self):
        library = self.avatar_library
        if library is None or self.worker is not None:
            return
        identifier = self.avatar_list.currentData()
        avatar = library.get(identifier) if identifier else None
        if avatar is None:
            QMessageBox.warning(self, "Portrait required", "Import a portrait of yourself first.")
            return
        audio = self.avatar_external_audio or self.preview
        if audio is None or not audio.is_file():
            QMessageBox.warning(
                self, "Audio required",
                "Generate a TTV voiceover, render Character Actor dialogue, "
                "or select an existing WAV/MP3 file first.")
            return
        from ttv.core.output_paths import output_dir
        target = output_dir("video", self.config.get("output_root"))
        default_name = re.sub(r"[^A-Za-z0-9_-]+", "_", avatar.name).strip("_")[:48] or "avatar"
        default_output = target / f"{default_name}_{uuid.uuid4().hex[:10]}.mp4"
        selection, _ = QFileDialog.getSaveFileName(
            self, "Export your talking-photo avatar MP4", str(default_output),
            "MP4 Video (*.mp4)")
        if not selection:
            return
        output = Path(selection)
        if output.suffix.lower() != ".mp4":
            output = output.with_suffix(".mp4")
        if output.exists():
            QMessageBox.warning(self, "File already exists",
                                "Choose a new MP4 filename; TTV never overwrites avatar videos.")
            return
        self.avatar_progress.setValue(0)
        style = self.avatar_style.currentData()
        if style in ("neural512", "neural256") and not neural_ready():
            QMessageBox.warning(
                self, "Neural model installation needed",
                "The realistic facial-animation CPU engine is not yet ready. "
                "Run run_windows.cmd for automatic setup, or use Install / "
                "repair realistic neural avatar CPU engine above. The "
                "lightweight fallback remains separately available.")
            return
        self.avatar_status.setText(
            "Rendering neural face animation locally on CPU"
            if style in ("neural512", "neural256")
            else "Rendering lightweight portrait fallback on CPU")
        self.config["last_export_dir"] = str(output.parent)
        self._save_preferences()
        self._begin(
            "avatar_render",
            photo=library.photo_path(avatar),
            audio=audio, output=output,
            mouth_x=avatar.mouth_x, mouth_y=avatar.mouth_y,
            mouth_width=avatar.mouth_width,
            intensity=self.avatar_intensity.value(),
            style=style,
            resolution=self.avatar_resolution.currentData(),
            fps=self.avatar_fps.currentData())

    def _avatar_open_video(self):
        if self.avatar_last_video and self.avatar_last_video.is_file():
            from PySide6.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.avatar_last_video)))
        else:
            QMessageBox.information(self, "No avatar video",
                                    "Render a talking-photo avatar MP4 first.")

    @staticmethod
    def _insert_expression(editor: QTextEdit, selector: QComboBox) -> None:
        """Insert a confirmed Nano tokenizer tag without altering other text."""
        tag = selector.currentText()
        if tag not in SUPPORTED_NANO_TAGS:
            return
        cursor = editor.textCursor()
        if not cursor.atBlockStart():
            cursor.insertText(" ")
        cursor.insertText(tag + " ")
        editor.setTextCursor(cursor)
        editor.setFocus()

    def _actor_refresh(self) -> None:
        library = self.actor_library
        if library is None:
            return
        old_profile = self.actor_profile_list.currentData()
        old_source = self.actor_source.currentData()
        old_cast = self.actor_cast.currentData()
        for combo in (self.actor_profile_list, self.actor_source, self.actor_cast):
            combo.blockSignals(True)
            combo.clear()
        for profile in library.profiles:
            title = f"{profile.name} · {profile.engine}"
            self.actor_profile_list.addItem(title, profile.id)
            self.actor_source.addItem("Cloned · " + title, ("profile", profile.id))
        for voice in CATALOGUE:
            self.actor_source.addItem(
                f"Built-in · {voice.name} / {voice.accent} ({voice.engine})",
                ("preset", voice.key))
        for actor in library.characters:
            self.actor_cast.addItem(
                f"{actor.name} · {actor.source_type} / {actor.source_id}",
                actor.id)
        for combo, old in ((self.actor_profile_list, old_profile),
                           (self.actor_source, old_source),
                           (self.actor_cast, old_cast)):
            index = combo.findData(old)
            combo.setCurrentIndex(index if index >= 0 else (0 if combo.count() else -1))
            combo.blockSignals(False)
        self._actor_update_speakers()

    def _actor_update_speakers(self, *_):
        self.actor_speaker.clear()
        source = self.actor_source.currentData()
        if source == ("preset", "piper_vctk"):
            for label, identifier in speaker_options(VOICE_BY_KEY["piper_vctk"], self._voice_dir):
                self.actor_speaker.addItem(label, identifier)
            self.actor_speaker.setEnabled(True)
        else:
            self.actor_speaker.addItem("Default / not applicable", None)
            self.actor_speaker.setEnabled(False)

    def _actor_open_render_folder(self) -> None:
        if self.actor_last_render_dir and self.actor_last_render_dir.is_dir():
            from PySide6.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.actor_last_render_dir)))
        else:
            QMessageBox.information(self, "No render yet", "Render a dialogue project first.")

    def _actor_choose_reference(self) -> None:
        name, _ = QFileDialog.getOpenFileName(
            self, "Choose a voice sample", str(self._voice_dir),
            "Voice recordings (*.wav *.mp3 *.mp4 *.flac *.ogg *.m4a)")
        if name:
            self.actor_reference = Path(name)
            self.actor_reference_label.setText(name)

    def _actor_add_profile(self) -> None:
        if self.actor_library is None or self.worker is not None:
            return
        if self.actor_reference is None:
            QMessageBox.warning(self, "Reference required", "Choose a voice recording first.")
            return
        # MP4 decoding can take time. Use the same cancellable worker as speech
        # synthesis so a large recording never blocks the Qt event loop.
        self.actor_status.setText(
            "Importing local voice reference · MP4 audio is extracted to a short WAV")
        self._begin(
            "actor_profile", library=self.actor_library,
            name=self.actor_profile_name.text(), recording=self.actor_reference,
            engine=self.actor_profile_engine.currentData(),
            base_voice=self.actor_base_voice.currentData(),
            reference_start=self.actor_reference_start.value(),
            reference_duration=self.actor_reference_duration.value())

    def _actor_prepare_dataset(self) -> None:
        """Turn long recordings into a training-ready corpus and report honestly on it."""
        if self.worker is not None:
            QMessageBox.information(self, "Task running", "Wait for or cancel the active task first.")
            return
        folder = QFileDialog.getExistingDirectory(
            self, "Choose one speaker's recordings",
            str(Path.home() / "Desktop" / "TextToVoice" / "voices" / "voicetraining"))
        if not folder:
            return
        speaker, accepted = QInputDialog.getText(
            self, "Speaker name", "Name this training corpus after the speaker:",
            text=Path(folder).name)
        if not accepted or not speaker.strip():
            return
        from ttv.voice.voice_training import TRAINABLE_MINUTES
        if QMessageBox.question(
                self, "Prepare a training dataset?",
                f"Split every recording in\n{Path(folder).name}\n\ninto 2–15 second mono 22.05 kHz "
                f"WAVs named for '{speaker.strip()}', plus a metadata.csv and a report.\n\n"
                f"Fine-tuning needs about {TRAINABLE_MINUTES:.0f} minutes of this one speaker with "
                f"transcripts; the report will say what is still missing. Originals are never modified.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes) != QMessageBox.StandardButton.Yes:
            return
        slug = "".join(char if char.isalnum() else "-" for char in speaker.strip().lower()).strip("-")
        out = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "BGGremlinGroup" / "TTV" / "training" / (slug or "speaker")
        self.actor_status.setText(f"Preparing training dataset for {speaker.strip()}…")
        self._begin("voice_dataset", folder=Path(folder), out=out, speaker=speaker.strip(),
                    transcribe=None)

    def _actor_import_folder(self) -> None:
        """Import every recording in a folder as a reusable cloned-voice profile."""
        if self.worker is not None:
            QMessageBox.information(self, "Task running", "Wait for or cancel the active task first.")
            return
        candidate = Path.home() / "Desktop" / "TextToVoice" / "voices" / "voicetraining"
        folder = QFileDialog.getExistingDirectory(self, "Choose a folder of reference recordings",
                                                  str(candidate if candidate.is_dir() else Path.home()))
        if not folder:
            return
        folder_path = Path(folder)
        catalog = None
        for candidate_csv in sorted(folder_path.glob("*.csv")):
            try:
                header = candidate_csv.read_text(encoding="utf-8-sig").splitlines()[:1]
            except OSError:
                continue
            if header and "speaker" in header[0].lower():
                catalog = candidate_csv
                break
        engine = self.actor_profile_engine.currentData() or "chatterbox"
        if QMessageBox.question(
                self, "Import this voice folder?",
                f"Every recording in\n{folder_path}\n\nbecomes a reusable voice profile "
                f"(18-second mono excerpts in the app library). Original files are never moved "
                f"or modified. Names come from "
                f"{catalog.name if catalog else 'the filenames'}.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes) != QMessageBox.StandardButton.Yes:
            return
        self.actor_status.setText(f"Importing voices from {folder_path.name}…")
        self._begin("voice_import", library=self.actor_library, folder=folder_path, engine=engine,
                    base_voice=self.actor_base_voice.currentData() or "bf_emma", catalog=catalog)

    def _actor_export_cards(self) -> None:
        """Write portable model cards for every voice in a training folder."""
        if self.worker is not None:
            QMessageBox.information(self, "Task running", "Wait for or cancel the active task first.")
            return
        from ttv.voice.voice_cards import default_card_root
        candidate = Path.home() / "Desktop" / "TextToVoice" / "voices" / "voicetraining"
        folder = QFileDialog.getExistingDirectory(self, "Choose a voice training folder",
                                                  str(candidate if candidate.is_dir() else Path.home()))
        if not folder:
            return
        out = default_card_root()
        out.mkdir(parents=True, exist_ok=True)
        if QMessageBox.question(self, "Build voice model cards?",
                f"Read the recordings in\n{folder}\n\nand write cards into\n{out}\n\n"
                "Recordings are read, never moved or modified.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes) != QMessageBox.StandardButton.Yes:
            return
        self.actor_status.setText(f"Building voice model cards into {out}")
        self._begin("voice_cards", folder=Path(folder), out=out)

    def _actor_remove_profile(self) -> None:
        if self.actor_library is None or self.worker is not None:
            return
        identifier = self.actor_profile_list.currentData()
        if not identifier:
            return
        if QMessageBox.question(
                self, "Delete voice profile?",
                "Delete this managed reference recording and its profile? "
                "Your original recording is never deleted.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        try:
            self.actor_library.remove_profile(identifier)
            self._actor_refresh()
            self.actor_status.setText("Managed voice profile deleted; original audio preserved")
        except Exception as error:
            QMessageBox.warning(self, "Unable to delete voice", str(error))

    def _actor_add_character(self) -> None:
        if self.actor_library is None or self.worker is not None:
            return
        source = self.actor_source.currentData()
        if not source:
            QMessageBox.warning(self, "Voice required", "Select a cloned or built-in voice first.")
            return
        try:
            actor = self.actor_library.add_character(
                self.actor_character_name.text(), source[0], source[1],
                self.actor_speed.value(), self.actor_speaker.currentData())
            self.actor_character_name.clear()
            self._actor_refresh()
            self.actor_status.setText(f"Character added: {actor.name}")
        except Exception as error:
            QMessageBox.warning(self, "Character not added", str(error))

    def _actor_remove_character(self) -> None:
        if self.actor_library is None or self.worker is not None:
            return
        identifier = self.actor_cast.currentData()
        if not identifier:
            return
        if QMessageBox.question(
                self, "Remove character?",
                "Remove this character from the cast? Saved project scripts are not changed.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        try:
            self.actor_library.remove_character(identifier)
            self._actor_refresh()
            self.actor_status.setText("Character removed from cast")
        except Exception as error:
            QMessageBox.warning(self, "Character not removed", str(error))

    def _actor_new_project(self) -> None:
        if self.worker is not None:
            return
        self.actor_project_id = None
        self.actor_project_name.setText("Vlog project")
        self.actor_script.clear()
        self.actor_status.setText("New unsaved vlog project")

    def _actor_save_project(self) -> None:
        if self.actor_library is None or self.worker is not None:
            return
        try:
            project = self.actor_library.save_project(
                self.actor_project_name.text(),
                self.actor_script.toPlainText(), self.actor_project_id)
            self.actor_project_id = project.id
            self.actor_status.setText(f"Project saved locally: {project.name}")
        except Exception as error:
            QMessageBox.warning(self, "Could not save project", str(error))

    def _actor_open_project(self) -> None:
        if self.actor_library is None or self.worker is not None:
            return
        try:
            projects = self.actor_library.list_projects()
            if not projects:
                QMessageBox.information(self, "No projects yet", "Save a vlog project first.")
                return
            labels = [f"{p.name} · {p.id[:8]}" for p in projects]
            choice, confirmed = QInputDialog.getItem(
                self, "Open character project", "Saved projects:", labels, 0, False)
            if not confirmed:
                return
            project = projects[labels.index(choice)]
            self.actor_project_id = project.id
            self.actor_project_name.setText(project.name)
            self.actor_script.setPlainText(project.script)
            self.actor_status.setText(f"Opened project: {project.name}")
        except Exception as error:
            QMessageBox.warning(self, "Could not open project", str(error))

    def _actor_render(self) -> None:
        if self.actor_library is None or self.worker is not None:
            return
        try:
            parse_dialogue(self.actor_script.toPlainText(), self.actor_library.characters)
            name = self.actor_project_name.text().strip()
            if not name:
                raise ValueError("Enter a project name")
        except (ValueError, TypeError) as error:
            QMessageBox.warning(self, "Invalid dialogue", str(error))
            return
        from ttv.core.output_paths import output_dir
        destination = QFileDialog.getExistingDirectory(
            self, "Choose a folder for the completed vlog voiceover",
            str(output_dir("voice", self.config.get("output_root"))))
        if not destination:
            return
        slug = re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_")[:48] or "vlog"
        output = Path(destination) / f"{slug}_{uuid.uuid4().hex[:12]}"
        self.actor_status.setText("Rendering each character sequentially on CPU")
        self._begin("render_project", library=self.actor_library,
                    script=self.actor_script.toPlainText(),
                    output=output, directory=self._voice_dir)

    def _selected_voice(self) -> Voice | None:
        return UI_VOICE_BY_KEY.get(self.voice_combo.currentData())

    def _refresh_voices(self):
        old = self.voice_combo.currentData() or self.config.get("voice", "bf_emma")
        imported = imported_voice_catalogue()
        UI_VOICE_BY_KEY.update({v.key: v for v in imported})
        needle = self.search.text().strip().lower()
        self.voice_combo.blockSignals(True)
        self.voice_combo.clear()
        for v in CATALOGUE + imported + ADVANCED:
            searchable = f"{v.name} {v.key} {v.engine} {v.accent} {v.description}".lower()
            if needle and needle not in searchable:
                continue
            self.voice_combo.addItem(f"{v.name}  ·  {v.accent}  /  {v.engine}", v.key)
        index = self.voice_combo.findData(old)
        self.voice_combo.setCurrentIndex(index if index >= 0 else (0 if self.voice_combo.count() else -1))
        self.voice_combo.blockSignals(False)
        self._voice_changed()

    def _voice_changed(self):
        voice = self._selected_voice()
        self.speaker_combo.clear()
        if voice:
            kind = ENGINE_IDS.get(voice.engine)
            is_ready = engine_ready(kind) if kind else ready(voice, self._voice_dir)
            self.voice_description.setText(
                f"{voice.description}  •  {('Installed' if is_ready else 'Not installed')}"
                f"\n{voice.engine} local CPU inference")
            if kind:
                self.download_button.setText(
                    "Embedded and offline ✓" if is_ready and getattr(sys, "frozen", False) else
                    ("Extra engine installed ✓" if is_ready else f"↓  Install {voice.engine} CPU engine"))
            else:
                self.download_button.setText("Available offline ✓" if is_ready else "↓  Download selected voice")
            self.download_button.setEnabled(not is_ready and self.worker is None)
            if not kind:
                for title, sid in speaker_options(voice, self._voice_dir):
                    self.speaker_combo.addItem(title, sid)
            else:
                self.speaker_combo.addItem("Reference voice", None)
            self.speaker_combo.setEnabled(not bool(kind))
            self.advanced_settings.setVisible(bool(kind))
            self.base_label.setVisible(kind == "openvoice")
            self.base_voice.setVisible(kind == "openvoice")
            if kind == "chatterbox":
                self.advanced_tip.setText(
                    "Chatterbox Nano · clone from a clean reference recording. "
                    "CPU inference is prepared by the Windows CMD launcher; audio stays local.")
            elif kind == "openvoice":
                self.advanced_tip.setText(
                    "OpenVoice V2 · convert a Kokoro base narrator to your reference timbre. "
                    "This optional engine runs locally on CPU.")
            self.config["voice"] = voice.key
            self._save_preferences()
        self.generate_button.setEnabled(bool(voice) and self.worker is None and bool(self.text.toPlainText().strip()))
        self._update_library_stats()

    def _update_library_stats(self):
        installed = sum(ready(v, self._voice_dir) for v in CATALOGUE)
        self.library_count.setText(f"{installed} / {len(CATALOGUE)} ready")
        self.storage_label.setText(str(self._voice_dir))

    def _text_changed(self):
        self.char_count.setText(f"{len(self.text.toPlainText()):,} characters")
        self.generate_button.setEnabled(bool(self.text.toPlainText().strip())
                                        and self._selected_voice() is not None
                                        and self.worker is None)

    def _save_preferences(self, *_):
        self.config["voice_dir"] = str(self._voice_dir)
        self.config["speed"] = self.speed.value()
        self.config["format"] = self.format.currentData()
        try:
            save_settings(self.config)
        except OSError as exc:
            self._status(f"Could not save settings: {exc}")

    def _toggle_phone_access(self):
        if self.phone.is_on:
            self.phone.stop()
        else:
            ok, detail = self.phone.start()
            if not ok:
                QMessageBox.warning(self, "Phone access", detail)
                self._refresh_phone_status()
                return
        self._refresh_phone_status()

    def _refresh_phone_status(self):
        self.phone_status.setText(self.phone.status())
        self.phone_toggle.setText("Turn phone access off" if self.phone.is_on
                                  else "Turn phone access on")

    def _open_phone_access(self):
        dialog = PhoneAccessDialog(self.phone, self)
        dialog.exec()
        self._refresh_phone_status()

    def _change_directory(self):
        selected = QFileDialog.getExistingDirectory(self, "Choose your voice library", str(self._voice_dir))
        if selected:
            self._voice_dir = Path(selected)
            rescan_voice_library()
            self._save_preferences()
            self._refresh_state()
            self._status("External voice directory changed; embedded voices remain available offline.")

    def _open_directory(self):
        try:
            self._voice_dir.mkdir(parents=True, exist_ok=True)
            from PySide6.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._voice_dir)))
        except OSError as exc:
            QMessageBox.warning(self, "Folder unavailable", str(exc))

    def _status(self, message: str):
        self.status.setText(message)

    def _playback_changed(self, state):
        """Keep the play button accurate when playback starts, pauses or stops."""
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        paused = state == QMediaPlayer.PlaybackState.PausedState
        if playing:
            self.play_button.setText("Ⅱ  Pause")
            self._status("Playing voiceover…")
        elif paused:
            self.play_button.setText("▶  Resume")
            self._status("Playback paused")
        else:
            self.play_button.setText(
                "▶  Play again" if self.player.mediaStatus() ==
                QMediaPlayer.MediaStatus.EndOfMedia else "▶  Play"
            )
            # Do not overwrite an active task status when generating/exporting.
            if self.worker is None and self.preview and self.preview.is_file():
                self._status("Ready to play or export")

    def _media_status_changed(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self.play_button.setText("▶  Play again")
            self.playback_bar.setValue(100)
            if self.worker is None:
                self._status("Playback finished · replay or export")
        elif status == QMediaPlayer.MediaStatus.InvalidMedia:
            self._player_error()

    def _duration_changed(self, duration: int):
        self._media_duration = max(0, duration)

    def _position_changed(self, position: int):
        if self._media_duration > 0:
            self.playback_bar.setValue(
                int(max(0, min(100, (position * 100) // self._media_duration)))
            )

    def _stop_playback(self):
        """Stop audio immediately and explicitly rewind to the beginning."""
        self.player.stop()
        self.player.setPosition(0)
        self.play_button.setText("▶  Play")
        self.playback_bar.setValue(0)
        if self.worker is None:
            self._status("Playback stopped · ready to play from the beginning")

    def _player_error(self, *_):
        error = self.player.errorString().strip()
        if error:
            self._status(f"Playback error: {error}")
        self.play_button.setText("▶  Play")

    def _refresh_state(self):
        self._voice_changed()
        enabled = self.preview is not None and self.preview.is_file()
        self.play_button.setEnabled(enabled)
        self.stop_button.setEnabled(enabled)
        self.export_button.setEnabled(enabled and self.worker is None)
        self.cancel_button.setEnabled(self.worker is not None)

    def _begin(self, kind: str, **params):
        if getattr(self, "image_studio", None) is not None and self.image_studio.job is not None:
            QMessageBox.information(self, "Image task running", "Wait for or cancel the image task first.")
            return
        if self.worker is not None:
            return
        self.player.stop()
        self.play_button.setText("▶  Play")
        self._task_progress = True
        for bar in (self.progress_bar,self.actor_progress_bar,self.avatar_progress):bar.setProperty("ttvActive",True)
        self.worker = Job(kind, **params)
        self.worker.update.connect(self._progress)
        self.worker.success.connect(self._success)
        self.worker.failure.connect(self._failure)
        self.worker.finished.connect(self._finished)
        self.progress_bar.setValue(0)
        self.generate_button.setEnabled(False)
        self.download_button.setEnabled(False)
        self.export_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        if self.actor_library is not None:
            self.actor_render_button.setEnabled(False)
        if hasattr(self, "avatar_render_button"):
            self.avatar_render_button.setEnabled(False)
        if hasattr(self, "avatar_install_neural_button"):
            self.avatar_install_neural_button.setEnabled(False)
        self._status("Starting task…")
        self.worker.start()

    def _progress(self, fraction: float, message: str):
        self.progress_bar.setValue(int(max(0, min(1, fraction)) * 100))
        self._status(message)
        if self.worker is not None and self.worker.kind == "render_project":
            self.actor_progress_bar.setValue(int(max(0, min(1, fraction)) * 100))
            self.actor_status.setText(message)
        if self.worker is not None and self.worker.kind in ("avatar_render", "neural_install"):
            self.avatar_progress.setValue(int(max(0, min(1, fraction)) * 100))
            self.avatar_status.setText(message)

    def _choose_pt_import(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Import Kokoro PT speaker file", str(self._voice_dir),
            "Kokoro Voicepack (*.pt)")
        if not filename:
            return
        source = Path(filename)
        import re
        identifier = re.sub(r"[^a-z0-9_]+", "_", source.stem.lower()).strip("_")
        target = imported_style_root() / (identifier + ".npy")
        if target.exists():
            answer = QMessageBox.question(
                self, "Replace imported speaker?",
                f"{identifier} has already been imported. Overwrite the converted copy? "
                f"Your original .pt file will not be changed.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        try:
            pt_style_environment()
        except RuntimeError:
            answer = QMessageBox.question(
                self, "Install CPU voicepack import runtime?",
                "To securely convert Kokoro .pt voice files, TTV needs a separate "
                "CPU PyTorch environment. This is a one-time, potentially large "
                "download. No admin access or PATH changes are needed.\n\nContinue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        self._begin("import_pt", source=source)

    def _choose_reference(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Select a voice reference recording",
            str(self._voice_dir), "Voice recordings (*.wav *.mp3 *.mp4 *.flac *.ogg *.m4a)")
        if filename:
            self._reference_audio = Path(filename)
            self.reference_start.setValue(0)
            self.ref_name.setText(filename)

    def _download(self):
        voice = self._selected_voice()
        if voice:
            kind = ENGINE_IDS.get(voice.engine)
            if kind:
                answer = QMessageBox.question(
                    self, f"Install {voice.engine} CPU engine?",
                    f"This downloads an isolated Python 3.11 environment, CPU-only PyTorch, "
                    f"{voice.engine} dependencies and model checkpoints into your local "
                    f"application-data directory. Downloads can total multiple GB and take time. "
                    f"No administrator rights or system PATH changes are needed.\n\n"
                    f"Install {voice.engine}?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No)
                if answer == QMessageBox.StandardButton.Yes:
                    self._begin("engine_install", engine=kind)
            else:
                self._begin("download", voice=voice, directory=self._voice_dir)

    def _generate(self):
        voice = self._selected_voice()
        if voice is None:
            return
        if not self.text.toPlainText().strip():
            QMessageBox.information(self, "No text", "Enter narration text before generating.")
            return
        kind = ENGINE_IDS.get(voice.engine)
        if kind:
            if not engine_ready(kind):
                QMessageBox.information(
                    self, "Install optional voice engine",
                    f"Install {voice.engine} using the voice engine installation button first.")
                return
            if not self._reference_audio or not self._reference_audio.is_file():
                QMessageBox.information(
                    self, "Choose a reference recording",
                    "Select an MP3, MP4 or WAV voice reference from the reference-audio controls.")
                return
            if kind == "openvoice":
                base_key = self.base_voice.currentData()
                if base_key not in VOICE_BY_KEY or not ready(VOICE_BY_KEY[base_key], self._voice_dir):
                    QMessageBox.warning(
                        self, "Base voice unavailable", "Choose an available embedded Kokoro base voice.")
                    return
            self._begin("generate", voice=voice, directory=self._voice_dir,
                        text=self.text.toPlainText(), speed=self.speed.value(),
                        speaker_id=None, reference=self._reference_audio,
                        base_voice=self.base_voice.currentData(),
                        reference_start=self.reference_start.value(),
                        reference_duration=self.reference_duration.value())
            return
        if not ready(voice, self._voice_dir):
            files = model_files(voice, self._voice_dir)
            names = "\n".join(f"• {path.name}" for _, path, _ in files if not path.is_file())
            reply = QMessageBox.question(
                self, "Download voice files?",
                f"{voice.name} needs model files. Download them from the official project now?\n\n"
                f"{names}\n\nThe files stay in your chosen voice library.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes)
            if reply != QMessageBox.StandardButton.Yes:
                return
        self._begin("generate", voice=voice, directory=self._voice_dir,
                    text=self.text.toPlainText(), speed=self.speed.value(),
                    speaker_id=self.speaker_combo.currentData())

    def _play(self):
        if not self.preview or not self.preview.is_file():
            return
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            # Rewind even when Qt leaves the player at the EndOfMedia state.
            if (self.player.mediaStatus() == QMediaPlayer.MediaStatus.EndOfMedia
                    or (self._media_duration > 0
                        and self.player.position() >= self._media_duration - 30)):
                self.player.setPosition(0)
            self.player.play()

    def _preview_reference(self):
        if not self._reference_audio or not self._reference_audio.is_file():
            QMessageBox.information(self, "Reference required", "Choose a reference recording first.")
            return
        self._begin("reference_preview", reference=self._reference_audio,
                    start=self.reference_start.value(), duration=self.reference_duration.value())

    def _export(self):
        if not self.preview or not self.preview.is_file():
            return
        extension = str(self.format.currentData())
        from ttv.core.output_paths import output_dir
        directory = str(output_dir("voice", self.config.get("output_root")))
        filename = str(Path(directory) / f"BGGremlin_TTV_voiceover.{extension}")
        selected, _ = QFileDialog.getSaveFileName(
            self, "Export voiceover", filename,
            "MP3 Audio (*.mp3)" if extension == "mp3" else "WAV Audio (*.wav)")
        if selected:
            destination = Path(selected)
            if destination.suffix.lower() != f".{extension}":
                destination = destination.with_suffix(f".{extension}")
            if destination.exists():
                choice = QMessageBox.question(self, "Replace existing file?",
                                              f"Replace {destination.name}?",
                                              QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                              QMessageBox.StandardButton.No)
                if choice != QMessageBox.StandardButton.Yes:
                    return
            self.config["last_export_dir"] = str(destination.parent)
            self._save_preferences()
            self._begin("export", wav=self.preview, output=destination)

    def _cancel(self):
        if self.worker:
            self.worker.requestInterruption()
            self._status("Cancellation requested. Finishing the active operation…")
            self.cancel_button.setEnabled(False)

    def _success(self, result):
        if result == "download":
            self._status("Voice installed and ready for offline narration.")
        elif isinstance(result, tuple) and result[0] == "engine_install":
            self._status(f"{result[1].title()} CPU engine installed and ready.")
        elif isinstance(result, tuple) and result[0] == "import_pt":
            key = "pt_" + Path(result[1]).stem
            self.search.setText("")
            self._refresh_voices()
            idx = self.voice_combo.findData(key)
            if idx >= 0:
                self.voice_combo.setCurrentIndex(idx)
            self._status(f"Kokoro .pt imported as {Path(result[1]).stem}; original unchanged.")
        elif result == "dependencies":
            self._status("Python runtime dependencies installed.")
        elif isinstance(result, tuple) and result[0] == "actor_profile":
            self.actor_reference = None
            self.actor_reference_label.setText(
                "Reference saved locally; original MP3/MP4/WAV recording unchanged")
            self.actor_profile_name.clear()
            self._actor_refresh()
            self.actor_status.setText(f"Reusable voice profile saved: {result[2]}")
            self._status(f"Local voice reference ready for cloning: {result[2]}")
        elif isinstance(result, tuple) and result[0] == "voice_dataset":
            self.actor_status.setText(
                f"Training dataset ready: {result[1]} segments, {result[2]} min → {result[4]}")
            self._status(f"Dataset: {result[1]} segments, {result[2]} min")
            QMessageBox.information(self, "Training dataset prepared",
                                    f"{result[1]} segments · {result[2]} minutes\n\n"
                                    f"{result[3]}\n\nWritten to:\n{result[4]}")
        elif isinstance(result, tuple) and result[0] == "voice_import":
            self._actor_refresh()
            self.actor_status.setText(
                f"Voice folder imported: {result[1]} new profiles, {result[2]} skipped, {result[3]} failed")
            self._status(f"{result[1]} voice profiles added to the local voice list")
        elif isinstance(result, tuple) and result[0] == "voice_cards":
            self.actor_status.setText(f"Voice model cards written: {result[1]} → {result[2]}")
            self._status(f"{result[1]} voice cards written to {result[2]}")
        elif isinstance(result, tuple) and result[0] == "neural_install":
            self.avatar_neural_status.setText("Neural model status: installed and ready")
            self.avatar_status.setText("Neural talking-head CPU models installed and verified")
            self._status("Neural talking-head CPU engine is ready")
        elif isinstance(result, tuple) and result[0] == "avatar_render":
            self.avatar_last_video = Path(result[1])
            self.avatar_progress.setValue(100)
            self.avatar_status.setText(f"Finished talking portrait: {result[1]}")
            self._status(f"Photo-avatar MP4 exported: {result[1]}")
        elif isinstance(result, tuple) and result[0] == "render_project":
            # Project outputs must survive GUI close. Preview uses a separate
            # disposable cache copy, as in the original single-voice studio.
            self.actor_last_render_dir = Path(result[1])
            original = self.preview
            copy = new_preview_path()
            try:
                shutil.copyfile(result[2], copy)
                self.preview = copy
                self.player.setSource(QUrl.fromLocalFile(str(copy)))
                if original and original != copy:
                    original.unlink(missing_ok=True)
            except OSError as error:
                copy.unlink(missing_ok=True)
                QMessageBox.warning(self, "Preview unavailable",
                                    f"Render saved successfully at {result[1]}. "
                                    f"Could not copy playback preview: {error}")
            self.playback_bar.setValue(0)
            self.actor_progress_bar.setValue(100)
            self.actor_status.setText(f"Rendered complete vlog dialogue to {result[1]}")
            self._status(f"Rendered character dialogue: {result[1]}")
        elif isinstance(result, tuple) and result[0] in ("generate", "reference_preview"):
            old = self.preview
            self.preview = Path(result[1])
            self.player.setSource(QUrl.fromLocalFile(str(self.preview)))
            self.playback_bar.setValue(0)
            self.play_button.setText("▶  Play")
            self._status("Reference excerpt ready. Press Play to check the speaker."
                         if result[0] == "reference_preview" else
                         "Voiceover generated. Play it or export as MP3/WAV.")
            if old and old != self.preview:
                try:
                    old.unlink(missing_ok=True)
                except OSError:
                    pass
        elif isinstance(result, tuple) and result[0] == "export":
            self._status(f"Exported: {result[1]}")
        self.progress_bar.setValue(100)

    def _failure(self, error: str):
        self._status(error)
        if self.worker is not None and self.worker.kind == "render_project":
            self.actor_status.setText("Render failed: " + error)
        if self.worker is not None and self.worker.kind == "actor_profile":
            self.actor_status.setText("Voice reference import failed: " + error)
        if self.worker is not None and self.worker.kind == "avatar_render":
            self.avatar_status.setText("Avatar MP4 export failed: " + error)
        if self.worker is not None and self.worker.kind == "neural_install":
            self.avatar_status.setText("Neural CPU model setup failed: " + error)
        if "cancelled" not in error.lower():
            QMessageBox.warning(self, "TTV task failed", error)

    def _finished(self):
        finished = self.worker
        self.worker = None
        self._task_progress = False
        for bar in (self.progress_bar,self.actor_progress_bar,self.avatar_progress):bar.setProperty("ttvActive",False)
        if finished is not None:
            finished.deleteLater()
        self._refresh_state()
        if self.actor_library is not None:
            self.actor_render_button.setEnabled(True)
        if self.avatar_library is not None:
            self.avatar_render_button.setEnabled(True)
        if hasattr(self, "avatar_install_neural_button"):
            self.avatar_install_neural_button.setEnabled(True)
        # Task and playback each have their own stable progress bar; do not
        # reset completed task progress when starting an audio preview.
        if self.preview and self.preview.is_file():
            self._position_changed(self.player.position())

    def _check_dependencies(self):
        missing = []
        for module, package in [("kokoro_onnx", "kokoro-onnx"),
                                ("piper", "piper-tts"),
                                ("soundfile", "soundfile"),
                                ("imageio_ffmpeg", "imageio-ffmpeg"),
                                ("PIL", "Pillow")]:
            if importlib.util.find_spec(module) is None:
                missing.append(package)
        if not missing:
            return
        if getattr(sys, "frozen", False):
            QMessageBox.warning(self, "Incomplete Windows build",
                                "Packaged executable is missing: " + ", ".join(missing) +
                                "\nRebuild using build_windows.cmd; it bundles Python dependencies.")
            return
        answer = QMessageBox.question(
            self, "Install missing dependencies?",
            "The following Python packages are missing:\n" + "\n".join(missing) +
            "\n\nInstall them into the Python interpreter running TTV?\n"
            "No separate tools need to be on PATH.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes)
        if answer == QMessageBox.StandardButton.Yes:
            self._begin("dependencies")

    def closeEvent(self, event):
        if any(p.active for p in getattr(self,"native_panels",[])) or any(p.job is not None for p in getattr(self,"image_studios",[])):
            event.ignore();QMessageBox.information(self,"Task running","Cancel or wait for the current local task before closing.");return
        if getattr(self,"web_studio",None) is not None and self.web_studio.task is not None:
            event.ignore()
            QMessageBox.information(self,"Setup running","Wait for model import or remote setup to finish before closing.")
            return
        if getattr(self, "image_studio", None) is not None and self.image_studio.job is not None:
            event.ignore()
            QMessageBox.information(self, "Image task running", "Cancel or wait for the image task before closing.")
            return
        if self.worker and self.worker.isRunning():
            event.ignore()
            QMessageBox.information(self, "Task still running",
                                    "Cancel or wait for the active task before closing.")
            return
        self.sidebar_restore_timer.stop()
        if getattr(self, "phone", None) is not None:
            self.phone.stop()
        movie=getattr(getattr(self,"gif_studio",None),"movie",None)
        if movie is not None:
            movie.stop();movie.setFileName("")
        self.local_studio.close()
        self.player.stop()
        self.player.setSource(QUrl())
        if self.preview:
            try:
                self.preview.unlink(missing_ok=True)
            except OSError:
                pass
        for panel in getattr(self,'image_studios',[]):panel.save_draft()
        self._save_preferences()
        super().closeEvent(event)

def _single_instance_lock():
    """Hold a lock so a second copy of TTV refuses to start.

    Without this, launching twice leaves two programs sharing one settings file and
    two windows competing for the same CPU, which is how three "running" instances
    appeared while only one window was visible.
    """
    try:
        from PySide6.QtCore import QLockFile
        lock_path = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "BGGremlinGroup" / "TTV" / "ttv.lock"
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        lock = QLockFile(str(lock_path))
        # 30s, not 0: a crashed instance must not lock the program out forever.
        lock.setStaleLockTime(30_000)
        return lock if lock.tryLock(100) else None
    except Exception:
        return True  # never block startup on a lock problem


def main() -> int:
    guard = _single_instance_lock()
    if guard is None:
        print("TTV is already running.")
        return 0
    app = QApplication(sys.argv)
    from ttv.ui.wheel_guard import WheelGuard
    app.wheel_guard=WheelGuard(app)
    app.installEventFilter(app.wheel_guard)
    from ttv.ui.theme import apply as apply_theme
    apply_theme(app, CSS)
    app.setApplicationName("BG Gremlin TTV")
    app.setOrganizationName("BG Gremlin Group")
    app.setFont(QFont("Segoe UI", 10))
    # Output folders exist before any tab opens, beside the app for every user.
    try:
        from ttv.core.output_paths import ensure_all
        ensure_all(read_settings().get("output_root"))
    except Exception:
        pass
    splash=QWidget(None,Qt.WindowType.FramelessWindowHint|Qt.WindowType.SplashScreen)
    splash.setStyleSheet("background:#000000;color:#ffffff;")
    splash.setFixedSize(370,300)
    splash_layout=QVBoxLayout(splash)
    emblem=QLabel();emblem.setAlignment(Qt.AlignmentFlag.AlignCenter)
    emblem.setPixmap(branded_pixmap().scaled(160,170,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
    splash_layout.addWidget(emblem)
    title=QLabel("BGGG  ·  TEXT TO VARIOUS");title.setAlignment(Qt.AlignmentFlag.AlignCenter)
    splash_layout.addWidget(title)
    splash.setWindowOpacity(0.0);splash.show()
    fade=QPropertyAnimation(splash,b"windowOpacity",splash);fade.setDuration(850);fade.setStartValue(0.0);fade.setEndValue(1.0);fade.start()
    if os.name=="nt":
        try:
            import winsound,wave,math
            sound=io.BytesIO()
            with wave.open(sound,"wb") as wav:
                wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(22050)
                wav.writeframes(b"".join(int(3500*math.sin(2*math.pi*(390+180*i/4410)*i/22050)*(1-i/4410)).to_bytes(2,"little",signed=True) for i in range(4410)))
            winsound.PlaySound(sound.getvalue(),winsound.SND_MEMORY|winsound.SND_NODEFAULT)
        except (OSError,RuntimeError):pass
    def open_studio():
        window=Studio();app.main_window=window;window.show();splash.close()
        import ttv.core.first_run as first_run
        if not first_run.ensure_contract(window):
            window.close();QTimer.singleShot(0,app.quit);return
        try:
            if first_run.needs_setup():QTimer.singleShot(300,lambda:first_run.offer_setup(window))
        except Exception:pass
    QTimer.singleShot(1000,open_studio)
    return app.exec()

def _restore_worker_stdio() -> None:
    """A PyInstaller --windowed child may not have Python stdout/stderr objects.

    The GUI passes a real pipe to the worker. Reattach that handle when possible
    so the parent can display synthesis progress and diagnostics. If no console
    pipe exists, send worker messages to the null device instead of crashing.
    """
    if sys.stdout is None:
        writer = None
        if os.name == "nt":
            try:
                import ctypes
                import msvcrt
                handle = ctypes.windll.kernel32.GetStdHandle(-11)
                if handle and handle != ctypes.c_void_p(-1).value:
                    descriptor = msvcrt.open_osfhandle(handle, os.O_WRONLY)
                    writer = os.fdopen(descriptor, "w", buffering=1, encoding="utf-8")
            except (OSError, ValueError, AttributeError):
                writer = None
        sys.stdout = writer or open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = sys.stdout


def entrypoint():
    if len(sys.argv) > 2 and sys.argv[1] == "--ttv-media-check":
        from ttv.core.verification.media_verification import verify as verify_media
        raise SystemExit(verify_media(Path(sys.argv[2])))
    elif len(sys.argv) > 2 and sys.argv[1] == "--ttv-studio-check":
        from ttv.core.verification.studio_verification import verify as verify_studio
        raise SystemExit(verify_studio(Path(sys.argv[2]), serve="--serve" in sys.argv))
    elif len(sys.argv)>3 and sys.argv[1]=='--ttv-native-chat-check':
        from ttv.core.verification.native_chat_live import verify as verify_native_chat
        history='long' if '--long-history' in sys.argv else 'fresh'
        cancel=next((sys.argv[i+1] for i,a in enumerate(sys.argv[:-1]) if a=='--cancel-phase'),None)
        if cancel not in (None,'loading','memory','generation'):raise SystemExit('Invalid cancellation phase')
        raise SystemExit(verify_native_chat(Path(sys.argv[2]),sys.argv[3],history_kind=history,thinking='--no-think' not in sys.argv,cancel_phase=cancel,resume_only='--resume-only' in sys.argv))
    elif len(sys.argv)>3 and sys.argv[1]=='--ttv-gguf-startup-check':
        from ttv.core.verification.gguf_startup_verification import verify as verify_gguf_startup
        raise SystemExit(verify_gguf_startup(Path(sys.argv[2]),sys.argv[3],selectors_only='--selectors-only' in sys.argv,no_think='--no-think' in sys.argv))
    elif len(sys.argv)>2 and sys.argv[1]=='--ttv-layout-check':
        from ttv.core.verification.studio_verification import verify as verify_layout
        raise SystemExit(verify_layout(Path(sys.argv[2]),layout_only=True))
    elif len(sys.argv)>2 and sys.argv[1]=='--ttv-agent-chat-ui-check':
        from ttv.core.verification.agent_chat_verification import verify as verify_agent_chat_ui
        raise SystemExit(verify_agent_chat_ui(Path(sys.argv[2])))
    elif len(sys.argv)>3 and sys.argv[1]=='--ttv-training-check':
        from ttv.core.verification.training_verification import verify as verify_training
        raise SystemExit(verify_training(Path(sys.argv[2]),Path(sys.argv[3])))
    elif len(sys.argv)>2 and sys.argv[1]=='--ttv-coding-delivery-check':
        from ttv.core.verification.coding_delivery_verification import verify as verify_coding_delivery
        raise SystemExit(verify_coding_delivery(Path(sys.argv[2]),sys.argv[3] if len(sys.argv)>3 else 'coder-3b'))
    elif len(sys.argv)>2 and sys.argv[1]=='--ttv-training-lifecycle-check':
        from ttv.core.verification.training_lifecycle_verification import verify as verify_training_lifecycle
        raise SystemExit(verify_training_lifecycle(Path(sys.argv[2])))
    elif len(sys.argv)>2 and sys.argv[1]=='--ttv-new-studios-check':
        from ttv.core.verification.new_studios_verification import verify as verify_new_studios
        raise SystemExit(verify_new_studios(Path(sys.argv[2]),Path(sys.argv[4]) if len(sys.argv)>4 and sys.argv[3]=='--reuse-video' else None))
    elif len(sys.argv) > 3 and sys.argv[1] == "--ttv-flux-check":
        from ttv.core.verification.flux_verification import verify as verify_flux
        raise SystemExit(verify_flux(Path(sys.argv[2]), sys.argv[3], edit="--edit" in sys.argv))
    elif len(sys.argv) > 3 and sys.argv[1] == "--ttv-agent-check":
        from ttv.core.verification.agent_verification import verify as verify_agent
        raise SystemExit(verify_agent(Path(sys.argv[2]),sys.argv[3],command='--command' in sys.argv))
    elif len(sys.argv) > 3 and sys.argv[1] == '--ttv-image-check':
        from ttv.core.verification.image_verification import verify as verify_image
        raise SystemExit(verify_image(Path(sys.argv[2]),Path(sys.argv[3])))
    elif len(sys.argv)>4 and sys.argv[1]=='--ttv-image-workflow-check':
        from ttv.core.verification.image_workflow_verification import verify as verify_image_workflow
        raise SystemExit(verify_image_workflow(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4]))
    elif len(sys.argv)>2 and sys.argv[1]=='--ttv-instruction-edit-check':
        from ttv.core.verification.instruction_edit_verification import verify as verify_instruction_edit
        raise SystemExit(verify_instruction_edit(Path(sys.argv[2])))
    if len(sys.argv) > 2 and sys.argv[1] == "--ttv-self-test":
        from ttv.core.verification.offline_selftest import verify
        raise SystemExit(verify(Path(sys.argv[2])))
    if len(sys.argv) > 1 and sys.argv[1] == "--ttv-worker":
        # The same EXE provides an isolated CPU subprocess; no external Python.
        _restore_worker_stdio()
        sys.argv = [sys.argv[0], *sys.argv[2:]]
        from ttv.voice.optional_worker import main as worker_main
        try:
            worker_main()
        except Exception:
            import traceback
            traceback.print_exc()
            raise SystemExit(1)
    else:
        raise SystemExit(main())
