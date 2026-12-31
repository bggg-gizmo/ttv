"""Turn long recordings into a training-ready single-speaker dataset.

What this does, on CPU, in minutes:
  * splits recordings into speech segments (silence-aware, with a length window)
  * resamples everything to 22.05 kHz mono WAV, the format trainer scripts expect
  * writes an LJSpeech-style ``metadata.csv`` (``file|text|speaker``)
  * transcribes segments when a local Whisper is installed, and leaves the text
    column empty when it is not — never invents words
  * reports per-speaker minutes, segment count and whether the corpus is big
    enough to fine-tune

What this deliberately does not do: claim to train a voice. Fine-tuning Piper
runs in hours on a CPU this size, and XTTS-V2 fine-tuning realistically wants a
GPU. The report tells you the truth about that; reference cloning (Chatterbox /
OpenVoice) is the path that works on this machine today.
"""
from __future__ import annotations

import csv
import json
import os
import re
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path

AUDIO_SUFFIXES = frozenset({".wav", ".mp3", ".flac", ".ogg", ".m4a", ".mp4"})
TARGET_RATE = 22050
MIN_SEGMENT = 2.0
MAX_SEGMENT = 15.0
TRAINABLE_MINUTES = 30.0
RECOMMENDED_MINUTES = 60.0
SILENCE_PATTERN = re.compile(r"silence_(start|end):\s*(-?[\d.]+)")


@dataclass(frozen=True)
class Segment:
    path: Path
    start: float
    end: float

    @property
    def seconds(self) -> float:
        return round(self.end - self.start, 3)


def find_ffmpeg() -> Path | None:
    from ttv.voice.voice_cards import find_ffmpeg as locate
    return locate()


def probe_duration(ffmpeg: Path | None, path: Path) -> float | None:
    from ttv.voice.voice_cards import probe_duration as probe
    return probe(ffmpeg, path)


def wav_seconds(path: Path) -> float | None:
    try:
        with wave.open(str(path), "rb") as handle:
            return round(handle.getnframes() / float(handle.getframerate()), 3)
    except Exception:
        return None


def _silences(ffmpeg: Path, path: Path, threshold_db: int = -35, min_silence: float = 0.45) -> list[float]:
    """Timestamps where speech likely stops, used as cut points."""
    result = subprocess.run(
        [str(ffmpeg), "-hide_banner", "-i", str(path), "-af",
         f"silencedetect=noise={threshold_db}dB:d={min_silence}", "-f", "null", "-"],
        capture_output=True, text=True, errors="replace")
    cuts = [float(value) for kind, value in SILENCE_PATTERN.findall(result.stderr or "")
            if kind == "start" and float(value) >= 0]
    return sorted(cuts)


def _cut(ffmpeg: Path, source: Path, start: float, end: float, destination: Path) -> bool:
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = [str(ffmpeg), "-y", "-loglevel", "error", "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
               "-i", str(source), "-ac", "1", "-ar", str(TARGET_RATE), "-c:a", "pcm_s16le",
               str(destination)]
    return subprocess.run(command, capture_output=True).returncode == 0


def split_recording(ffmpeg: Path, source: Path, out_dir: Path, speaker: str,
                    min_seconds: float = MIN_SEGMENT, max_seconds: float = MAX_SEGMENT,
                    cancelled=None, start_index: int = 0) -> list[Segment]:
    """Cut one recording into bounded speech segments at silence boundaries."""
    duration = probe_duration(ffmpeg, source) or 0.0
    if duration <= 0:
        return []
    cuts = [0.0] + [cut for cut in _silences(ffmpeg, source) if _safe_gap(cut, duration)] + [duration]
    segments: list[Segment] = []
    slug = re.sub(r"[^A-Za-z0-9]+", "_", speaker).strip("_") or "speaker"
    index = start_index
    for position in range(len(cuts) - 1):
        if cancelled and cancelled():
            raise InterruptedError("Dataset preparation cancelled")
        start, end = cuts[position], cuts[position + 1]
        while end - start > max_seconds:  # keep long uninterrupted speech
            chunk_end = start + max_seconds
            made = _emit(ffmpeg, source, start, chunk_end, out_dir, slug, index)
            if made:
                segments.extend(made)
                index += 1
            start = chunk_end
        if end - start >= min_seconds:
            made = _emit(ffmpeg, source, start, end, out_dir, slug, index)
            if made:
                segments.extend(made)
                index += 1
    return segments


def _safe_gap(cut: float, duration: float) -> bool:
    return 0.0 < cut < duration - 0.1


def _emit(ffmpeg: Path, source: Path, start: float, end: float, out_dir: Path,
          slug: str, index: int) -> list[Segment]:
    target = out_dir / f"{slug}_{index:04d}.wav"
    if not _cut(ffmpeg, source, start, end, target):
        return []
    measured = wav_seconds(target)
    if measured is None or measured < MIN_SEGMENT:
        target.unlink(missing_ok=True)
        return []
    return [Segment(target, start, start + measured)]


