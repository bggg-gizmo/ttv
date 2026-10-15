"""BG Gremlin Group — TTV desktop application (Qt, CPU only)."""
from __future__ import annotations

import base64
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QLinearGradient
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog,
    QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QMessageBox, QProgressBar, QPushButton, QScrollArea, QSizePolicy,
    QSpacerItem, QSplitter, QTextEdit, QVBoxLayout, QWidget,
)

from ttv_core import (
    CATALOGUE, VOICE_BY_KEY, Voice, export_audio, install_voice,
    model_files, new_preview_path, read_settings, ready, save_settings,
    rescan_voice_library, speaker_options, synthesize,
)
from optional_engines import (
    engine_ready, import_kokoro_pt, install_engine, pt_style_environment, run_engine,
)
from ttv_core import imported_voice_catalogue, imported_style_root

ADVANCED = [
    Voice("chatterbox_nano", "Nano · Reference voice", "Chatterbox", "English",
          description="CPU cloning · your reference recording"),
    Voice("openvoice_v2", "OpenVoice V2 · Voice conversion", "OpenVoice", "English",
          description="CPU timbre conversion · choose a Kokoro base"),
]
ALL_UI_VOICES = CATALOGUE + ADVANCED
UI_VOICE_BY_KEY = {v.key: v for v in ALL_UI_VOICES}
ENGINE_IDS = {"Chatterbox": "chatterbox", "OpenVoice": "openvoice"}


