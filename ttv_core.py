"""CPU-only voice catalogue, downloads, synthesis and export for BG Gremlin TTV."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.request
import wave
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable

Progress = Callable[[float, str], None]
KOKORO_RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1"
PIPER_RELEASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB"

@dataclass(frozen=True)
class Voice:
    key: str
    name: str
    engine: str
    accent: str
    relative: str = ""
    description: str = ""

KOKORO_VOICES = [
    Voice("bf_emma", "Emma", "Kokoro", "British English", description="Female · British"),
    Voice("bf_isabella", "Isabella", "Kokoro", "British English", description="Female · British"),
    Voice("bf_alice", "Alice", "Kokoro", "British English", description="Female · British"),
    Voice("bf_lily", "Lily", "Kokoro", "British English", description="Female · British"),
    Voice("af_heart", "Heart", "Kokoro", "American English", description="Female · American"),
    Voice("af_bella", "Bella", "Kokoro", "American English", description="Female · American"),
    Voice("af_nicole", "Nicole", "Kokoro", "American English", description="Female · American"),
    Voice("af_sarah", "Sarah", "Kokoro", "American English", description="Female · American"),
    Voice("af_sky", "Sky", "Kokoro", "American English", description="Female · American"),
    Voice("af_nova", "Nova", "Kokoro", "American English", description="Female · American"),
    Voice("af_jessica", "Jessica", "Kokoro", "American English", description="Female · American"),
    Voice("af_river", "River", "Kokoro", "American English", description="Female · American"),
    Voice("af_alloy", "Alloy", "Kokoro", "American English", description="Female · American"),
    Voice("af_aoede", "Aoede", "Kokoro", "American English", description="Female · American"),
    Voice("af_kore", "Kore", "Kokoro", "American English", description="Female · American"),
]
PIPER_VOICES = [
    Voice("piper_cori_high", "Cori · High", "Piper", "British English", "cori/high/en_GB-cori-high", "Female · high quality"),
    Voice("piper_cori_medium", "Cori · Medium", "Piper", "British English", "cori/medium/en_GB-cori-medium", "Female · medium quality"),
    Voice("piper_alba", "Alba", "Piper", "British English", "alba/medium/en_GB-alba-medium", "Female · medium quality"),
    Voice("piper_jenny", "Jenny Dioco", "Piper", "British English", "jenny_dioco/medium/en_GB-jenny_dioco-medium", "Female · medium quality"),
    Voice("piper_southern", "Southern English Female", "Piper", "British English", "southern_english_female/low/en_GB-southern_english_female-low", "Female · low quality"),
    Voice("piper_vctk", "VCTK · multi-speaker", "Piper", "British English", "vctk/medium/en_GB-vctk-medium", "109-speaker collection · mixed genders"),
]
CATALOGUE = KOKORO_VOICES + PIPER_VOICES
# The entire Kokoro English v1.0 voice bank is stored in one shared voices-v1.0.bin.
KOKORO_VOICES.extend([
    Voice("am_adam", "Adam", "Kokoro", "American English", description="Male · American"),
    Voice("am_echo", "Echo", "Kokoro", "American English", description="Male · American"),
    Voice("am_eric", "Eric", "Kokoro", "American English", description="Male · American"),
    Voice("am_fenrir", "Fenrir", "Kokoro", "American English", description="Male · American"),
    Voice("am_liam", "Liam", "Kokoro", "American English", description="Male · American"),
    Voice("am_michael", "Michael", "Kokoro", "American English", description="Male · American"),
    Voice("am_onyx", "Onyx", "Kokoro", "American English", description="Male · American"),
    Voice("am_puck", "Puck", "Kokoro", "American English", description="Male · American"),
    Voice("am_santa", "Santa", "Kokoro", "American English", description="Male · American"),
    Voice("bm_daniel", "Daniel", "Kokoro", "British English", description="Male · British"),
    Voice("bm_fable", "Fable", "Kokoro", "British English", description="Male · British"),
    Voice("bm_george", "George", "Kokoro", "British English", description="Male · British"),
    Voice("bm_lewis", "Lewis", "Kokoro", "British English", description="Male · British"),
])
CATALOGUE = KOKORO_VOICES + PIPER_VOICES
VOICE_BY_KEY = {voice.key: voice for voice in CATALOGUE}

def default_voice_directory() -> Path:
    """Detect the current Windows user's voice folder without hardcoded accounts."""
    if os.environ.get("TTV_VOICE_SOURCE"):
        return Path(os.environ["TTV_VOICE_SOURCE"]).expanduser()
    root = Path.home()
    normal = root / "Desktop" / "TextToVoice" / "voices"
    for candidate in (
        normal,
        root / "OneDrive" / "Desktop" / "TextToVoice" / "voices",
        root / "Documents" / "TextToVoice" / "voices",
        Path(__file__).resolve().parent / "voices",
    ):
        if candidate.is_dir():
            return candidate
    return normal