def transcribe(segments: list[Segment], model_size: str = "small.en", progress=None) -> dict:
    """Transcribe with a locally installed faster-whisper; empty when unavailable."""
    try:
        from faster_whisper import WhisperModel
    except Exception:
        return {"available": False,
                "reason": "faster-whisper is not installed in this environment"}
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    texts: dict[Path, str] = {}
    for position, segment in enumerate(segments):
        pieces, _info = model.transcribe(str(segment.path), language="en", vad_filter=True)
        text = " ".join(piece.text.strip() for piece in pieces).strip()
        texts[segment.path] = text
        if progress:
            progress((position + 1) / max(1, len(segments)), f"Transcribed {position + 1} of {len(segments)}")
    return {"available": True, "model": model_size, "texts": texts}


def prepare_dataset(folder: Path, out_dir: Path, *, speaker: str = "", ffmpeg: Path | None = None,
                    transcribe_with: str | None = None, progress=None, cancelled=None) -> dict:
    """Split every recording in `folder` into one speaker's training corpus."""
    folder, out_dir = Path(folder), Path(out_dir)
    if not folder.is_dir():
        raise ValueError("Choose a folder containing recordings")
    ffmpeg = ffmpeg or find_ffmpeg()
    if not ffmpeg or not Path(ffmpeg).is_file():
        raise RuntimeError("FFmpeg was not found; the avatar engine bundles one, or install it on PATH")
    speaker = speaker.strip() or folder.name
    audio_dir = out_dir / "wavs"
    audio_dir.mkdir(parents=True, exist_ok=True)
    sources = sorted(path for path in folder.iterdir()
                     if path.is_file() and path.suffix.lower() in AUDIO_SUFFIXES)
    if not sources:
        raise ValueError("No recordings found in that folder")
    segments: list[Segment] = []
    for position, source in enumerate(sources):
        if cancelled and cancelled():
            raise InterruptedError("Dataset preparation cancelled")
        if progress:
            progress((position / len(sources)) * .9, f"Splitting {position + 1} of {len(sources)}: {source.name}")
        segments.extend(split_recording(ffmpeg, source, audio_dir, speaker,
                                        cancelled=cancelled, start_index=len(segments)))
    texts: dict[Path, str] = {}
    transcribed = {"available": False, "reason": "not requested"}
    if transcribe_with:
        transcribed = transcribe(segments, transcribe_with,
                                 progress=lambda p, m: progress(.9 + p * .1, m) if progress else None)
        texts = transcribed.get("texts", {})
    metadata = out_dir / "metadata.csv"
    with metadata.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="|")
        for segment in segments:
            writer.writerow([segment.path.stem, texts.get(segment.path, ""), speaker])
    total = sum(segment.seconds for segment in segments)
    report = {
        "speaker": speaker,
        "folder": str(folder),
        "out_dir": str(out_dir),
        "segments": len(segments),
        "minutes": round(total / 60, 2),
        "transcribed_segments": sum(1 for text in texts.values() if text),
        "transcription": transcribed if isinstance(transcribed, dict) else {"available": True},
        "trainable": total >= TRAINABLE_MINUTES * 60,
        "recommended": total >= RECOMMENDED_MINUTES * 60,
        "advice": _advice(total, sum(1 for text in texts.values() if text), len(segments)),
    }
    (out_dir / "dataset-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if progress:
        progress(1.0, f"{len(segments)} segments · {report['minutes']} minutes")
    return report


def _advice(seconds: float, transcripts: int, segments: int) -> str:
    minutes = seconds / 60
    if minutes < TRAINABLE_MINUTES:
        return (f"{minutes:.1f} min of audio: reference cloning works now, fine-tuning does not. "
                f"Piper wants about {TRAINABLE_MINUTES:.0f} min minimum, {RECOMMENDED_MINUTES:.0f} min for a "
                f"clean result — add more recordings by the same speaker.")
    if transcripts < segments:
        return (f"{minutes:.1f} min is enough audio, but only {transcripts} of {segments} segments are "
                f"transcribed. Fine-tuning needs a verbatim transcript per segment; run with "
                f"--transcribe small.en or supply transcripts.")
    return (f"{minutes:.1f} min with full transcripts. A Piper fine-tune is feasible, though it will run "
            f"for hours on this CPU and may need a GPU for XTTS-V2.")


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Prepare a TTV voice training dataset")
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--speaker", default="")
    parser.add_argument("--transcribe", default="", help="Whisper model size, e.g. small.en")
    arguments = parser.parse_args(argv)
    report = prepare_dataset(arguments.folder, arguments.out, speaker=arguments.speaker,
                             transcribe_with=arguments.transcribe or None,
                             progress=lambda p, m: print(f"{p * 100:5.1f}% {m}"))
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