APP_TITLE = "TTV | BG Gremlin Group"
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
QScrollBar:vertical { background: #171121; width: 9px; border: none; }
QScrollBar::handle:vertical { background: #59416B; border-radius: 4px; min-height: 26px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
"""

def bundled_asset(filename: str) -> Path:
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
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
                                       self.isInterruptionRequested, base_audio=base)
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
            elif self.kind == "export":
                export_audio(self.params["wav"], self.params["output"])
                self.success.emit(("export", str(self.params["output"])))
            elif self.kind == "dependencies":
                if getattr(sys, "frozen", False):
                    raise RuntimeError("Packaged builds include Python dependencies. Rebuild if a module is missing.")
                commands = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check",
                            "kokoro-onnx", "piper-tts", "soundfile", "imageio-ffmpeg"]
                self.update.emit(0.1, "Installing missing Python packages into this interpreter")
                subprocess.run(commands, check=True, capture_output=True, text=True,
                               timeout=1800, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                self.update.emit(1, "Runtime dependencies installed")
                self.success.emit("dependencies")
            else:
                raise ValueError(f"Unknown task: {self.kind}")
        except InterruptedError as exc:
            self.failure.emit(str(exc))
        except subprocess.CalledProcessError as exc:
            details = (exc.stderr or exc.stdout or str(exc)).strip()
            self.failure.emit(details[-3000:])
        except Exception as exc:
            self.failure.emit(f"{type(exc).__name__}: {exc}")

class Studio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = read_settings()
        self._voice_dir = Path(str(self.config["voice_dir"])).expanduser()
        self.preview: Path | None = None
        self.worker: Job | None = None
        self._reference_audio: Path | None = None
        self.audio_output = QAudioOutput(self)
        self.audio_output.setVolume(0.9)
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
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        sidebar = QWidget(objectName="sidebar")
        sidebar.setFixedWidth(237)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(24, 26, 24, 25)
        side.setSpacing(17)
        logo = QLabel()
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pix = branded_pixmap()
        if not pix.isNull():
            logo.setPixmap(pix.scaled(184, 184, Qt.AspectRatioMode.KeepAspectRatio,
                                      Qt.TransformationMode.SmoothTransformation))
        else:
            logo.setText("BG\nGREMLIN\nGROUP")
        logo.setFixedHeight(184)
        side.addWidget(logo)
        side.addWidget(self._label("BG GREMLIN GROUP", "eyebrow"))
        side.addWidget(self._label("TEXT TO VOICE", "title"))
        side.addWidget(self._label("Private, fully offline narration studio.\nVoice models embedded · CPU only."))
        side.addSpacing(12)
        side.addWidget(self._label("VOICE LIBRARY", "eyebrow"))
        self.library_count = self._label("", "stat")
        side.addWidget(self.library_count)
        self.storage_label = self._label("")
        self.storage_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        side.addWidget(self.storage_label)
        change = QPushButton("Change voice folder")
        change.setObjectName("quiet")
        change.clicked.connect(self._change_directory)
        side.addWidget(change)
        open_folder = QPushButton("Open voice folder")
        open_folder.setObjectName("quiet")
        open_folder.clicked.connect(self._open_directory)
        side.addWidget(open_folder)
        import_pt = QPushButton("Import Kokoro .pt voice")
        import_pt.setObjectName("quiet")
        import_pt.clicked.connect(self._choose_pt_import)
        side.addWidget(import_pt)
        side.addStretch()
        side.addWidget(self._label("MODEL SOURCES", "eyebrow"))
        side.addWidget(self._label("Kokoro, Piper, Chatterbox Nano and OpenVoice V2.\nAll models in the full EXE.\nDownloads occur only while building."))
        side.addWidget(self._label("TTV / BG Gremlin Group  •  v1.0"))
        sidebar_scroll = QScrollArea()
        sidebar_scroll.setObjectName("sidebarScroll")
        sidebar_scroll.setWidgetResizable(True)
        sidebar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sidebar_scroll.setFrameShape(QFrame.Shape.NoFrame)
        sidebar_scroll.setFixedWidth(237)
        sidebar_scroll.setWidget(sidebar)
        # The sidebar can scroll vertically at 125-200% display scaling or
        # when the window is shortened; logo and controls are never clipped.
        sidebar_scroll.setStyleSheet(
            "QScrollArea#sidebarScroll { background: #100D17; border: none;"
            " border-right: 1px solid #3A284D; }"
        )
        outer.addWidget(sidebar_scroll)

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
        pick_audio = QPushButton("Choose WAV / MP3 reference…")
        pick_audio.setObjectName("quiet")
        pick_audio.clicked.connect(self._choose_reference)
        advanced_layout.addWidget(pick_audio)
        self.base_label = self._label("OPENVOICE BASE NARRATOR", "eyebrow")
        advanced_layout.addWidget(self.base_label)
        self.base_voice = QComboBox()
        for preset in CATALOGUE:
            if preset.engine == "Kokoro":
                self.base_voice.addItem(f"{preset.name} · {preset.accent}", preset.key)
        self.base_voice.setCurrentIndex(max(0, self.base_voice.findData("bf_emma")))
        advanced_layout.addWidget(self.base_voice)
        self.advanced_tip = self._label(
            "Use a clean 5–20 second recording of a voice you are authorised to clone. "
            "The reference stays local.")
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
        outer.addWidget(area, stretch=1)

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
                    "Install separately for CPU inference; the audio stays local.")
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
        if self.worker is not None:
            return
        self.player.stop()
        self.play_button.setText("▶  Play")
        self._task_progress = True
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
        self._status("Starting task…")
        self.worker.start()

    def _progress(self, fraction: float, message: str):
        self.progress_bar.setValue(int(max(0, min(1, fraction)) * 100))
        self._status(message)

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
            str(self._voice_dir), "Audio Files (*.wav *.mp3 *.flac *.ogg *.m4a)")
        if filename:
            self._reference_audio = Path(filename)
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
                    "Select a WAV or MP3 voice reference from the reference-audio controls.")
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
                        base_voice=self.base_voice.currentData())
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

    def _export(self):
        if not self.preview or not self.preview.is_file():
            return
        extension = str(self.format.currentData())
        directory = str(self.config.get("last_export_dir") or Path.home() / "Documents")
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
        elif isinstance(result, tuple) and result[0] == "generate":
            old = self.preview
            self.preview = Path(result[1])
            self.player.setSource(QUrl.fromLocalFile(str(self.preview)))
            self.playback_bar.setValue(0)
            self.play_button.setText("▶  Play")
            self._status("Voiceover generated. Play it or export as MP3/WAV.")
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
        if "cancelled" not in error.lower():
            QMessageBox.warning(self, "TTV task failed", error)

    def _finished(self):
        finished = self.worker
        self.worker = None
        self._task_progress = False
        if finished is not None:
            finished.deleteLater()
        self._refresh_state()
        # Task and playback each have their own stable progress bar; do not
        # reset completed task progress when starting an audio preview.
        if self.preview and self.preview.is_file():
            self._position_changed(self.player.position())

    def _check_dependencies(self):
        missing = []
        for module, package in [("kokoro_onnx", "kokoro-onnx"),
                                ("piper", "piper-tts"),
                                ("soundfile", "soundfile"),
                                ("imageio_ffmpeg", "imageio-ffmpeg")]:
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
        if self.worker and self.worker.isRunning():
            event.ignore()
            QMessageBox.information(self, "Task still running",
                                    "Cancel or wait for the active task before closing.")
            return
        self.player.stop()
        self.player.setSource(QUrl())
        if self.preview:
            try:
                self.preview.unlink(missing_ok=True)
            except OSError:
                pass
        self._save_preferences()
        super().closeEvent(event)

def main() -> int:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(CSS)
    app.setApplicationName("BG Gremlin TTV")
    app.setOrganizationName("BG Gremlin Group")
    app.setFont(QFont("Segoe UI", 10))
    window = Studio()
    window.show()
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


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--ttv-self-test":
        from offline_selftest import verify
        raise SystemExit(verify(Path(sys.argv[2])))
    if len(sys.argv) > 1 and sys.argv[1] == "--ttv-worker":
        # The same EXE provides an isolated CPU subprocess; no external Python.
        _restore_worker_stdio()
        sys.argv = [sys.argv[0], *sys.argv[2:]]
        from optional_worker import main as worker_main
        worker_main()
    else:
        raise SystemExit(main())
