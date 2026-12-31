"""Discover existing CPU voice assets without modifying or importing their sources.

The current user's Windows profile is resolved dynamically; no developer's
account name, drive letter or private directory is baked into TTV.
"""
from __future__ import annotations

from ttv.core.paths import source_root

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from ttv.voice.ttv_core import CATALOGUE, Voice, located_model_files, ready, rescan_voice_library

NANO_REQUIRED = {
    "t3_nano_v1.safetensors": 600_000_000,
    "s3gen_meanflow.safetensors": 700_000_000,
    "ve.safetensors": 1_000_000,
    "vocab.json": 100_000,
    "merges.txt": 100_000,
    "tokenizer_config.json": 10,
    "special_tokens_map.json": 10,
    "added_tokens.json": 10,
    "conds.pt": 100,
}


@dataclass
class VoiceInventory:
    root: Path
    detected_voices: list[str] = field(default_factory=list)
    missing_voices: list[str] = field(default_factory=list)
    kokoro_paths: list[str] = field(default_factory=list)
    piper_paths: list[str] = field(default_factory=list)
    kokoro_pt_files: list[str] = field(default_factory=list)
    openvoice_code: Path | None = None
    openvoice_converter: Path | None = None
    chatterbox_code: Path | None = None
    chatterbox_nano_models: Path | None = None

    def to_dict(self) -> dict:
        return {
            "source": str(self.root),
            "detected_voices": self.detected_voices,
            "missing_voices": self.missing_voices,
            "kokoro_paths": self.kokoro_paths,
            "piper_paths": self.piper_paths,
            "kokoro_pt_files": self.kokoro_pt_files,
            "openvoice_code": str(self.openvoice_code) if self.openvoice_code else None,
            "openvoice_converter": str(self.openvoice_converter) if self.openvoice_converter else None,
            "chatterbox_code": str(self.chatterbox_code) if self.chatterbox_code else None,
            "chatterbox_nano_models": (
                str(self.chatterbox_nano_models) if self.chatterbox_nano_models else None
            ),
        }


def candidate_voice_roots(explicit: Path | None = None) -> list[Path]:
    """Search common per-user folders, never a machine-wide recursive scan."""
    root = Path.home()
    options = [
        Path(explicit).expanduser() if explicit is not None else None,
        Path(os.environ["TTV_VOICE_SOURCE"]).expanduser()
        if os.environ.get("TTV_VOICE_SOURCE") else None,
        root / "Desktop" / "TextToVoice" / "voices",
        root / "OneDrive" / "Desktop" / "TextToVoice" / "voices",
        root / "Documents" / "TextToVoice" / "voices",
        source_root() / "voices",
    ]
    found: list[Path] = []
    seen: set[str] = set()
    for candidate in options:
        if candidate is None:
            continue
        resolved = candidate.resolve()
        key = os.path.normcase(str(resolved))
        if key not in seen:
            found.append(resolved)
            seen.add(key)
    return found


def choose_voice_source(explicit: Path | None = None) -> Path:
    if explicit is not None:
        candidate = Path(explicit).expanduser().resolve()
        if not candidate.is_dir():
            raise FileNotFoundError(f"Requested voice directory does not exist: {candidate}")
        return candidate
    if os.environ.get("TTV_VOICE_SOURCE"):
        candidate = Path(os.environ["TTV_VOICE_SOURCE"]).expanduser().resolve()
        if not candidate.is_dir():
            raise FileNotFoundError(f"TTV_VOICE_SOURCE does not exist: {candidate}")
        return candidate
    for folder in candidate_voice_roots():
        if folder.is_dir():
            return folder
    # Default to this user's profile; do not create the folder during discovery.
    return candidate_voice_roots()[0]


def _matches(root: Path, name: str):
    if root.is_dir():
        yield from root.rglob(name)


def find_openvoice_code(root: Path) -> Path | None:
    """Returns source root, not the nested openvoice Python package."""
    for api in _matches(root, "api.py"):
        if api.parent.name.lower() == "openvoice":
            package = api.parent
            if (package / "__init__.py").is_file() and (package / "se_extractor.py").is_file():
                return package.parent
    return None


def find_chatterbox_code(root: Path) -> Path | None:
    """Check the actual Nano implementation, not an arbitrary named folder."""
    for module in _matches(root, "tts_turbo.py"):
        if module.parent.name.lower() != "chatterbox":
            continue
        package = module.parent
        if not (package / "__init__.py").is_file():
            continue
        # Typical source checkout: chatterbox-master/src/chatterbox/tts_turbo.py.
        source = package.parent.parent
        if (source / "pyproject.toml").is_file() or (source / "setup.py").is_file():
            return source
    return None


def find_openvoice_converter(root: Path) -> Path | None:
    """Allow only the official converter checkpoint with its matching config."""
    from ttv.core.optional_engines import OPENVOICE_CHECKPOINT_SHA256, _sha256
    for file in _matches(root, "checkpoint.pth"):
        if file.parent.name.lower() != "converter":
            continue
        config = file.with_name("config.json")
        if not config.is_file() or config.stat().st_size < 100:
            continue
        if file.stat().st_size < 100_000_000:
            continue
        if _sha256(file) == OPENVOICE_CHECKPOINT_SHA256:
            return file.parent
    return None


def find_nano_models(root: Path) -> Path | None:
    for file in _matches(root, "t3_nano_v1.safetensors"):
        folder = file.parent
        if all((folder / name).is_file()
               and (folder / name).stat().st_size >= minimum
               for name, minimum in NANO_REQUIRED.items()):
            return folder
    return None


def discover(root: Path) -> VoiceInventory:
    path = Path(root).expanduser().resolve()
    report = VoiceInventory(root=path)
    if not path.is_dir():
        report.missing_voices = [v.key for v in CATALOGUE]
        return report
    rescan_voice_library()
    seen_kokoro = False
    for voice in CATALOGUE:
        if ready(voice, path):
            report.detected_voices.append(voice.key)
            if voice.engine == "Kokoro":
                if not seen_kokoro:
                    report.kokoro_paths = [
                        str(target) for _, target, _ in located_model_files(voice, path)
                    ]
                    seen_kokoro = True
            elif voice.engine == "Piper":
                report.piper_paths.extend(
                    str(target) for _, target, _ in located_model_files(voice, path)
                )
        else:
            report.missing_voices.append(voice.key)
    report.kokoro_pt_files = [
        str(file) for file in path.rglob("*.pt")
        if re.fullmatch(r"[ab][fm]_[a-z0-9_]+", file.stem.lower())
        and file.is_file() and 100 <= file.stat().st_size <= 8 * 1024 * 1024
    ]
    report.openvoice_code = find_openvoice_code(path)
    report.chatterbox_code = find_chatterbox_code(path)
    report.openvoice_converter = find_openvoice_converter(path)
    report.chatterbox_nano_models = find_nano_models(path)
    return report
