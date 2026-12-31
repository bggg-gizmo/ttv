"""Where TTV writes its finished work.

Outputs live beside the application, not at a fixed path: a frozen EXE writes
into its own folder, a source run writes into the project folder, and a user who
wants them elsewhere sets ``output_root`` in the settings file. Every folder is
created on demand, so a first run never opens a save dialog pointing at
Documents, and no path is baked in for one particular machine.
"""
from __future__ import annotations

from ttv.core.paths import source_root

import os
import sys
from pathlib import Path

# kind -> folder name, in the order the tabs use them
FOLDERS = {"image": "IMAGE_OUT", "video": "VIDEO_OUT", "voice": "VOICE_OUT",
           "print": "PRINT_OUT", "meme": "MEME_OUT", "gif": "GIF_OUT", "chat": "CHAT_OUT"}


def application_root() -> Path:
    """The folder the app lives in: the EXE's folder, or the source checkout."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return source_root()


def output_root(configured: str | os.PathLike | None = None) -> Path:
    """Honour an explicit setting first, otherwise use the application folder."""
    if configured:
        return Path(configured).expanduser()
    override = os.environ.get("TTV_OUTPUT_ROOT")
    if override:
        return Path(override).expanduser()
    base = application_root()
    return (base.parent if (base / "engines").is_dir() else base) / "OUTPUTS"


def writable(folder: Path) -> bool:
    """True when this folder can actually be written to, not merely created."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        probe = folder / ".ttv-write-test"
        probe.write_bytes(b"")
        probe.unlink()
        return True
    except OSError:
        return False


def fallback_root() -> Path:
    """Where outputs go when the program's own folder is read-only.

    A copy unpacked into Program Files cannot create IMAGE_OUT beside itself, and
    failing at save time would break every export without explaining why. The
    per-user application folder is always writable.
    """
    import os
    local = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    return local / "BGGremlinGroup" / "TTV" / "outputs"


def output_dir(kind: str, configured: str | os.PathLike | None = None) -> Path:
    """Return the folder for one output kind, creating it if it does not exist."""
    folder_name = FOLDERS.get(kind)
    if folder_name is None:
        raise ValueError(f"Unknown output kind: {kind}")
    folder = output_root(configured) / folder_name
    if writable(folder):
        return folder
    if configured or os.environ.get("TTV_OUTPUT_ROOT"):
        raise OSError(f"The selected output folder is not writable: {folder}")
    alternative = fallback_root() / folder_name
    if writable(alternative):
        return alternative
    raise OSError(f"No writable output folder for {kind}: tried {folder} and {alternative}")


def default_target(kind: str, filename: str, configured: str | os.PathLike | None = None) -> Path:
    """A default save path inside the right folder; the folder is created first."""
    return output_dir(kind, configured) / filename


def ensure_all(configured: str | os.PathLike | None = None) -> dict[str, Path]:
    """Create every output folder once, so the UI can offer them immediately."""
    return {kind: output_dir(kind, configured) for kind in FOLDERS}