def bundled_voice_directory() -> Path:
    """Path to models embedded inside the single-file Windows executable."""
    frozen_root = getattr(__import__("sys"), "_MEIPASS", None)
    if frozen_root:
        return Path(frozen_root) / "voices"
    return Path(__file__).resolve().parent / "bundle" / "voices"


def imported_style_root() -> Path:
    root = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    return root / "BGGremlinGroup" / "TTV" / "styles"


def bundled_style_root() -> Path:
    root = Path(getattr(__import__("sys"), "_MEIPASS", Path(__file__).resolve().parent))
    return root / "offline" / "kokoro_styles"


def imported_style_path(voice: Voice) -> Path:
    name = voice.key.removeprefix("pt_")
    if voice.engine != "Kokoro PT" or not re.fullmatch(r"[ab][fm]_[a-z0-9_]+", name):
        raise ValueError("Invalid imported Kokoro voice identifier")
    # Manually imported styles override a baked-in style with the same name.
    external = imported_style_root() / f"{name}.npy"
    return external if external.is_file() else bundled_style_root() / f"{name}.npy"


def imported_voice_catalogue() -> list[Voice]:
    styles: dict[str, Path] = {}
    for directory in (bundled_style_root(), imported_style_root()):
        if directory.is_dir():
            for style in directory.glob("*.npy"):
                if re.fullmatch(r"[ab][fm]_[a-z0-9_]+", style.stem):
                    styles[style.stem] = style
    voices = []
    for name in sorted(styles):
        accent = "British English" if name[0] == "b" else "American English"
        voices.append(Voice("pt_" + name, f"{name[3:].replace('_', ' ').title()} · PT",
                            "Kokoro PT", accent,
                            description="Embedded/imported Kokoro style · offline"))
    return voices


def settings_file() -> Path:
    root = Path(os.environ.get("APPDATA") or (Path.home() / ".config"))
    return root / "BGGremlinGroup" / "TTV" / "settings.json"

def read_settings() -> dict:
    defaults = {
        "voice_dir": str(default_voice_directory()),
        "voice": "bf_emma",
        "speed": 1.0,
        "format": "mp3",
        "last_export_dir": str(Path.home() / "Documents"),
        "output_root": "",
    }
    try:
        data = json.loads(settings_file().read_text(encoding="utf-8"))
        if isinstance(data, dict):
            # Keep every key the program wrote, not only the ones known here. The
            # old whitelist silently discarded image drafts, look selection and the
            # setup flag, so they never survived a restart.
            defaults.update(data)
    except (OSError, json.JSONDecodeError, ValueError):
        pass
    return defaults

