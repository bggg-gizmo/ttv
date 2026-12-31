"""Persistent offline voice profiles, character casts and CPU dialogue rendering.

No model or voice references are uploaded. Files in the user's original recording
folder are read-only; imported reference clips are copied to app-local storage.
This module does not start installers, run network requests or load models on import.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import uuid
import wave
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

AUDIO_EXTENSIONS = frozenset({".wav", ".mp3", ".flac", ".ogg", ".m4a", ".mp4"})
CLONING_ENGINES = frozenset({"chatterbox", "openvoice"})
SCHEMA = 1
SAMPLE_RATE = 24_000
PAUSE_FRAMES = 4_320  # 180 ms between character lines.
Progress = Callable[[float, str], None]
Cancelled = Callable[[], bool]


def default_actor_root() -> Path:
    home = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    return home / "BGGremlinGroup" / "TTV" / "actors"


def _identifier(value: str) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{32}", value) is None:
        raise ValueError("Invalid actor/profile/project identifier")
    return value


def _display_name(value: str, kind: str) -> str:
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 64:
        raise ValueError(f"{kind} name must contain 1–64 characters")
    name = value.strip()
    if any(ord(c) < 32 for c in name) or ":" in name:
        raise ValueError(f"{kind} name cannot contain colons or control characters")
    return name


def _atomic_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    staging = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        staging.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)


@dataclass(frozen=True)
class VoiceProfile:
    id: str
    name: str
    engine: str
    reference_file: str
    base_voice: str = "bf_emma"


@dataclass(frozen=True)
class Character:
    id: str
    name: str
    source_type: str
    source_id: str
    speed: float = 1.0
    speaker_id: int | None = None


@dataclass(frozen=True)
class DialogueCue:
    character: Character
    text: str
    source_line: int


@dataclass(frozen=True)
class Project:
    id: str
    name: str
    script: str


@dataclass(frozen=True)
class RenderResult:
    directory: Path
    master_wav: Path
    master_mp3: Path
    subtitles: Path
    manifest: Path


class ActorLibrary:
    """Versioned, non-destructive index backed by local JSON and reference audio."""

    def __init__(self, root: Path | None = None):
        self.root = Path(root) if root is not None else default_actor_root()
        self.references = self.root / "references"
        self.projects = self.root / "projects"
        self.index = self.root / "library.json"
        self._data: dict = {"version": SCHEMA, "profiles": [], "characters": []}
        if self.index.exists():
            parsed = json.loads(self.index.read_text(encoding="utf-8"))
            if (not isinstance(parsed, dict) or parsed.get("version") != SCHEMA
                    or not isinstance(parsed.get("profiles"), list)
                    or not isinstance(parsed.get("characters"), list)):
                raise ValueError("Unsupported or damaged actor library; original was not changed")
            # Validate every record before permitting subsequent writes.
            for row in parsed["profiles"]:
                self._profile_from_record(row)
            for row in parsed["characters"]:
                self._character_from_record(row)
            self._data = parsed

    @staticmethod
    def _profile_from_record(row: dict) -> VoiceProfile:
        profile = VoiceProfile(**row)
        _identifier(profile.id)
        _display_name(profile.name, "Voice profile")
        if profile.engine not in CLONING_ENGINES:
            raise ValueError("Unsupported cloned voice engine in library")
        if profile.reference_file != profile.id + Path(profile.reference_file).suffix:
            raise ValueError("Unsafe reference filename in actor library")
        if Path(profile.reference_file).suffix.lower() not in AUDIO_EXTENSIONS:
            raise ValueError("Unsupported reference audio extension in actor library")
        from ttv.voice.ttv_core import VOICE_BY_KEY
        if profile.base_voice not in VOICE_BY_KEY or VOICE_BY_KEY[profile.base_voice].engine != "Kokoro":
            raise ValueError("Invalid Kokoro base narrator in voice profile")
        return profile

    @staticmethod
    def _character_from_record(row: dict) -> Character:
        actor = Character(**row)
        _identifier(actor.id)
        _display_name(actor.name, "Character")
        if actor.source_type not in ("profile", "preset"):
            raise ValueError("Unknown character voice type")
        if not isinstance(actor.speed, (int, float)) or not 0.7 <= actor.speed <= 1.3:
            raise ValueError("Character speed must be between 0.70 and 1.30")
        if actor.speaker_id is not None and (not isinstance(actor.speaker_id, int)
                                             or actor.speaker_id < 0):
            raise ValueError("Invalid Piper speaker ID")
        if actor.source_type == "profile":
            _identifier(actor.source_id)
        else:
            from ttv.voice.ttv_core import VOICE_BY_KEY
            if actor.source_id not in VOICE_BY_KEY:
                raise ValueError("Unknown built-in narrator in cast")
        return actor

    @property
    def profiles(self) -> list[VoiceProfile]:
        return [self._profile_from_record(row) for row in self._data["profiles"]]

    @property
    def characters(self) -> list[Character]:
        return [self._character_from_record(row) for row in self._data["characters"]]

    def get_profile(self, identifier: str) -> VoiceProfile | None:
        return next((p for p in self.profiles if p.id == identifier), None)

    def profile_reference(self, profile: VoiceProfile) -> Path:
        checked = self._profile_from_record(asdict(profile))
        return self.references / checked.reference_file

    def _save(self, profiles: list[VoiceProfile], characters: list[Character]) -> None:
        candidate = {"version": SCHEMA,
                     "profiles": [asdict(p) for p in profiles],
                     "characters": [asdict(c) for c in characters]}
        _atomic_json(self.index, candidate)
        self._data = candidate

    def add_profile(self, name: str, recording: Path, engine: str,
                    base_voice: str = "bf_emma", progress: Progress | None = None,
                    cancelled: Cancelled | None = None, *, start_seconds: float = 0,
                    duration_seconds: float = 20) -> VoiceProfile:
        """Save a reusable local voice reference without altering the recording.

        MP4 imports extract up to 20 seconds of the first audio track into a
        small mono WAV; the video is never copied into the profile library.
        Untrimmed audio imports retain their bytes; selected excerpts use WAV.
        """
        name = _display_name(name, "Voice profile")
        if engine not in CLONING_ENGINES:
            raise ValueError("Choose Chatterbox Nano or OpenVoice V2")
        if any(p.name.casefold() == name.casefold() for p in self.profiles):
            raise ValueError("A voice profile with this name already exists")
        from ttv.voice.ttv_core import VOICE_BY_KEY
        if base_voice not in VOICE_BY_KEY or VOICE_BY_KEY[base_voice].engine != "Kokoro":
            raise ValueError("OpenVoice requires a Kokoro base narrator")
        recording = Path(recording)
        suffix = recording.suffix.lower()
        if suffix not in AUDIO_EXTENSIONS or not recording.is_file():
            raise ValueError("Choose an existing WAV, MP3, MP4, FLAC, OGG or M4A recording")
        size = recording.stat().st_size
        maximum = 4 * 1024 * 1024 * 1024 if suffix == ".mp4" else 80 * 1024 * 1024
        if size < 1000 or size > maximum:
            raise ValueError(
                "Reference audio must be at least 1 KB; audio files are limited "
                "to 80 MB and MP4 videos to 4 GB")
        notify = progress or (lambda _fraction, _message: None)
        interrupted = cancelled or (lambda: False)
        if interrupted():
            raise InterruptedError("Voice profile import cancelled")
        identifier = uuid.uuid4().hex
        # Storing only a 20-second WAV extracted from video prevents duplicated
        # multi-gigabyte files and keeps the existing profile schema compatible.
        excerpt = suffix == ".mp4" or start_seconds != 0 or duration_seconds != 20
        managed_suffix = ".wav" if excerpt else suffix
        profile = VoiceProfile(identifier, name, engine, identifier + managed_suffix,
                               base_voice)
        self.references.mkdir(parents=True, exist_ok=True)
        dest = self.profile_reference(profile)
        temporary = dest.with_name(dest.name + ".partial")
        try:
            if excerpt:
                from ttv.core.optional_engines import normalise_reference
                notify(0.05, "Extracting the MP4 audio track for voice cloning")
                normalise_reference(recording, temporary, notify, interrupted,
                                    min_seconds=5.0 if engine == "chatterbox" else 0.5,
                                    start_seconds=start_seconds, duration_seconds=duration_seconds)
            else:
                notify(0.1, "Copying reference audio to your local profile library")
                with recording.open("rb") as src, temporary.open("xb") as target:
                    copied = 0
                    while True:
                        if interrupted():
                            raise InterruptedError("Voice profile import cancelled")
                        block = src.read(1024 * 1024)
                        if not block:
                            break
                        target.write(block)
                        copied += len(block)
                        notify(0.1 + 0.85 * copied / size, "Copying voice reference")
                if temporary.stat().st_size != size:
                    raise IOError("Reference clip copy did not finish")
            if interrupted():
                raise InterruptedError("Voice profile import cancelled")
            temporary.replace(dest)
            self._save(self.profiles + [profile], self.characters)
            notify(1.0, f"Saved reusable voice profile: {name}")
            return profile
        except Exception:
            temporary.unlink(missing_ok=True)
            dest.unlink(missing_ok=True)
            raise

    def remove_profile(self, identifier: str) -> None:
        profile = self.get_profile(_identifier(identifier))
        if profile is None:
            raise KeyError("Voice profile not found")
        if any(c.source_type == "profile" and c.source_id == identifier
               for c in self.characters):
            raise ValueError("Remove or reassign characters using this voice before deleting it")
        self._save([p for p in self.profiles if p.id != identifier], self.characters)
        # Only the managed copy is removed; never touch the user's original.
        self.profile_reference(profile).unlink(missing_ok=True)

    def add_character(self, name: str, source_type: str, source_id: str,
                      speed: float = 1.0, speaker_id: int | None = None) -> Character:
        name = _display_name(name, "Character")
        if any(c.name.casefold() == name.casefold() for c in self.characters):
            raise ValueError("A character with this name already exists")
        candidate = Character(uuid.uuid4().hex, name, source_type, source_id, speed, speaker_id)
        self._character_from_record(asdict(candidate))
        if candidate.source_type == "profile" and self.get_profile(source_id) is None:
            raise ValueError("Selected cloned voice profile no longer exists")
        self._save(self.profiles, self.characters + [candidate])
        return candidate

    def remove_character(self, identifier: str) -> None:
        _identifier(identifier)
        if not any(c.id == identifier for c in self.characters):
            raise KeyError("Character not found")
        self._save(self.profiles, [c for c in self.characters if c.id != identifier])

    def save_project(self, name: str, script: str, identifier: str | None = None) -> Project:
        name = _display_name(name, "Project")
        if not isinstance(script, str):
            raise ValueError("Project script must be text")
        if identifier is not None:
            _identifier(identifier)
            if not (self.projects / (identifier + ".json")).is_file():
                raise KeyError("Saved project not found")
        project = Project(identifier or uuid.uuid4().hex, name, script)
        _atomic_json(self.projects / (project.id + ".json"),
                     {"version": SCHEMA, **asdict(project)})
        return project

    def load_project(self, identifier: str) -> Project:
        location = self.projects / (_identifier(identifier) + ".json")
        data = json.loads(location.read_text(encoding="utf-8"))
        if data.pop("version", None) != SCHEMA:
            raise ValueError("Unsupported project format")
        project = Project(**data)
        if project.id != identifier:
            raise ValueError("Project file identifier mismatch")
        _display_name(project.name, "Project")
        if not isinstance(project.script, str):
            raise ValueError("Project script is damaged")
        return project

    def list_projects(self) -> list[Project]:
        if not self.projects.is_dir():
            return []
        return sorted((self.load_project(p.stem) for p in self.projects.glob("*.json")
                       if re.fullmatch(r"[0-9a-f]{32}", p.stem)),
                      key=lambda p: p.name.casefold())


def parse_dialogue(script: str, cast: list[Character]) -> list[DialogueCue]:
    """Read 'Character: speech' lines plus unlabelled continuation lines.

    Every non-empty script line is either assigned to an existing character or
    rejected. Content is never silently discarded, and case-insensitive names
    cannot collide because the library validates uniqueness.
    """
    if not isinstance(script, str):
        raise TypeError("Script must be text")
    named = {c.name.casefold(): c for c in cast}
    cues: list[DialogueCue] = []
    current: Character | None = None
    current_line = 0
    fragments: list[str] = []

    def finish() -> None:
        if current is not None:
            utterance = "\n".join(fragments).strip()
            if not utterance:
                raise ValueError(f"Character '{current.name}' has no dialogue at line {current_line}")
            cues.append(DialogueCue(current, utterance, current_line))

    for lineno, line in enumerate(script.splitlines(), start=1):
        if not line.strip():
            if current is not None and fragments:
                fragments.append("")
            continue
        match = re.match(r"^([^:\n]{1,80}):[ \t]*(.*)$", line)
        if match:
            name = match.group(1).strip()
            actor = named.get(name.casefold())
            if actor is not None:
                finish()
                current = actor
                current_line = lineno
                fragments = [match.group(2)]
                continue
            # Explicitly flag unknown character labels rather than accidentally
            # placing another actor's dialogue in the previous speaker's cue.
            if re.fullmatch(r"[\w .'-]{1,64}", name):
                raise ValueError(f"Unknown character '{name}' on line {lineno}")
        if current is None:
            raise ValueError(f"Line {lineno} needs a 'Character: dialogue' speaker label")
        fragments.append(line)
    finish()
    if not cues:
        raise ValueError("Enter at least one labelled character line")
    return cues


def _normalise_track(source: Path, output: Path) -> None:
    """Produce consistent mono 24 kHz PCM without depending on system FFmpeg."""
    import imageio_ffmpeg
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    result = subprocess.run(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
         "-i", str(source), "-ac", "1", "-ar", str(SAMPLE_RATE),
         "-c:a", "pcm_s16le", "-f", "wav", str(output)],
        capture_output=True, timeout=900,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", "replace").strip()
                           or "Could not normalise voice track")
    if not output.is_file():
        raise RuntimeError("Voice track normalisation created no output")


def _render_cue(library: ActorLibrary, cue: DialogueCue, voice_dir: Path,
                output: Path, progress: Progress, cancelled: Cancelled) -> None:
    from ttv.voice.ttv_core import VOICE_BY_KEY, ready, synthesize
    from ttv.core.optional_engines import engine_ready, run_engine
    actor = cue.character
    if actor.source_type == "preset":
        narrator = VOICE_BY_KEY[actor.source_id]
        if not ready(narrator, voice_dir):
            raise RuntimeError(f"Built-in voice '{narrator.name}' is not installed")
        synthesize(narrator, voice_dir, cue.text, actor.speed, output,
                   actor.speaker_id, progress, cancelled)
        return
    profile = library.get_profile(actor.source_id)
    if profile is None:
        raise ValueError(f"Missing voice profile for character '{actor.name}'")
    reference = library.profile_reference(profile)
    if not reference.is_file():
        raise FileNotFoundError(f"Missing local reference recording: {profile.name}")
    if not engine_ready(profile.engine):
        raise RuntimeError(f"{profile.engine} CPU engine is not installed or bundled")
    with tempfile.TemporaryDirectory(prefix="ttv-actor-base-") as temp:
        base = None
        if profile.engine == "openvoice":
            narrator = VOICE_BY_KEY[profile.base_voice]
            if not ready(narrator, voice_dir):
                raise RuntimeError(f"OpenVoice base voice '{narrator.name}' is unavailable")
            base = Path(temp) / "base.wav"
            synthesize(narrator, voice_dir, cue.text, actor.speed, base, None,
                       progress, cancelled)
        run_engine(profile.engine, cue.text, reference, output, actor.speed,
                   progress, cancelled, base_audio=base)


def _export_master(wav_path: Path, mp3_path: Path) -> None:
    from ttv.voice.ttv_core import export_audio
    export_audio(wav_path, mp3_path)


def _timecode(frame: int) -> str:
    ms = round(frame * 1000 / SAMPLE_RATE)
    hours, rem = divmod(ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    seconds, millis = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def render_dialogue(library: ActorLibrary, script: str, destination: Path,
                    voice_dir: Path, progress: Progress, cancelled: Cancelled) -> RenderResult:
    """Render tracks, joined WAV/MP3 and SRT, publishing only on full success.

    A unique output folder is required. Intermediate audio and failures stay in
    a temporary folder, so retries never overwrite existing projects or exports.
    """
    cues = parse_dialogue(script, library.characters)
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(f"Render directory already exists: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    progress(0.01, f"Rendering {len(cues)} dialogue lines sequentially on CPU")
    with tempfile.TemporaryDirectory(prefix=".ttv-actor-render-", dir=destination.parent) as staging_name:
        stage = Path(staging_name)
        tracks = stage / "tracks"
        tracks.mkdir()
        master = stage / "dialogue.wav"
        records: list[dict] = []
        captions: list[str] = []
        timeline = 0
        with wave.open(str(master), "wb") as mixed:
            mixed.setnchannels(1)
            mixed.setsampwidth(2)
            mixed.setframerate(SAMPLE_RATE)
            for index, cue in enumerate(cues, start=1):
                if cancelled():
                    raise InterruptedError("Character rendering cancelled")
                label = re.sub(r"[^A-Za-z0-9_-]+", "_", cue.character.name).strip("_")[:48]
                stem = f"{index:04d}_{label or 'character'}"
                raw = stage / (stem + "_raw.wav")
                normalized = tracks / (stem + ".wav")
                try:
                    _render_cue(library, cue, Path(voice_dir), raw,
                                lambda p, m: progress((index - 1 + min(1, max(0, p))) / len(cues) * .87,
                                                      f"Line {index}/{len(cues)}: {m}"),
                                cancelled)
                    _normalise_track(raw, normalized)
                finally:
                    raw.unlink(missing_ok=True)
                if cancelled():
                    raise InterruptedError("Character rendering cancelled")
                if index != 1:
                    mixed.writeframes(b"\x00\x00" * PAUSE_FRAMES)
                    timeline += PAUSE_FRAMES
                start = timeline
                with wave.open(str(normalized), "rb") as part:
                    if (part.getnchannels() != 1 or part.getsampwidth() != 2
                            or part.getframerate() != SAMPLE_RATE or part.getnframes() == 0):
                        raise RuntimeError(f"Invalid rendered audio for character '{cue.character.name}'")
                    length = part.getnframes()
                    while True:
                        block = part.readframes(64 * 1024)
                        if not block:
                            break
                        mixed.writeframes(block)
                timeline += length
                records.append({
                    "line": index, "source_line": cue.source_line,
                    "character_id": cue.character.id,
                    "character": cue.character.name, "text": cue.text,
                    "track": str(Path("tracks") / normalized.name),
                    "start_ms": round(start * 1000 / SAMPLE_RATE),
                    "end_ms": round(timeline * 1000 / SAMPLE_RATE),
                })
                captions.append(
                    f"{index}\n{_timecode(start)} --> {_timecode(timeline)}\n"
                    f"{cue.character.name}: {cue.text}\n"
                )
                progress(.87 * index / len(cues), f"Rendered {index}/{len(cues)} character lines")
        if cancelled():
            raise InterruptedError("Character rendering cancelled")
        progress(.9, "Encoding final MP3")
        _export_master(master, stage / "dialogue.mp3")
        (stage / "dialogue.srt").write_text("\n".join(captions), encoding="utf-8")
        manifest = {
            "version": SCHEMA, "sample_rate": SAMPLE_RATE,
            "audio": {"wav": "dialogue.wav", "mp3": "dialogue.mp3",
                      "subtitles": "dialogue.srt"},
            "characters": [asdict(c) for c in library.characters],
            "cues": records,
        }
        _atomic_json(stage / "manifest.json", manifest)
        if cancelled():
            raise InterruptedError("Character rendering cancelled")
        # Publish the finished directory atomically; no existing exports touched.
        if destination.exists():
            raise FileExistsError(f"Render directory already exists: {destination}")
        stage.rename(destination)
    progress(1.0, "Dialogue, individual WAV tracks, MP3 and subtitles are ready")
    return RenderResult(destination, destination / "dialogue.wav",
                        destination / "dialogue.mp3", destination / "dialogue.srt",
                        destination / "manifest.json")
