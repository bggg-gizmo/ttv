"""Remove TTV's own storage, without touching the user's work.

Two ways in: a themed dialog that lists every category with its size and lets
each one be kept, or the command line for scripts (dry run unless --yes).

Out of scope by design, always: the folder the program sits in (its EXE, its
IMAGE_OUT / VOICE_OUT / VIDEO_OUT, the user's `voices` recordings). Those are the
user's files, not the installer's property, and an uninstaller that eats them is
a data-loss bug.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from ttv.core.paths import source_root


def data_root() -> Path:
    home = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    return home / "BGGremlinGroup" / "TTV"


def settings_file() -> Path:
    root = Path(os.environ.get("APPDATA") or (Path.home() / ".config"))
    return root / "BGGremlinGroup" / "TTV" / "settings.json"


@dataclass(frozen=True)
class Category:
    key: str
    label: str
    detail: str
    path: Path
    derived: bool = False  # rebuildable from the user's own recordings

    def size_bytes(self) -> int:
        target = self.path
        if not target.exists():
            return 0
        if target.is_file():
            return target.stat().st_size
        total = 0
        for entry in target.rglob("*"):
            try:
                if entry.is_file():
                    total += entry.stat().st_size
            except OSError:
                continue
        return total

    def gib(self) -> float:
        return round(self.size_bytes() / (1024 ** 3), 2)


def categories() -> list[Category]:
    root = data_root()
    return [
        Category("engines", "Engine runtimes and model weights",
                 "Chatterbox, OpenVoice, SadTalker and the image engine (~13.6 GiB when all installed)",
                 root / "engines"),
        Category("cache", "Caches", "Narration cache and scratch files", root / "cache"),
        Category("voices", "Imported voice references",
                 "Copies the importer made; rebuildable from your own recordings", root / "actors", derived=True),
        Category("cards", "Voice model cards",
                 "Regenerate with 'Export voice model cards'", root / "voicecards", derived=True),
        Category("training", "Prepared training datasets",
                 "Regenerate with 'Prepare voice training dataset'", root / "training", derived=True),
        Category("settings", "Settings", "Voice choices, last folders, setup flag", settings_file()),
    ]


def selected_default() -> list[Category]:
    """A clean uninstall, but the derived folders are listed so they can be kept."""
    return [category for category in categories() if category.size_bytes()]


def human(size: int) -> str:
    if size >= 1024 ** 3:
        return f"{size / 1024 ** 3:.2f} GiB"
    if size >= 1024 ** 2:
        return f"{size / 1024 ** 2:.1f} MiB"
    return f"{size / 1024:.0f} KiB"


def remove(chosen: list[Category]) -> dict:
    report = {"removed": [], "failed": [], "bytes": 0}
    for category in chosen:
        size = category.size_bytes()
        try:
            if category.path.is_dir():
                shutil.rmtree(category.path)
            elif category.path.is_file():
                category.path.unlink()
            report["removed"].append((category.label, size))
            report["bytes"] += size
        except OSError as error:
            report["failed"].append((category.label, str(error)))
    for leftover in (data_root(), settings_file().parent):
        try:
            if leftover.is_dir() and not any(leftover.iterdir()):
                leftover.rmdir()
        except OSError:
            pass
    return report


def _print_plan(chosen: list[Category], everything: list[Category]) -> None:
    print("The program itself and its output folders are never touched:")
    print(f"  {Path(sys.executable).parent if getattr(sys, 'frozen', False) else source_root()}")
    print("\nSelected for removal:")
    for category in everything:
        mark = "x" if category in chosen else " "
        print(f"  [{mark}] {category.label:<38} {human(category.size_bytes()):>10}   {category.path}")
    total = sum(category.size_bytes() for category in chosen)
    print(f"\nTotal to free: {human(total)}")


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Uninstall TTV's own storage")
    parser.add_argument("--yes", action="store_true", help="actually delete (otherwise a dry run)")
    parser.add_argument("--keep-derived", action="store_true",
                        help="keep imported voices, cards and training datasets")
    parser.add_argument("--only", default="", help="comma separated categories: engines,cache,voices,cards,training,settings")
    parser.add_argument("--gui", action="store_true", help="open the dialog instead")
    arguments = parser.parse_args(argv)

    everything = categories()
    if arguments.only:
        wanted = {part.strip() for part in arguments.only.split(",") if part.strip()}
        chosen = [category for category in everything if category.key in wanted]
    else:
        chosen = [category for category in everything
                  if category.size_bytes() and not (arguments.keep_derived and category.derived)]

    if arguments.gui:
        return _gui(everything, chosen)

    _print_plan(chosen, everything)
    if not arguments.yes:
        print("\nDry run. Re-run with --yes to delete the selected categories.")
        return 0
    report = remove(chosen)
    print(f"\nRemoved {len(report['removed'])} categories, freed {human(report['bytes'])}.")
    for label, error in report["failed"]:
        print(f"  FAILED {label}: {error}")
    return 0 if not report["failed"] else 1


def _gui(everything: list[Category], chosen: list[Category]) -> int:
    """Themed dialog so the uninstaller looks like the program, not the desktop."""
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QDialogButtonBox,
                                       QLabel, QMessageBox, QVBoxLayout)
    except Exception:
        print("PySide6 is unavailable; use the command line instead.", file=sys.stderr)
        return 1
    app = QApplication.instance() or QApplication(sys.argv)
    try:
        from ttv.ui.theme import apply as apply_theme
        apply_theme(app)
    except Exception:
        pass

    dialog = QDialog()
    dialog.setWindowTitle("Uninstall BG Gremlin TTV")
    dialog.setMinimumWidth(560)
    layout = QVBoxLayout(dialog)
    heading = QLabel("Remove the program's own storage")
    heading.setStyleSheet("font-size: 17px; font-weight: 700;")
    layout.addWidget(heading)
    layout.addWidget(QLabel("Your recordings, output folders and the program itself are never removed."))
    boxes = []
    for category in everything:
        box = QCheckBox(f"{category.label}  —  {human(category.size_bytes())}")
        box.setChecked(category in chosen)
        box.setEnabled(category.size_bytes() > 0)
        box.setToolTip(category.detail)
        layout.addWidget(box)
        boxes.append((category, box))
    layout.addWidget(QLabel("Checked categories are deleted permanently."))
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
    delete = buttons.addButton("Uninstall selected", QDialogButtonBox.ButtonRole.DestructiveRole)
    layout.addWidget(buttons)
    buttons.rejected.connect(dialog.reject)

    def do_delete():
        picked = [category for category, box in boxes if box.isChecked()]
        total = human(sum(category.size_bytes() for category in picked))
        if not picked:
            return
        if QMessageBox.question(dialog, "Delete permanently?",
                                f"Delete {len(picked)} categories, freeing {total}?\n\nThis cannot be undone.",
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        report = remove(picked)
        QMessageBox.information(dialog, "Uninstall finished",
                                f"Freed {human(report['bytes'])}.\n"
                                f"{len(report['failed'])} category(ies) could not be removed.")
        dialog.accept()

    delete.clicked.connect(do_delete)
    dialog.exec()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