def save_settings(data: dict) -> None:
    """Write settings, merging with what is on disk.

    Writing the caller's dictionary whole loses anything another part of the
    program changed since it was read - which is how a configured output folder got
    wiped back to empty by a window that had been open across the change.
    """
    location = settings_file()
    location.parent.mkdir(parents=True, exist_ok=True)
    merged: dict = {}
    try:
        existing = json.loads(location.read_text(encoding="utf-8"))
        if isinstance(existing, dict):
            merged.update(existing)
    except (OSError, json.JSONDecodeError, ValueError):
        pass
    merged.update({k: v for k, v in data.items() if v != "" or k not in merged})
    temp = location.with_suffix(".tmp")
    temp.write_text(json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(location)

def model_files(voice: Voice, voice_dir: Path) -> list[tuple[str, Path, int]]:
    root = Path(voice_dir)
    if voice.engine in ("Kokoro", "Kokoro PT"):
        return [
            (f"{KOKORO_RELEASE}/kokoro-v1.0.int8.onnx", root / "kokoro" / "kokoro-v1.0.int8.onnx", 10_000_000),
            (f"{KOKORO_RELEASE}/voices-v1.0.bin", root / "kokoro" / "voices-v1.0.bin", 1_000_000),
        ]
    url = f"{PIPER_RELEASE}/{voice.relative}"
    filename = voice.relative.split("/")[-1]
    directory = root / "piper" / filename
    return [
        (f"{url}.onnx", directory / f"{filename}.onnx", 1_000_000),
        (f"{url}.onnx.json", directory / f"{filename}.onnx.json", 100),
    ]

@lru_cache(maxsize=8)
def _available_files(root: str) -> dict[str, tuple[Path, ...]]:
    by_name: dict[str, list[Path]] = {}
    if Path(root).is_dir():
        for directory, _, filenames in os.walk(root):
            for filename in filenames:
                if filename.endswith((".onnx", ".onnx.json", ".bin")):
                    by_name.setdefault(filename.lower(), []).append(Path(directory) / filename)
    return {key: tuple(value) for key, value in by_name.items()}


def rescan_voice_library() -> None:
    """Refresh index when the user adds, moves or removes model files."""
    _available_files.cache_clear()


def located_model_files(voice: Voice, voice_dir: Path) -> list[tuple[str, Path, int]]:
    """Use existing files in the user's current layout, without moving anything.

    The normal app-managed layout is the fallback for new downloads. Piper voice
    pairs are detected by their precise filenames, so unrelated models are not
    accidentally loaded. Kokoro supports regular, FP16 and INT8 v1.0 models.
    """
    expected = model_files(voice, voice_dir)
    if all(path.is_file() and path.stat().st_size >= minimum
           for _, path, minimum in expected):
        return expected

    root = Path(voice_dir)
    roots = [root]
    bundled = bundled_voice_directory()
    if bundled.resolve() != root.resolve():
        roots.append(bundled)
    inventory: dict[str, tuple[Path, ...]] = {}
    for source in roots:
        if source.is_dir():
            for name, locations in _available_files(str(source.resolve())).items():
                inventory[name] = inventory.get(name, ()) + locations
    if not inventory:
        return expected

    def find_valid(names: tuple[str, ...], minimum: int) -> Path | None:
        for name in names:
            for candidate in inventory.get(name.lower(), ()):
                if candidate.is_file() and candidate.stat().st_size >= minimum:
                    return candidate
        return None

    if voice.engine in ("Kokoro", "Kokoro PT"):
        model = find_valid(("kokoro-v1.0.int8.onnx", "kokoro-v1.0.fp16.onnx",
                            "kokoro-v1.0.onnx"), 10_000_000)
        vectors = find_valid(("voices-v1.0.bin",), 1_000_000)
        if model is not None and vectors is not None:
            return [(expected[0][0], model, expected[0][2]),
                    (expected[1][0], vectors, expected[1][2])]
    else:
        filename = voice.relative.split("/")[-1]
        model = find_valid((f"{filename}.onnx",), 1_000_000)
        config = find_valid((f"{filename}.onnx.json",), 100)
        if model and config and model.parent == config.parent:
            return [(expected[0][0], model, expected[0][2]),
                    (expected[1][0], config, expected[1][2])]
    return expected


def ready(voice: Voice, voice_dir: Path) -> bool:
    if voice.engine == "Kokoro PT" and not imported_style_path(voice).is_file():
        return False
    return all(path.is_file() and path.stat().st_size >= minimum
               for _, path, minimum in located_model_files(voice, voice_dir))

def install_voice(voice: Voice, voice_dir: Path, progress: Progress, cancelled: Callable[[], bool]) -> None:
    if ready(voice, voice_dir):
        progress(1.0, "Voice files already found in your library")
        return
    files = model_files(voice, voice_dir)
    for index, (url, path, minimum) in enumerate(files):
        if cancelled():
            raise InterruptedError("Download cancelled")
        if path.is_file() and path.stat().st_size >= minimum:
            progress((index + 1) / len(files), f"Already installed: {path.name}")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_name(path.name + ".download")
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "BGGremlinTTV/1.0"})
            with urllib.request.urlopen(request, timeout=45) as response, part.open("wb") as output:
                content_type = response.headers.get("Content-Type", "").lower()
                if "text/html" in content_type:
                    raise RuntimeError(f"Download returned HTML instead of {path.name}")
                expected = int(response.headers.get("Content-Length") or 0)
                received = 0
                while True:
                    if cancelled():
                        raise InterruptedError("Download cancelled")
                    block = response.read(256 * 1024)
                    if not block:
                        break
                    output.write(block)
                    received += len(block)
                    portion = (received / expected) if expected else 0.0
                    progress(min(0.99, (index + min(0.99, portion)) / len(files)),
                             f"Downloading {path.name} · {received / 1048576:.1f} MB")
                if expected and received != expected:
                    raise RuntimeError(f"Incomplete download: {path.name}")
            if part.stat().st_size < minimum:
                raise RuntimeError(f"Downloaded file is unexpectedly small: {path.name}")
            if path.name.endswith(".json"):
                with part.open(encoding="utf-8") as f:
                    config = json.load(f)
                if not isinstance(config, dict) or "audio" not in config:
                    raise RuntimeError(f"Invalid Piper configuration: {path.name}")
            part.replace(path)
            rescan_voice_library()
            progress((index + 1) / len(files), f"Installed {path.name}")
        finally:
            part.unlink(missing_ok=True)

