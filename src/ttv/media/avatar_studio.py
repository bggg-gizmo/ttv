"""Offline photo-first talking avatars for the existing TTV CPU desktop studio.

A user-owned photograph is copied into a private local avatar library and
animated with audio-envelope-driven mouth motion. This is lightweight 2.5D
portrait animation, NOT neural facial reenactment or a guarantee of photorealistic
lip sync. The optional illustrated style uses the same original photograph.

No cloud uploads, camera access, face-recognition service, or GPU is required.
Video is streamed as individual RGB frames into bundled imageio-ffmpeg, never
accumulated in memory. Voiceover Studio and Character Actor Studio stay intact.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import uuid
import wave
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Callable

PHOTO_TYPES = frozenset({".png", ".jpg", ".jpeg", ".webp", ".bmp"})
AUDIO_TYPES = frozenset({".wav", ".mp3", ".flac", ".ogg", ".m4a", ".mp4"})
STYLES = frozenset({"neural512", "neural256", "photo", "illustrated", "still"})
MAX_PHOTO_BYTES = 40 * 1024 * 1024
MAX_AUDIO_BYTES = 2 * 1024 * 1024 * 1024
MAX_DURATION_SECONDS = 12 * 60 * 60
SCHEMA = 1
Progress = Callable[[float, str], None]
Cancelled = Callable[[], bool]


def default_avatar_root() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    return base / "BGGremlinGroup" / "TTV" / "avatars"


def _check_id(value: str) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{32}", value) is None:
        raise ValueError("Invalid avatar identifier")
    return value


def _check_name(value: str) -> str:
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 64:
        raise ValueError("Avatar name must contain 1–64 characters")
    name = value.strip()
    if any(ord(c) < 32 for c in name):
        raise ValueError("Avatar name cannot contain control characters")
    return name


def _unit(value: float, field: str, lower: float, upper: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Invalid {field}")
    converted = float(value)
    if not math.isfinite(converted) or not lower <= converted <= upper:
        raise ValueError(f"{field} must be between {lower} and {upper}")
    return converted


@dataclass(frozen=True)
class Avatar:
    id: str
    name: str
    photo_file: str
    mouth_x: float = 0.5
    mouth_y: float = 0.68
    mouth_width: float = 0.19


def _avatar_from_dict(row: dict) -> Avatar:
    if not isinstance(row, dict):
        raise ValueError("Invalid avatar library record")
    avatar = Avatar(**row)
    _check_id(avatar.id)
    _check_name(avatar.name)
    if avatar.photo_file != avatar.id + Path(avatar.photo_file).suffix.lower():
        raise ValueError("Unsafe avatar photo filename")
    if Path(avatar.photo_file).suffix.lower() not in PHOTO_TYPES:
        raise ValueError("Unsupported avatar photo extension")
    _unit(avatar.mouth_x, "Mouth X", 0.04, 0.96)
    _unit(avatar.mouth_y, "Mouth Y", 0.04, 0.96)
    _unit(avatar.mouth_width, "Mouth width", 0.06, 0.42)
    return avatar


class AvatarLibrary:
    """Persistent private photo profiles; users keep their source photographs."""

    def __init__(self, root: Path | None = None):
        self.root = Path(root) if root is not None else default_avatar_root()
        self.photos = self.root / "photos"
        self.index = self.root / "library.json"
        self._data: dict = {"version": SCHEMA, "avatars": []}
        if self.index.is_file():
            raw = json.loads(self.index.read_text(encoding="utf-8"))
            if (not isinstance(raw, dict) or raw.get("version") != SCHEMA
                    or not isinstance(raw.get("avatars"), list)):
                raise ValueError("Avatar library is corrupt; the original file was not changed")
            for avatar in raw["avatars"]:
                _avatar_from_dict(avatar)
            self._data = raw

    @property
    def avatars(self) -> list[Avatar]:
        return [_avatar_from_dict(row) for row in self._data["avatars"]]

    def get(self, identifier: str) -> Avatar | None:
        _check_id(identifier)
        return next((a for a in self.avatars if a.id == identifier), None)

    def photo_path(self, avatar: Avatar) -> Path:
        checked = _avatar_from_dict(asdict(avatar))
        return self.photos / checked.photo_file

    def _save(self, profiles: list[Avatar]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        data = {"version": SCHEMA, "avatars": [asdict(p) for p in profiles]}
        temp = self.index.with_name(self.index.name + "." + uuid.uuid4().hex + ".tmp")
        try:
            temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                            encoding="utf-8")
            temp.replace(self.index)
            self._data = data
        finally:
            temp.unlink(missing_ok=True)

    def add_photo(self, name: str, source: Path) -> Avatar:
        from PIL import Image, ImageOps, UnidentifiedImageError
        name = _check_name(name)
        source = Path(source)
        suffix = source.suffix.lower()
        if suffix not in PHOTO_TYPES or not source.is_file():
            raise ValueError("Select an existing PNG, JPG, WEBP or BMP photo")
        size = source.stat().st_size
        if not 1024 <= size <= MAX_PHOTO_BYTES:
            raise ValueError("Photo must be between 1 KiB and 40 MiB")
        if any(a.name.casefold() == name.casefold() for a in self.avatars):
            raise ValueError("An avatar with this name already exists")
        try:
            with Image.open(source) as loaded:
                if loaded.width < 128 or loaded.height < 128:
                    raise ValueError("Photo must be at least 128 × 128 pixels")
                if loaded.width * loaded.height > 60_000_000:
                    raise ValueError("Photo exceeds the 60-million-pixel safety limit")
                ImageOps.exif_transpose(loaded).load()
        except (UnidentifiedImageError, OSError) as error:
            raise ValueError(f"Invalid or unreadable photo: {error}") from error
        identifier = uuid.uuid4().hex
        profile = Avatar(identifier, name, identifier + suffix)
        self.photos.mkdir(parents=True, exist_ok=True)
        destination = self.photo_path(profile)
        staging = self.photos / (identifier + ".partial")
        try:
            with source.open("rb") as reader, staging.open("xb") as writer:
                shutil.copyfileobj(reader, writer, length=1024 * 1024)
            if staging.stat().st_size != size:
                raise IOError("Photo copy was incomplete")
            staging.replace(destination)
            self._save(self.avatars + [profile])
            return profile
        except Exception:
            staging.unlink(missing_ok=True)
            destination.unlink(missing_ok=True)
            raise

    def set_mouth(self, identifier: str, x: float, y: float, width: float) -> Avatar:
        avatar = self.get(identifier)
        if avatar is None:
            raise KeyError("Avatar not found")
        updated = replace(
            avatar, mouth_x=_unit(x, "Mouth X", 0.04, 0.96),
            mouth_y=_unit(y, "Mouth Y", 0.04, 0.96),
            mouth_width=_unit(width, "Mouth width", 0.06, 0.42))
        self._save([updated if existing.id == identifier else existing
                    for existing in self.avatars])
        return updated

    def remove(self, identifier: str) -> None:
        avatar = self.get(identifier)
        if avatar is None:
            raise KeyError("Avatar not found")
        self._save([a for a in self.avatars if a.id != identifier])
        # Delete only TTV-managed copy; never the original imported photo.
        self.photo_path(avatar).unlink(missing_ok=True)


def portrait_image(photo: Path, size: int = 512, style: str = "photo"):
    """Return the exact square composition used by both preview and renderer."""
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    if style not in STYLES:
        raise ValueError("Unknown avatar style")
    if style in ("neural512", "neural256"):
        style = "photo"  # Preview shows the original portrait before neural animation.
    if size not in (360, 512, 640, 720):
        raise ValueError("Unsupported avatar resolution")
    with Image.open(photo) as source:
        source = ImageOps.exif_transpose(source)
        if source.width * source.height > 60_000_000:
            raise ValueError("Photo exceeds the 60-million-pixel safety limit")
        image = ImageOps.fit(source.convert("RGB"), (size, size),
                             method=Image.Resampling.LANCZOS,
                             centering=(0.5, 0.5))
    if style == "illustrated":
        image = ImageEnhance.Color(image).enhance(1.22)
        image = ImageEnhance.Contrast(image).enhance(1.12)
        image = ImageOps.posterize(image, 5).filter(ImageFilter.SMOOTH)
    return image


def audio_envelope(wav: Path, frames_per_second: int) -> list[float]:
    """Stable voice-volume trajectory; silence leaves the portrait unchanged."""
    import numpy as np
    with wave.open(str(wav), "rb") as source:
        if source.getnchannels() != 1 or source.getsampwidth() != 2:
            raise ValueError("Avatar renderer requires mono 16-bit audio")
        sample_rate = source.getframerate()
        total = source.getnframes()
        nframes = math.ceil(total * frames_per_second / sample_rate)
        if nframes <= 0 or nframes > MAX_DURATION_SECONDS * frames_per_second:
            raise ValueError("Avatar audio must contain samples and last at most 12 hours")
        energy = np.empty(nframes, dtype=np.float32)
        # Read one small window per frame rather than hours of PCM into RAM.
        radius = max(1, round(sample_rate * 0.016))
        for i in range(nframes):
            center = round((i + 0.5) * sample_rate / frames_per_second)
            start, end = max(0, center - radius), min(total, center + radius)
            source.setpos(min(start, total))
            segment = np.frombuffer(source.readframes(max(0, end - start)),
                                    dtype="<i2").astype(np.float32) / 32768.0
            energy[i] = float(np.sqrt(np.mean(segment * segment))) if len(segment) else 0.0
    floor = float(np.percentile(energy, 17))
    top = float(np.percentile(energy, 92))
    if top <= max(0.002, floor * 1.2):
        return [0.0] * nframes
    result = []
    previous = 0.0
    for volume in energy:
        strength = min(1.0, max(0.0, (float(volume) - floor - .003)
                                 / max(.015, top - floor)))
        strength = strength ** 0.75
        # Attack quickly; decay more gradually for natural jaw movement.
        weight = .58 if strength > previous else .33
        previous = previous * (1 - weight) + strength * weight
        result.append(previous if previous >= .035 else 0.0)
    return result


class PhotoMouthRenderer:
    """Local pixel warping and soft oral-cavity shading, not a neural renderer."""

    def __init__(self, portrait, mouth_x: float, mouth_y: float,
                 mouth_width: float, intensity: float = 1.0):
        import numpy as np
        self.source = portrait.convert("RGB")
        self.base = np.asarray(self.source, dtype=np.uint8)
        size = self.source.width
        cx, cy = int(mouth_x * size), int(mouth_y * size)
        rx = max(9, int(mouth_width * size * .58))
        ry = max(9, int(rx * .65))
        self.bounds = (
            max(0, cx - rx), max(0, cy - ry),
            min(size, cx + rx + 1), min(size, cy + ry + 1))
        x0, y0, x1, y1 = self.bounds
        self.center = (cx - x0, cy - y0)
        self.original = self.base[y0:y1, x0:x1].astype(np.float32)
        self.xx = np.arange(x1 - x0, dtype=np.float32)[None, :]
        self.yy = np.arange(y1 - y0, dtype=np.float32)[:, None]
        self.dx = (self.xx - self.center[0]) / rx
        self.dy = (self.yy - self.center[1]) / ry
        self.rx, self.ry = rx, ry
        self.intensity = _unit(intensity, "Mouth motion intensity", 0.1, 1.6)
        self.col = np.arange(x1 - x0)[None, :]
        # A bounded influence mask removes abrupt rectangle edges in the photo.
        xmask = np.clip(1.0 - np.abs(self.dx) ** 3, 0, 1)
        ymask = np.clip(1.0 - np.abs(self.dy) ** 3, 0, 1)
        self.feather = (xmask * ymask)[..., None]
        center_pixel = self.base[min(size-1, cy), min(size-1, cx)]
        self.dark = np.maximum(3.0, center_pixel.astype(np.float32) * .17)

    def frame(self, volume: float) -> bytes:
        import numpy as np
        level = max(0.0, min(1.0, float(volume) * self.intensity))
        if level < .015:
            return self.base.tobytes()
        gap = level * self.rx * .42
        # Move the skin/lower lip down more in the center of the mouth than
        # at the corners. Interpolate vertically without moving the full face.
        horizontal = np.maximum(0, 1 - self.dx ** 2) ** 1.6
        below = np.clip((self.dy + .13) * 4.5, 0, 1)
        vertical = np.exp(-((self.dy - .18) / .72) ** 2)
        source_y = self.yy - gap * horizontal * below * vertical
        source_y = np.clip(source_y, 0, self.original.shape[0] - 1.001)
        y_low = np.floor(source_y).astype(np.int32)
        alpha = (source_y - y_low)[..., None]
        col = np.broadcast_to(self.col, y_low.shape)
        shifted = self.original[y_low, col] * (1 - alpha) + \
                  self.original[np.minimum(y_low + 1, self.original.shape[0] - 1), col] * alpha
        # Dark mouth interior appears only during an audible syllable.
        half_height = max(0.7, gap * .5)
        ellipse = np.clip(
            1 - (self.dx / .73) ** 2
              - ((self.yy - self.center[1] - gap * .10) / half_height) ** 2,
            0, 1)
        cavity = (ellipse ** .65 * .92 * self.feather[..., 0])[..., None]
        shaded = shifted * (1 - cavity) + self.dark * cavity
        patched = self.original * (1 - self.feather) + shaded * self.feather
        new_image = self.base.copy()
        x0, y0, x1, y1 = self.bounds
        new_image[y0:y1, x0:x1] = np.clip(patched, 0, 255).astype(np.uint8)
        return new_image.tobytes()


from ttv.core.render_guard import serialized

@serialized
def render_avatar(photo: Path, audio: Path, destination: Path, *,
                  mouth_x: float = 0.5, mouth_y: float = 0.68,
                  mouth_width: float = 0.19, intensity: float = 1.0,
                  style: str = "photo", resolution: int = 512, fps: int = 20,
                  progress: Progress | None = None,
                  cancelled: Cancelled | None = None) -> Path:
    """Render a real neural head or the explicit legacy lightweight fallback.

    Neural mode is primary: upstream SadTalker predicts 3D face motion from
    audio. The old local 2.5D photo effect is retained for fallback and tests.
    No neural rendering failure silently switches the selected quality mode.
    """
    import imageio_ffmpeg
    photo, audio, destination = Path(photo), Path(audio), Path(destination)
    report = progress or (lambda *_: None)
    stopped = cancelled or (lambda: False)
    if destination.suffix.lower() != ".mp4":
        raise ValueError("Avatar export must be an MP4 file")
    if not photo.is_file() or photo.suffix.lower() not in PHOTO_TYPES:
        raise ValueError("Choose an existing PNG, JPG, WEBP or BMP portrait")
    if not audio.is_file() or audio.suffix.lower() not in AUDIO_TYPES:
        raise ValueError("Choose an existing WAV, MP3, MP4, FLAC, OGG or M4A audio track")
    if audio.stat().st_size > MAX_AUDIO_BYTES:
        raise ValueError("Avatar audio exceeds the 2 GiB limit")
    if destination.exists():
        raise FileExistsError(f"Avatar export already exists: {destination}")
    if destination.resolve() in (photo.resolve(), audio.resolve()):
        raise ValueError("Avatar export must not overwrite original input files")
    if style not in STYLES or resolution not in (512, 640, 720) or fps not in (15, 20, 24):
        raise ValueError("Unsupported avatar style, size or frame rate")
    if style in ("neural512", "neural256"):
        from ttv.media.neural_avatar import render_neural_avatar
        return render_neural_avatar(
            photo, audio, destination, resolution=resolution, fps=fps,
            size=512 if style == "neural512" else 256,
            progress=report, cancelled=stopped)
    for name, value, lower, upper in (
        ("Mouth X", mouth_x, .04, .96),
        ("Mouth Y", mouth_y, .04, .96),
        ("Mouth width", mouth_width, .06, .42),
        ("Mouth motion intensity", intensity, .1, 1.6),
    ):
        _unit(value, name, lower, upper)
    if stopped():
        raise InterruptedError("Avatar render cancelled")
    destination.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix="ttv-avatar-", dir=destination.parent) as temp:
        workspace = Path(temp)
        audio_wav = workspace / "voice.wav"
        output = workspace / "video.mp4"
        errors = workspace / "ffmpeg-errors.txt"
        report(.02, "Preparing local voice track for lip synchronization")
        conversion = subprocess.run([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
            "-i", str(audio), "-map", "0:a:0", "-vn", "-sn", "-dn",
            "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
            "-f", "wav", str(audio_wav),
        ], capture_output=True, timeout=1800,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if conversion.returncode != 0:
            details = conversion.stderr.decode("utf-8", "replace").strip()
            raise ValueError("Avatar audio could not be decoded. "
                             "MP4 files must contain an audio track. " + details[-900:])
        with wave.open(str(audio_wav), "rb") as reader:
            duration = reader.getnframes() / reader.getframerate()
        if not .2 < duration <= MAX_DURATION_SECONDS:
            raise ValueError("Avatar audio must last 0.2 seconds to 12 hours")
        if style == "still":
            from ttv.media.neural_avatar import _run_checked, _environment
            image = workspace / "image.png"
            portrait_image(photo, resolution, "photo").save(image, "PNG")
            report(.1, "Encoding image and full narration as MP4 on CPU")
            _run_checked([
                ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                "-loop", "1", "-framerate", str(fps), "-i", str(image),
                "-i", str(audio_wav), "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "libx264", "-tune", "stillimage", "-preset", "veryfast",
                "-threads", "2", "-crf", "23", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "160k", "-t", str(duration),
                "-movflags", "+faststart", "-f", "mp4", str(output),
            ], workspace, _environment(), report, stopped, timeout=86400,
                stage="Encoding narrated image MP4")
            if stopped():
                raise InterruptedError("Video render cancelled")
            if destination.exists():
                raise FileExistsError(f"Video export already exists: {destination}")
            os.replace(output, destination)
            report(1., f"Narrated image video saved: {destination}")
            return destination
        envelope = audio_envelope(audio_wav, fps)
        if stopped():
            raise InterruptedError("Avatar render cancelled")
        portrait = portrait_image(photo, resolution, style)
        renderer = PhotoMouthRenderer(portrait, mouth_x, mouth_y, mouth_width,
                                      intensity)
        report(.10, f"Animating {len(envelope)} frames on CPU at {fps} fps")
        command = [
            ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
            "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size",
            f"{resolution}x{resolution}", "-framerate", str(fps),
            "-i", "pipe:0", "-i", str(audio_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
            "-crf", "23", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
            "-shortest", "-f", "mp4", str(output),
        ]
        with errors.open("wb") as log:
            process = subprocess.Popen(
                command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                stderr=log,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            try:
                assert process.stdin is not None
                for n, volume in enumerate(envelope):
                    if stopped():
                        raise InterruptedError("Avatar render cancelled")
                    process.stdin.write(renderer.frame(volume))
                    if n % max(1, fps) == 0 or n == len(envelope) - 1:
                        report(.10 + .86 * (n + 1) / len(envelope),
                               f"Rendering photo avatar: frame {n + 1}/{len(envelope)}")
                process.stdin.close()
                if process.wait(timeout=1800) != 0:
                    raise RuntimeError("MP4 encoding failed: " +
                                       errors.read_text(encoding="utf-8", errors="replace")[-3000:])
            except BaseException:
                if process.poll() is None:
                    process.kill()
                process.wait(timeout=15)
                if process.stdin is not None and not process.stdin.closed:
                    process.stdin.close()
                raise
        if stopped():
            raise InterruptedError("Avatar render cancelled")
        if not output.is_file() or output.stat().st_size < 10_000:
            raise RuntimeError("FFmpeg did not generate a usable MP4 video")
        if destination.exists():
            raise FileExistsError(f"Avatar export already exists: {destination}")
        os.replace(output, destination)
        report(1.0, f"Photo avatar video saved: {destination}")
    return destination
