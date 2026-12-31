"""Bulk import of a folder of reference recordings into the TTV voice library.

The point is to stop hunting folders: every recording in a chosen folder becomes
a named, reusable voice profile in Character Actor Studio, using the same
validated path as the GUI's single-voice import (a short mono WAV excerpt is
copied into the app library; the original recording is never modified).

Names come from a TTV training catalogue when one is present, otherwise from the
filename. Existing profiles are skipped, never overwritten.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

AUDIO_SUFFIXES = frozenset({".wav", ".mp3", ".flac", ".ogg", ".m4a", ".mp4"})
DEFAULT_EXCERPT_SECONDS = 18.0
_SUFFIX_PATTERN = re.compile(r"\.(wav|mp3|flac|ogg|m4a|mp4)$", re.IGNORECASE)


def _normalise(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def _clean_name(value: str) -> str:
    """Profile names allow 1–64 characters, no colons or control characters."""
    name = _SUFFIX_PATTERN.sub("", value)
    name = re.sub(r"[:_]+", " ", name).strip()
    name = re.sub(r"\s+", " ", name)
    return name[:64].strip() or "Unnamed voice"


def names_from_catalog(catalog_csv: Path) -> tuple[dict[str, str], list[str]]:
    """Return (normalised stem -> speaker, every speaker name in the catalogue)."""
    mapping: dict[str, str] = {}
    speakers: dict[str, None] = {}
    path = Path(catalog_csv)
    if not path.is_file():
        return mapping, []
    for row in csv.DictReader(path.read_text(encoding="utf-8-sig").splitlines()):
        speaker = (row.get("speaker") or row.get("original_speaker") or "").strip()
        if not speaker:
            continue
        speakers.setdefault(speaker, None)
        for column in ("file_name", "recording_title"):
            value = (row.get(column) or "").strip()
            if value:
                mapping.setdefault(_normalise(_SUFFIX_PATTERN.sub("", Path(value).stem)), speaker)
    return mapping, list(speakers)


def _speaker_for(stem: str, speakers: list[str]) -> str | None:
    """Catalogue filenames drift from what is on disk; match on speaker tokens."""
    tokens = [token for token in _normalise(stem).split() if len(token) > 1]
    if not tokens:
        return None
    best = None
    for speaker in speakers:
        parts = [part for part in _normalise(speaker).split() if len(part) > 1]
        if parts and all(part in tokens for part in parts):
            if best is None or len(parts) > len([p for p in _normalise(best).split() if len(p) > 1]):
                best = speaker
    return best


def _discover(folder: Path) -> list[Path]:
    return sorted(path for path in folder.iterdir()
                  if path.is_file() and path.suffix.lower() in AUDIO_SUFFIXES)


def import_folder(library, folder: Path, *, engine: str = "chatterbox", base_voice: str = "bf_emma",
                  excerpt_seconds: float = DEFAULT_EXCERPT_SECONDS, catalog_csv: Path | None = None,
                  progress=None, cancelled=None) -> dict:
    """Import every recording in `folder` as a voice profile. Returns a report."""
    from ttv.voice.character_studio import ActorLibrary

    if not isinstance(library, ActorLibrary):
        raise ValueError("A loaded voice library is required")
    folder = Path(folder)
    if not folder.is_dir():
        raise ValueError("Choose a folder containing reference recordings")
    files = _discover(folder)
    if not files:
        raise ValueError("No WAV, MP3, FLAC, OGG, M4A or MP4 recordings found in that folder")
    names, speakers = names_from_catalog(catalog_csv) if catalog_csv else ({}, [])
    existing = {profile.name.casefold() for profile in library.profiles}
    report = {"imported": [], "skipped": [], "failed": []}
    notify = progress or (lambda _f, _m: None)
    stop = cancelled or (lambda: False)
    for position, recording in enumerate(files):
        if stop():
            raise InterruptedError("Voice folder import cancelled")
        fraction = position / len(files)
        stem = _SUFFIX_PATTERN.sub("", recording.stem)
        name = (names.get(_normalise(stem)) or _speaker_for(stem, speakers)
                or stem.replace("_", " "))
        name = _clean_name(name)
        if name.casefold() in existing:
            report["skipped"].append((str(recording), "a profile with this name already exists"))
            continue
        notify(fraction, f"Importing {position + 1} of {len(files)}: {name}")
        try:
            profile = library.add_profile(
                name, recording, engine, base_voice,
                progress=lambda p, m, f=fraction, total=len(files): notify(
                    (f + p / total) if total else 0.0, m),
                cancelled=stop, start_seconds=0, duration_seconds=excerpt_seconds)
        except InterruptedError:
            raise
        except Exception as error:  # one bad file must not stop the batch
            report["failed"].append((str(recording), str(error)))
            continue
        existing.add(profile.name.casefold())
        report["imported"].append((profile.name, str(recording)))
    notify(1.0, f"Imported {len(report['imported'])} voice profiles")
    return report


def main(argv: list[str] | None = None) -> int:
    import argparse
    from ttv.voice.character_studio import ActorLibrary

    parser = argparse.ArgumentParser(description="Import a folder of voices into TTV")
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, default=None)
    parser.add_argument("--engine", default="chatterbox", choices=("chatterbox", "openvoice"))
    parser.add_argument("--base-voice", default="bf_emma")
    parser.add_argument("--seconds", type=float, default=DEFAULT_EXCERPT_SECONDS)
    arguments = parser.parse_args(argv)
    library = ActorLibrary()
    report = import_folder(library, arguments.folder, engine=arguments.engine,
                           base_voice=arguments.base_voice, excerpt_seconds=arguments.seconds,
                           catalog_csv=arguments.catalog,
                           progress=lambda p, m: print(f"{p * 100:5.1f}% {m}"))
    print(f"\nimported {len(report['imported'])} | skipped {len(report['skipped'])} "
          f"| failed {len(report['failed'])}")
    for name, reason in report["skipped"][:10]:
        print(f"  skip {Path(name).name}: {reason}")
    for name, error in report["failed"][:10]:
        print(f"  fail {Path(name).name}: {error}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