def speaker_options(voice: Voice, voice_dir: Path) -> list[tuple[str, int | None]]:
    if voice.engine != "Piper" or not ready(voice, voice_dir):
        return [("Default speaker", None)]
    config_path = located_model_files(voice, voice_dir)[1][1]
    try:
        obj = json.loads(config_path.read_text(encoding="utf-8"))
        speakers = obj.get("speaker_id_map", {})
        if isinstance(speakers, dict) and speakers:
            return sorted(((str(name), int(number)) for name, number in speakers.items()),
                          key=lambda entry: entry[0].lower())
    except (OSError, ValueError, TypeError):
        pass
    return [("Default speaker", None)]

def split_text(text: str, max_chars: int = 260) -> list[str]:
    """Split long narrations without truncating words or punctuation."""
    words = re.findall(r"\S+", text)
    chunks: list[str] = []
    current = ""
    for word in words:
        if len(word) > max_chars:
            if current:
                chunks.append(current)
                current = ""
            for start in range(0, len(word), max_chars):
                chunks.append(word[start:start + max_chars])
            continue
        if current and len(current) + len(word) + 1 > max_chars:
            chunks.append(current)
            current = ""
        current = f"{current} {word}".strip()
    if current:
        chunks.append(current)
    return chunks

from render_guard import serialized

