"""First-run setup: tell the user what this install still needs, then get it.

A fresh copy of TTV contains the program and nothing else. The speech, avatar
and image engines live in %LOCALAPPDATA%\\BGGremlinGroup\\TTV\\engines and are
downloaded once, with their own isolated Python, on first use. Until now that
was discovered by clicking a tab and reading an error; this module reports the
whole situation up front and can install everything missing in one pass.

Nothing here installs without an explicit request, and the total download is
stated before anything starts.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

SETUP_FLAG = "setup_complete"


def data_root() -> Path:
    home = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    return home / "BGGremlinGroup" / "TTV"


def settings_path() -> Path:
    root = Path(os.environ.get("APPDATA") or (Path.home() / ".config"))
    return root / "BGGremlinGroup" / "TTV" / "settings.json"


@dataclass(frozen=True)
class Component:
    key: str
    label: str
    detail: str
    download_gib: float

    def installed(self) -> bool:
        try:
            if self.key == "image":
                from image_engine import image_ready
                return image_ready()
            if self.key == "sadtalker":
                # The avatar engine is installed by neural_avatar, not the generic
                # optional_engines registry, so engine_ready() reports it missing
                # even when a photo-to-MP4 render works.
                from neural_avatar import neural_ready
                return neural_ready()
            from optional_engines import engine_ready
            return engine_ready(self.key)
        except Exception:
            return False


COMPONENTS: tuple[Component, ...] = (
    Component("chatterbox", "Chatterbox Nano voice cloning",
              "Reference-voice narration and cloning, the best-quality speech engine here", 4.6),
    Component("openvoice", "OpenVoice V2 timbre conversion",
              "Second cloning engine, tone-colour conversion on top of Kokoro voices", 1.4),
    Component("sadtalker", "Neural talking-head avatar",
              "SadTalker on CPU: turns one photo plus audio into an MP4", 3.7),
    Component("image", "Image engine (DreamShaper 8)",
              "Local SD 1.5 image generation, editing and unremembering sequences", 2.2),
)

# Kokoro/Piper voices ship with the program itself and need no download.
BUILT_IN = "Kokoro and Piper voices are bundled with the program and already work."


def status() -> list[tuple[Component, bool]]:
    return [(component, component.installed()) for component in COMPONENTS]


def missing() -> list[Component]:
    return [component for component, present in status() if not present]


def download_total(components: list[Component] | None = None) -> float:
    return round(sum(component.download_gib for component in (components if components is not None else missing())), 1)


def summary_text() -> str:
    rows = status()
    ready = sum(1 for _c, present in rows if present)
    lines = [f"{ready} of {len(rows)} optional engines are installed.", ""]
    for component, present in rows:
        mark = "ready    " if present else "missing  "
        lines.append(f"  {mark} {component.label}  (~{component.download_gib:.1f} GiB)")
        if not present:
            lines.append(f"           {component.detail}")
    still_missing = [c for c, present in rows if not present]
    if still_missing:
        lines += ["", f"Installing everything missing needs about {download_total(still_missing):.1f} GiB of downloads."]
    lines += ["", BUILT_IN]
    return "\n".join(lines)


def install_missing(progress=None, cancelled=None) -> dict:
    """Install every missing engine in order. Returns what happened per component."""
    report = {"installed": [], "skipped": [], "failed": []}
    todo = missing()
    if not todo:
        return report
    notify = progress or (lambda _p, _m: None)
    stop = cancelled or (lambda: False)
    for index, component in enumerate(todo):
        if stop():
            raise InterruptedError("Setup cancelled")
        base = index / len(todo)

        def component_progress(fraction: float, message: str, _base=base, _n=len(todo)) -> None:
            notify(min(1.0, _base + max(0.0, min(1.0, fraction)) / _n), f"{component.label}: {message}")

        try:
            if component.key == "image":
                from image_engine import install_image_engine
                install_image_engine(component_progress, stop)
            elif component.key == "sadtalker":
                from neural_avatar import install_neural_avatar
                install_neural_avatar(component_progress, stop)
            else:
                from optional_engines import install_engine
                install_engine(component.key, component_progress, stop)
        except InterruptedError:
            raise
        except Exception as error:
            report["failed"].append((component.label, str(error)))
            continue
        report["installed"].append(component.label)
    mark_complete()
    notify(1.0, "Setup finished")
    return report


def needs_setup() -> bool:
    """True only on a genuinely fresh install where something optional is missing."""
    if settings_path().is_file():
        try:
            if json.loads(settings_path().read_text(encoding="utf-8")).get(SETUP_FLAG):
                return False
        except Exception:
            pass
    return bool(missing())


def mark_complete() -> None:
    try:
        path = settings_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {}
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8")) or {}
        data[SETUP_FLAG] = True
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception:
        pass


def offer_setup(parent=None) -> bool:
    """Show the themed first-run dialog. Returns True if an install was started."""
    try:
        from PySide6.QtCore import QThread, Signal
        from PySide6.QtWidgets import (QApplication, QDialog, QDialogButtonBox, QLabel,
                                       QProgressBar, QVBoxLayout)
    except Exception:
        return False
    app = QApplication.instance()
    if app is None:
        return False
    try:
        from theme import apply as apply_theme
        if not app.styleSheet():
            apply_theme(app)
    except Exception:
        pass

    todo = missing()
    if not todo:
        mark_complete()
        return False

    dialog = QDialog(parent)
    dialog.setWindowTitle("BG Gremlin TTV — first run")
    dialog.setMinimumWidth(600)
    layout = QVBoxLayout(dialog)
    heading = QLabel("One-time setup")
    heading.setStyleSheet("font-size: 19px; font-weight: 800;")
    layout.addWidget(heading)
    body = QLabel(
        "The program and its built-in Kokoro/Piper voices are ready.\n\n"
        "These optional engines download once and stay offline afterwards:\n\n"
        + "\n".join(f"  •  {c.label} — about {c.download_gib:.1f} GiB" for c in todo)
        + f"\n\nTotal download: about {download_total(todo):.1f} GiB.\n"
          "Nothing is installed unless you choose to.")
    body.setWordWrap(True)
    layout.addWidget(body)
    progress = QProgressBar()
    progress.setVisible(False)
    status = QLabel("")
    status.setWordWrap(True)
    layout.addWidget(progress)
    layout.addWidget(status)
    buttons = QDialogButtonBox()
    install = buttons.addButton("Install now", QDialogButtonBox.ButtonRole.AcceptRole)
    later = buttons.addButton("Not now", QDialogButtonBox.ButtonRole.RejectRole)
    layout.addWidget(buttons)

    class Worker(QThread):
        tick = Signal(float, str)
        done = Signal(object)
        def run(self):
            try:
                self.done.emit(install_missing(self.tick.emit, self.isInterruptionRequested))
            except Exception as error:
                self.done.emit({"installed": [], "failed": [("setup", str(error))], "skipped": []})

    worker = Worker()
    started = {"value": False}

    def on_tick(fraction, message):
        progress.setValue(int(fraction * 100))
        status.setText(message)

    def on_done(report):
        failed = report.get("failed") or []
        if failed:
            status.setText("Finished with problems: " + "; ".join(f"{n}: {e[:80]}" for n, e in failed))
        else:
            status.setText("Setup complete. Everything above is ready to use.")
        install.setEnabled(True)
        later.setText("Close")

    def start_install():
        started["value"] = True
        install.setEnabled(False)
        progress.setVisible(True)
        progress.setValue(0)
        status.setText("Starting…")
        worker.start()

    worker.tick.connect(on_tick)
    worker.done.connect(on_done)
    install.clicked.connect(start_install)
    later.clicked.connect(dialog.reject)
    dialog.exec()
    return started["value"]


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="TTV first-run setup")
    parser.add_argument("--status", action="store_true", help="report what is installed")
    parser.add_argument("--install", action="store_true", help="install everything missing")
    parser.add_argument("--yes", action="store_true", help="install without the confirmation prompt")
    arguments = parser.parse_args(argv)
    if arguments.status or not arguments.install:
        print(summary_text())
        if not arguments.install:
            return 0
    todo = missing()
    if not todo:
        print("Everything optional is already installed.")
        mark_complete()
        return 0
    print(f"\n{len(todo)} component(s) missing, about {download_total(todo):.1f} GiB of downloads.")
    if not arguments.yes:
        answer = input("Install now? [y/N] ").strip().lower()
        if answer not in {"y", "yes"}:
            print("Nothing was installed.")
            return 1
    report = install_missing(progress=lambda p, m: print(f"{p * 100:5.1f}% {m}"))
    print(f"\ninstalled: {len(report['installed'])}  failed: {len(report['failed'])}")
    for label, error in report["failed"]:
        print(f"  FAILED {label}: {error[:200]}")
    return 0 if not report["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
