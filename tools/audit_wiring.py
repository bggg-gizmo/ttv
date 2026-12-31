"""Find code that exists but nothing can reach.

A feature is not "done" because the function works: it is done when a control calls
it and its result reaches the user. This scans the repo for:

* public functions nobody references (dead features)
* UI attributes that are created but never connected or read (dead controls)
* placeholder bodies (pass / NotImplementedError / TODO) in shipping modules
* modules that no other module imports

    .venv\\Scripts\\python.exe tools\\audit_wiring.py
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = {".venv", "build", "dist", "bundle", "assets", "__pycache__", ".git"}
APP_FILES = sorted([*(ROOT / "src/ttv").rglob("*.py"),
                    *(ROOT / "tests").glob("*.py"), *(ROOT / "tools").glob("*.py")])
SHIPPING = [p for p in APP_FILES if "src" in p.relative_to(ROOT).parts]

# Functions that legitimately have no internal caller.
ENTRY_POINTS = {"main", "run", "verify", "install", "uninstall", "compose", "apply",
                "report", "offer_setup", "review_prompt", "create_stl", "choose_source",
                "update_job_progress", "restore_draft", "save_draft", "install_missing",
                "summary_text", "needs_setup", "mark_complete", "download_total",
                "already_present", "keys", "installed", "path", "size_bytes", "gib",
                "human", "remove", "categories", "check", "writable", "fallback_root",
                "output_dir", "default_target", "ensure_all", "application_root",
                "output_root", "lithophane", "relief", "depth_relief", "depth_map",
                "mesh_stats", "write_stl", "cards_from_folder", "prepare_dataset",
                "import_folder", "apply_preset", "apply_look", "mode_changed",
                "shape", "style", "mix_style", "photo_style", "camera", "film_stock",
                "lighting"}


QT_OVERRIDES = {"paintEvent", "mousePressEvent", "mouseReleaseEvent", "closeEvent",
                "sizeHint", "resizeEvent", "showEvent", "keyPressEvent", "wheelEvent",
                "eventFilter", "dragEnterEvent", "dropEvent", "enterEvent", "leaveEvent"}

# Files with a __main__ block are run directly by build_windows.cmd or by a user.
SCRIPT_FILES = {"build_icon.py", "bundle_models.py", "bundle_pt_styles.py",
                "prepare_full_offline.py", "smoke_audio.py", "smoke_full_offline.py",
                "verify_offline_exe.py", "offline_selftest.py", "bench_image.py",
                "audit_contracts.py", "audit_wiring.py", "verify_image_features.py"}


def public_functions(path: Path) -> list[str]:
    """Module-level functions only.

    Nested functions (callbacks wired to signals inside another function) are not
    candidates: they are only reachable through their enclosing scope, so counting
    them as public produced dozens of false positives.
    """
    tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    return [node.name for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and not node.name.startswith("_")]


def references(name: str, exclude: Path) -> int:
    pattern = re.compile(rf"\b{re.escape(name)}\b")
    hits = 0
    for other in APP_FILES:
        if other == exclude:
            continue
        try:
            hits += len(pattern.findall(other.read_text(encoding="utf-8", errors="replace")))
        except OSError:
            continue
    return hits


def dead_functions() -> list[str]:
    problems = []
    for path in SHIPPING:
        if path.name in SCRIPT_FILES:
            continue
        for name in public_functions(path):
            if name in ENTRY_POINTS or name in QT_OVERRIDES:
                continue
            if references(name, path) == 0:
                problems.append(f"{path.name}: {name}() has no caller")
    return problems


def dead_controls() -> list[str]:
    problems = []
    for path in SHIPPING:
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in re.finditer(r"self\.(\w+)\s*=\s*(QPushButton|QComboBox|QSpinBox|"
                                 r"QDoubleSpinBox|QCheckBox|QLineEdit|QTextEdit)\(\)", text):
            name = match.group(1)
            used = len(re.findall(rf"self\.{name}\b", text))
            if used <= 1:
                problems.append(f"{path.name}: self.{name} is created and never used")
    return problems


def placeholders() -> list[str]:
    problems = []
    for path in SHIPPING:
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            stripped = line.strip()
            if stripped in {"pass", "...", "raise NotImplementedError"}:
                # Bare `pass` inside an except/finally block is error suppression,
                # not an unfinished feature, and reporting it buried the real ones.
                window = path.read_text(encoding="utf-8", errors="replace").splitlines()
                previous = next((l.strip() for l in reversed(window[max(0, number - 4):number - 1])
                                 if l.strip()), "")
                if not previous.startswith(("except", "finally", "try:", "if ", "else:", "elif", "for ", "with ")):
                    problems.append(f"{path.name}:{number}: placeholder body")
            elif "TODO" in stripped or "FIXME" in stripped:
                problems.append(f"{path.name}:{number}: {stripped[:70]}")
    return problems


def orphan_modules() -> list[str]:
    problems = []
    names = {p.stem for p in SHIPPING}
    all_text = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in APP_FILES)
    for name in sorted(names):
        if name in {"main", "__init__"} or f"{name}.py" in SCRIPT_FILES:
            continue
        if not re.search(rf"\b(import|from)\s+(?:ttv\.[\w.]+\.)?{re.escape(name)}\b", all_text):
            problems.append(f"{name}.py is imported by nothing")
    return problems


def main() -> int:
    groups = {
        "dead functions": dead_functions(),
        "dead controls": dead_controls(),
        "placeholders": placeholders(),
        "orphan modules": orphan_modules(),
    }
    total = sum(len(v) for v in groups.values())
    for title, problems in groups.items():
        print(f"\n{title}: {len(problems)}")
        for problem in problems[:25]:
            print("  -", problem)
    print(f"\n{total} wiring problem(s) across {len(SHIPPING)} shipping modules")
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