@serialized
def synthesize(voice: Voice, voice_dir: Path, text: str, speed: float,
               wav_path: Path, speaker_id: int | None, progress: Progress,
               cancelled: Callable[[], bool]) -> None:
    if not text.strip():
        raise ValueError("Enter some narration text first.")
    if not ready(voice, voice_dir):
        raise FileNotFoundError(f"Voice files missing for {voice.name}")
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    located = located_model_files(voice, voice_dir)
    model = located[0][1]
    if voice.engine in ("Kokoro", "Kokoro PT"):
        import numpy as np
        import soundfile as sf
        from kokoro_onnx import Kokoro
        progress(0.05, f"Loading Kokoro · {voice.name}")
        synthesizer = Kokoro(str(model), str(located[1][1]))
        chunks = split_text(text)
        style = voice.key
        accent_id = voice.key
        if voice.engine == "Kokoro PT":
            accent_id = voice.key.removeprefix("pt_")
            style = np.load(imported_style_path(voice), allow_pickle=False)
            if (style.ndim != 3 or style.shape[1:] != (1, 256)
                    or not 128 <= style.shape[0] <= 1024):
                raise ValueError("Imported Kokoro style has invalid dimensions")
        language = "en-gb" if accent_id.startswith(("bf_", "bm_")) else "en-us"
        rate = 24000
        with sf.SoundFile(str(wav_path), "w", samplerate=rate, channels=1,
                          subtype="PCM_16") as recording:
            for index, chunk in enumerate(chunks):
                if cancelled():
                    raise InterruptedError("Generation cancelled")
                samples, actual_rate = synthesizer.create(chunk, voice=style,
                                                   speed=float(speed), lang=language)
                if actual_rate != rate:
                    raise RuntimeError("Speech engine changed its sample rate")
                recording.write(np.asarray(samples, dtype=np.float32))
                if index < len(chunks) - 1:
                    recording.write(np.zeros(int(rate * 0.12), dtype=np.float32))
                recording.flush()
                progress(0.1 + 0.85 * (index + 1) / len(chunks),
                         f"Narrating segment {index + 1} of {len(chunks)}")
    else:
        from piper import PiperVoice, SynthesisConfig
        progress(0.08, f"Loading Piper · {voice.name}")
        synthesizer = PiperVoice.load(str(model), use_cuda=False)
        kwargs = {"length_scale": 1.0 / float(speed)}
        if speaker_id is not None:
            kwargs["speaker_id"] = speaker_id
        options = SynthesisConfig(**kwargs)
        if cancelled():
            raise InterruptedError("Generation cancelled")
        with wave.open(str(wav_path), "wb") as wav:
            synthesizer.synthesize_wav(text, wav, syn_config=options)
        progress(0.96, "Finalising narration")
    if not wav_path.is_file() or wav_path.stat().st_size <= 44:
        raise RuntimeError("Speech engine did not generate usable audio.")
    progress(1.0, "Narration ready")

def export_audio(wav_path: Path, output: Path) -> None:
    """Export without needing system PATH, codecs, or a separately installed FFmpeg."""
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.suffix.lower() == ".wav":
        if wav_path.resolve() != output.resolve():
            shutil.copyfile(wav_path, output)
        return
    if output.suffix.lower() != ".mp3":
        raise ValueError("Supported output formats: WAV and MP3")
    import imageio_ffmpeg
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    temp = output.with_name(output.stem + ".partial.mp3")
    try:
        subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin",
                        "-y", "-i", str(wav_path), "-codec:a", "libmp3lame",
                        "-qscale:a", "2", "-f", "mp3", str(temp)],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       timeout=1800, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if not temp.is_file() or temp.stat().st_size == 0:
            raise RuntimeError("FFmpeg did not create an MP3 file.")
        os.replace(temp, output)
    except subprocess.CalledProcessError as error:
        raise RuntimeError(error.stderr.decode("utf-8", "replace").strip() or "MP3 encoding failed") from error
    finally:
        temp.unlink(missing_ok=True)

def new_preview_path() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / "BGGremlinGroup" / "TTV" / "cache"
    base.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix="narration_", suffix=".wav", dir=base)
    os.close(fd)
    return Path(name)
