"""Read-only application resources, independent of cwd and user data locations.

Source checkouts keep assets at the repository root. PyInstaller puts them in
``_MEIPASS``; external engine workers use the matching on-disk package there.
Output and per-user storage policy remain in output_paths and portable_state.
"""
from __future__ import annotations

from pathlib import Path
import sys


def package_root() -> Path:
    return Path(__file__).resolve().parents[1]


def source_root() -> Path:
    import_root = package_root().parent
    return import_root.parent if import_root.name == "src" else import_root


def resource_root() -> Path:
    return Path(sys._MEIPASS) if hasattr(sys, "_MEIPASS") else source_root()


def application_root() -> Path:
    return Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else source_root()


def asset_path(*parts: str) -> Path:
    return resource_root().joinpath("assets", *parts)


_WORKERS = {
    "image": ("image", "image_worker.py"),
    "training": ("training", "training_worker.py"),
    "video": ("media", "video_worker.py"),
    "browser": ("agents", "browser_worker.py"),
    "voice": ("voice", "optional_worker.py"),
}


def worker_path(kind: str) -> Path:
    """One canonical source script per worker, also shipped outside the PYZ.

    Image workers are still copied to their isolated job directory by
    image_engine: its incompatible Transformers runtime must stay isolated.
    """
    return resource_root().joinpath("ttv", *_WORKERS[kind]) if getattr(sys, "frozen", False) else package_root().joinpath(*_WORKERS[kind])
