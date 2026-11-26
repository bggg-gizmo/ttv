"""Reusable voice model cards for TTV clones and the local training catalogue.

A card is the portable description of one voice: where the audio is, what it
hashes to, how long it is, what transcript and provenance exist, and an honest
statement of what the voice can and cannot be used for.

Nothing here copies or converts audio by default. A card points at the original
recording and records its SHA-256, so the corpus costs kilobytes instead of
gigabytes on a disk that is usually nearly full.

Cards never claim Piper readiness that the corpus cannot support: a Piper voice
is a trained ONNX model, and a single few-second reference clip is not a
training corpus.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "ttv.voicecard/1"
PIPER_SAMPLE_RATE = 22050
PIPER_USEFUL_SECONDS = 1800  # Piper wants a substantial single-speaker corpus.
DURATION_PATTERN = re.compile(r"Duration:\s*(\d+):(\d{2}):(\d{2}\.\d+)")


def default_card_root() -> Path:
    home = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    return home / "BGGremlinGroup" / "TTV" / "voicecards"


def find_ffmpeg() -> Path | None:
    home = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    engines = home / "BGGremlinGroup" / "TTV" / "engines"
    candidates = [engines / "sadtalker" / "tools" / "ffmpeg.exe",
                  engines / "tools" / "ffmpeg.exe",
                  engines / "image-studio" / "ffmpeg.exe"]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    import shutil
    found = shutil.which("ffmpeg")
    return Path(found) if found else None


def _slug(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "-", value).strip("-").lower()
    return cleaned[:60] or "voice"


def _sha256(path: Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def probe_duration(ffmpeg: Path | None, path: Path) -> float | None:
    """Read a container header for the duration; never decodes the whole file."""
    if ffmpeg is None or not Path(ffmpeg).is_file():
        return None
    result = subprocess.run([str(ffmpeg), "-hide_banner", "-i", str(path)],
                            capture_output=True, text=True, errors="replace")
    match = DURATION_PATTERN.search(result.stderr or "")
    if not match:
        return None
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def _training_readiness(duration: float | None, transcript: dict) -> dict:
    """State which engines can use this voice now, and what a fine-tune would still need."""
    seconds = duration or 0
    transcribed = bool(str(transcript.get("text") or "").strip())
    reference_ok = seconds >= 6
    finetune_missing = []
    if seconds < PIPER_USEFUL_SECONDS:
        finetune_missing.append(f"at least {PIPER_USEFUL_SECONDS // 60} minutes of single-speaker audio "
                                f"(this clip is {seconds / 60:.1f} min)")
    if not transcribed:
        finetune_missing.append("a verbatim transcript aligned to the recording")
    return {
        "reference_cloning": {
            "status": "ready" if reference_ok else "needs_longer_recording",
            "engines": ["chatterbox-nano", "openvoice-v2"],
            "minimum_seconds": 6, "recommended_seconds": [6, 20],
            "missing": [] if reference_ok else ["a reference clip of at least 6 seconds"],
        },
        "fine_tuning": {
            "status": "ready" if not finetune_missing else "needs_more_data",
            "engines": ["piper-train", "xtts-v2-finetune", "vits", "any vctk-format trainer"],
            "missing": finetune_missing,
            "expected_layout": "LJSpeech-style wavs + metadata.csv (or VCTK multi-speaker)",
        },
        "note": "Reference clustering needs only a short clip. Fine-tuning any engine needs a corpus; "
                "this card carries the metadata and provenance, not a trained model.",
        "target_sample_rate": PIPER_SAMPLE_RATE,
    }


def build_card(*, name: str, audio: Path | None, engine: str, ffmpeg: Path | None = None,
               transcript: dict | None = None, provenance: dict | None = None,
               base_voice: str = "", extra: dict | None = None) -> dict:
    audio = Path(audio) if audio else None
    duration = probe_duration(ffmpeg, audio) if audio and audio.is_file() else None
    transcript = {"status": "none", "text": "", "coverage": "", "source_url": ""} | (transcript or {})
    card = {
        "schema": SCHEMA,
        "id": uuid.uuid4().hex,
        "name": name,
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "engine": engine,
        "base_voice": base_voice,
        "audio": {"path": str(audio) if audio else "",
                  "exists": bool(audio and audio.is_file()),
                  "bytes": audio.stat().st_size if audio and audio.is_file() else 0,
                  "sha256": _sha256(audio) if audio and audio.is_file() else "",
                  "duration_seconds": round(duration, 3) if duration else None,
                  "format": audio.suffix.lower().lstrip(".") if audio else ""},
        "transcript": transcript,
        "provenance": provenance or {},
        "cloning": {"method": "reference conditioning, no retraining",
                    "minimum_reference_seconds": 6,
                    "recommended_reference_seconds": [6, 20]},
        "training": _training_readiness(duration, transcript),
        "permission": {"declared_by_user": False,
                       "note": "You must confirm you have the right to clone and publish this voice."},
    }
    if extra:
        card["extra"] = extra
    return card


def card_markdown(card: dict) -> str:
    audio, training = card["audio"], card["training"]
    minutes = (audio.get("duration_seconds") or 0) / 60
    lines = [f"# {card['name']}", "",
             f"- Engine: `{card['engine']}`" + (f" (base voice `{card['base_voice']}`)" if card.get("base_voice") else ""),
             f"- Recording: `{audio.get('path') or 'none'}`",
             f"- Length: {minutes:.2f} min" if audio.get("duration_seconds") else "- Length: unknown",
             f"- SHA-256: `{audio.get('sha256') or 'n/a'}`",
             f"- Transcript: {card['transcript'].get('status') or 'none'}"]
    if card["transcript"].get("text"):
        lines.append(f"- Transcript excerpt: {card['transcript']['text'][:280]}")
    provenance = card.get("provenance") or {}
    for key in ("source_page", "source_type", "publication_date", "background_noise_risk", "verification_status"):
        if provenance.get(key):
            lines.append(f"- {key.replace('_', ' ').title()}: {provenance[key]}")
    reference = training["reference_cloning"]
    finetune = training["fine_tuning"]
    lines += ["", f"## Reference cloning: `{reference['status']}`", "",
              f"Works now in: {', '.join(reference['engines'])}."]
    lines += ["", f"## Fine-tuning: `{finetune['status']}`", ""]
    lines += [f"- Missing: {item}" for item in finetune["missing"]] or ["- Nothing missing for a training run."]
    lines += [f"- Accepts: {', '.join(finetune['engines'])}", "",
              f"> {training['note']}", "",
              "## Permission", "", f"> {card['permission']['note']}", ""]
    return "\n".join(lines)


def write_card(card: dict, out_dir: Path) -> tuple[Path, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "card.json"
    staging = json_path.with_name(json_path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        staging.write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        staging.replace(json_path)
    finally:
        staging.unlink(missing_ok=True)
    md_path = out_dir / "card.md"
    md_path.write_text(card_markdown(card), encoding="utf-8")
    return json_path, md_path


def card_from_profile(profile, reference: Path, engine: str, ffmpeg: Path | None = None) -> dict:
    return build_card(name=profile.name, audio=reference, engine=engine, ffmpeg=ffmpeg,
                      base_voice=getattr(profile, "base_voice", ""),
                      transcript={"status": "not_supplied"},
                      provenance={"source_type": "user-supplied reference recording"},
                      extra={"profile_id": profile.id})


def _row_value(row: dict, *names: str) -> str:
    for name in names:
        value = (row.get(name) or "").strip()
        if value:
            return value
    return ""


def _normalise(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def _audio_index(audio_dir: Path) -> dict[str, Path]:
    index = {}
    if not audio_dir.is_dir():
        return index
    for path in audio_dir.iterdir():
        if path.is_file() and path.suffix.lower() in {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".mp4"}:
            index[_normalise(path.stem)] = path
    return index


def _resolve_audio(index: dict[str, Path], file_name: str, speaker: str) -> Path | None:
    """Catalogue filenames drift; match on the recording name first, then on speaker tokens."""
    if file_name:
        exact = index.get(_normalise(Path(file_name).stem))
        if exact:
            return exact
    tokens = [token for token in _normalise(speaker).split() if len(token) > 1]
    if not tokens:
        return None
    matches = [path for stem, path in index.items()
               if all(token in stem for token in tokens)]
    if not matches:
        return None
    return min(matches, key=lambda path: len(path.name))


def cards_from_catalog(catalog_csv: Path, audio_dir: Path, out_root: Path,
                       ffmpeg: Path | None = None, progress=None,
                       cancelled=None) -> list[dict]:
    """One card per speaker row in a TTV training catalogue CSV."""
    catalog_csv, audio_dir, out_root = Path(catalog_csv), Path(audio_dir), Path(out_root)
    rows = list(csv.DictReader(catalog_csv.read_text(encoding="utf-8-sig").splitlines()))
    index = _audio_index(audio_dir)
    written = []
    for row_index, row in enumerate(rows):
        if cancelled and cancelled():
            raise InterruptedError("Voice card export cancelled")
        name = _row_value(row, "speaker", "original_speaker") or "Unknown speaker"
        file_name = _row_value(row, "file_name")
        audio = _resolve_audio(index, file_name, name)
        transcript_text = _row_value(row, "transcript_text")
        card = build_card(
            name=name, audio=audio, engine="catalogue-reference", ffmpeg=ffmpeg,
            transcript={"status": _row_value(row, "transcript_status") or ("verbatim" if transcript_text else "none"),
                        "text": transcript_text,
                        "coverage": _row_value(row, "transcript_coverage"),
                        "source_url": _row_value(row, "transcript_url")},
            provenance={"source_page": _row_value(row, "source_page"),
                        "source_type": _row_value(row, "source_type"),
                        "publication_date": _row_value(row, "publication_date"),
                        "background_noise_risk": _row_value(row, "background_noise_risk"),
                        "verification_status": _row_value(row, "verification_status"),
                        "quality_note": _row_value(row, "quality_note")},
            extra={"record_id": _row_value(row, "record_id"), "volume": _row_value(row, "volume"),
                   "catalog_duration": _row_value(row, "duration")})
        record_id = _row_value(row, "record_id") or f"{row_index:04d}"
        target = out_root / f"{_slug(name)}-{record_id}".rstrip("-")
        write_card(card, target)
        written.append(card)
        if progress:
            progress((row_index + 1) / max(1, len(rows)),
                     f"Voice card {row_index + 1} of {len(rows)}: {name}")
    return written


def cards_from_folder(folder: Path, out_root: Path, ffmpeg: Path | None = None,
                      progress=None, cancelled=None) -> list[dict]:
    """Build cards from a folder: use a catalogue CSV when present, else one card per recording."""
    folder, out_root = Path(folder), Path(out_root)
    if not folder.is_dir():
        raise ValueError("Choose a folder containing recordings")
    csv_files = sorted(folder.glob("*.csv"))
    for candidate in csv_files:
        header = candidate.read_text(encoding="utf-8-sig").splitlines()[:1]
        if header and "speaker" in header[0].lower():
            return cards_from_catalog(candidate, folder, out_root, ffmpeg=ffmpeg,
                                      progress=progress, cancelled=cancelled)
    index = _audio_index(folder)
    written = []
    for position, (stem, path) in enumerate(sorted(index.items())):
        if cancelled and cancelled():
            raise InterruptedError("Voice card export cancelled")
        name = path.stem.replace("_", " ").strip() or "Unknown voice"
        card = build_card(name=name, audio=path, engine="local-reference", ffmpeg=ffmpeg,
                          transcript={"status": "not_supplied"},
                          provenance={"source_type": "local folder"})
        write_card(card, out_root / _slug(name))
        written.append(card)
        if progress:
            progress((position + 1) / max(1, len(index)),
                     f"Voice card {position + 1} of {len(index)}: {name}")
    return written


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Build TTV voice model cards")
    parser.add_argument("--catalog", type=Path, help="Training catalogue CSV (speaker per row)")
    parser.add_argument("--audio", type=Path, help="Folder holding the recordings named in the catalogue")
    parser.add_argument("--out", type=Path, default=default_card_root())
    parser.add_argument("--ffmpeg", type=Path, default=None)
    arguments = parser.parse_args(argv)
    if not arguments.catalog or not arguments.audio:
        parser.error("--catalog and --audio are required")
    cards = cards_from_catalog(arguments.catalog, arguments.audio, arguments.out,
                               ffmpeg=arguments.ffmpeg or find_ffmpeg(),
                               progress=lambda p, m: print(f"{p * 100:5.1f}% {m}"))
    print(f"Wrote {len(cards)} cards to {arguments.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
