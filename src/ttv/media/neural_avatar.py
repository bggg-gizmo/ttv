"""Isolated, CPU-only neural talking-head renderer for TTV Avatar Studio.

Uses the pinned official SadTalker inference pipeline. The source and weights
are downloaded on first launch to app-local storage, never uploaded or added
to the repository. Its Python 3.8 environment is separate from TTV Python 3.11
and from the existing Chatterbox/OpenVoice runtimes.

The photo mouth-animation implementation remains available as a distinct,
explicit fallback; neural failures never silently substitute it.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

Progress = Callable[[float, str], None]
Cancelled = Callable[[], bool]

SADTALKER_COMMIT = "cd4c0465ae0b54a6f85af57f5c65fec9fe23e7f8"
SADTALKER_CODE_URL = (
    f"https://github.com/OpenTalker/SadTalker/archive/{SADTALKER_COMMIT}.zip"
)
SADTALKER_RELEASE = "https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc"
FACEXLIB_RELEASE = "https://github.com/xinntao/facexlib/releases/download/v0.1.0"
INSTALL_MARKER = ".ready-neural-v1"
MIN_FREE_DISK_BYTES = 6 * 1024 ** 3

@dataclass(frozen=True)
class VerifiedModel:
    path: str
    url: str
    size: int
    sha256: str


# Exact upstream GitHub release asset sizes. SHA-256 checksums are pinned so
# truncated, corrupted or substituted checkpoint downloads cannot be loaded.
# These files are not committed or redistributed with TTV.
MODEL_ASSETS = (
    VerifiedModel(
        "checkpoints/SadTalker_V0.0.2_256.safetensors",
        SADTALKER_RELEASE + "/SadTalker_V0.0.2_256.safetensors",
        725_066_984,
        "c211f5d6de003516bf1bbda9f47049a4c9c99133b1ab565c6961e5af16477bff",
    ),
    VerifiedModel(
        "checkpoints/SadTalker_V0.0.2_512.safetensors",
        SADTALKER_RELEASE + "/SadTalker_V0.0.2_512.safetensors",
        725_066_984,
        "0e063f7ff5258240bdb0f7690783a7b1374e6a4a81ce8fa33456f4cd49694340",
    ),
    VerifiedModel(
        "checkpoints/mapping_00229-model.pth.tar",
        SADTALKER_RELEASE + "/mapping_00229-model.pth.tar",
        155_521_183,
        "62a1e06006cc963220f6477438518ed86e9788226c62ae382ddc42fbcefb83f1",
    ),
    VerifiedModel(
        "gfpgan/weights/alignment_WFLW_4HG.pth",
        FACEXLIB_RELEASE + "/alignment_WFLW_4HG.pth",
        193_670_248,
        "bbfd137307a4c7debd5c283b9b0ce539466cee417ac0a155e184d857f9f2899c",
    ),
    VerifiedModel(
        "gfpgan/weights/detection_Resnet50_Final.pth",
        FACEXLIB_RELEASE + "/detection_Resnet50_Final.pth",
        109_497_761,
        "6d1de9c2944f2ccddca5f5e010ea5ae64a39845a86311af6fdf30841b0a5a16d",
    ),
)

# Python 3.8 is required for upstream's NumPy, librosa and legacy face-model
# code. UV installs this interpreter isolated under app data, not machine-wide.
ENGINE_PACKAGES = (
    "numpy==1.23.5", "scipy==1.10.1", "Pillow==9.5.0",
    "opencv-python==4.8.1.78", "librosa==0.9.2",
    "numba==0.56.4", "resampy==0.3.1", "pydub==0.25.1",
    "imageio==2.19.3", "imageio-ffmpeg==0.4.7",
    "face_alignment==1.3.5", "kornia==0.6.8", "tqdm",
    "yacs==0.1.8", "PyYAML==6.0.1", "joblib==1.1.0",
    "scikit-image==0.19.3", "lmdb==1.4.1", "basicsr==1.4.2",
    "facexlib==0.3.0", "gfpgan==1.3.8",
    "safetensors==0.4.5", "setuptools<81",
)


def neural_home() -> Path:
    from ttv.core.optional_engines import engine_home
    return engine_home() / "sadtalker"


def neural_python() -> Path:
    portable = neural_home() / "python" / "python.exe"
    if portable.is_file():
        return portable
    suffix = "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
    return neural_home() / "venv" / suffix


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for data in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(data)
    return digest.hexdigest()


def _valid_model(root: Path, model: VerifiedModel, *, checksum: bool = False) -> bool:
    target = root / model.path
    return (target.is_file() and target.stat().st_size == model.size
            and (not checksum or _sha256(target) == model.sha256))


def neural_ready() -> bool:
    root = neural_home()
    code = root / "code"
    return (
        neural_python().is_file()
        and (root / INSTALL_MARKER).is_file()
        and (code / "inference.py").is_file()
        and (code / "src/config/similarity_Lm3D_all.mat").is_file()
        and all(_valid_model(code, model) for model in MODEL_ASSETS)
    )


def _check_cancel(cancelled: Cancelled) -> None:
    if cancelled():
        raise InterruptedError("Neural avatar operation cancelled")


def _download_resumable(model: VerifiedModel, root: Path, progress: Progress,
                        cancelled: Cancelled) -> None:
    """Resume interrupted HTTPS downloads, checking exact size and checksum."""
    target = root / model.path
    if _valid_model(root, model, checksum=True):
        progress(1.0, f"Reusing verified {target.name}")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".partial")
    if target.exists():
        target.unlink()
    received = partial.stat().st_size if partial.is_file() else 0
    if received > model.size:
        partial.unlink()
        received = 0
    if received == model.size:
        if _sha256(partial) == model.sha256:
            partial.replace(target)
            return
        partial.unlink()
        received = 0
    headers = {"User-Agent": "BGGremlin-TTV/NeuralAvatar-1"}
    if received:
        headers["Range"] = f"bytes={received}-"
    request = urllib.request.Request(model.url, headers=headers)
    _check_cancel(cancelled)
    with urllib.request.urlopen(request, timeout=120) as response:
        status = getattr(response, "status", 200)
        if status == 206 and received:
            content_range = response.headers.get("Content-Range", "")
            if not content_range.startswith(f"bytes {received}-"):
                raise RuntimeError(f"Invalid resume response for {target.name}")
        elif status == 200:
            received = 0
        else:
            raise RuntimeError(f"Model server returned HTTP {status} for {target.name}")
        with partial.open("ab" if received else "wb") as handle:
            while True:
                _check_cancel(cancelled)
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                received += len(chunk)
                if received > model.size:
                    raise RuntimeError(f"Download exceeds expected model size: {target.name}")
                handle.write(chunk)
                progress(received / model.size,
                         f"{target.name}: {received // (1024 * 1024)} of "
                         f"{model.size // (1024 * 1024)} MiB")
    if received != model.size:
        raise RuntimeError(
            f"Incomplete {target.name} download ({received}/{model.size} bytes). "
            "Re-running the CMD resumes the download.")
    if _sha256(partial) != model.sha256:
        partial.unlink(missing_ok=True)
        raise RuntimeError(f"SHA-256 checksum verification failed: {target.name}")
    partial.replace(target)


def _download_code(root: Path, progress: Progress, cancelled: Cancelled) -> None:
    """Extract only official pinned SadTalker source paths; block ZIP traversal."""
    code = root / "code"
    if (code / "inference.py").is_file() and (
            code / "src/config/similarity_Lm3D_all.mat").is_file():
        return
    archive = root / "sadtalker-source.zip"
    # The source archive contains code and small sample assets, not model weights.
    progress(.06, "Downloading pinned official SadTalker source")
    if archive.is_file():
        try:
            with zipfile.ZipFile(archive) as verify:
                if verify.testzip() is not None:
                    raise zipfile.BadZipFile("Bad source archive entry checksum")
        except (OSError, zipfile.BadZipFile):
            archive.unlink(missing_ok=True)
    if not archive.is_file():
        partial = archive.with_suffix(".download")
        try:
            request = urllib.request.Request(
                SADTALKER_CODE_URL, headers={"User-Agent": "BGGremlin-TTV/NeuralAvatar-1"})
            with urllib.request.urlopen(request, timeout=120) as response, partial.open("wb") as writer:
                total = 0
                while True:
                    _check_cancel(cancelled)
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > 180 * 1024 * 1024:
                        raise RuntimeError("SadTalker source archive exceeds 180 MiB")
                    writer.write(chunk)
                    progress(.06 + min(.04, total / (50 * 1024 * 1024)), "Downloading pinned neural source")
            with zipfile.ZipFile(partial) as verify:
                if verify.testzip() is not None:
                    raise zipfile.BadZipFile("Downloaded SadTalker source is corrupt")
            partial.replace(archive)
        finally:
            partial.unlink(missing_ok=True)
    if archive.stat().st_size > 180 * 1024 * 1024:
        raise RuntimeError("SadTalker source archive exceeds size limit")
    stage = root / ("code-" + uuid4hex())
    stage.mkdir(parents=True, exist_ok=False)
    try:
        count = 0
        total = 0
        with zipfile.ZipFile(archive) as source:
            for entry in source.infolist():
                _check_cancel(cancelled)
                parts = Path(entry.filename.replace("\\", "/")).parts
                if len(parts) < 2 or not parts[0].endswith(SADTALKER_COMMIT):
                    continue
                relative = Path(*parts[1:])
                if (relative.is_absolute() or ".." in relative.parts
                        or ":" in str(relative)):
                    raise ValueError("Unsafe path inside pinned SadTalker source ZIP")
                if entry.is_dir():
                    continue
                if (entry.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError("SadTalker ZIP contains unexpected symbolic links")
                total += entry.file_size
                count += 1
                if total > 180 * 1024 * 1024 or count > 5000:
                    raise RuntimeError("SadTalker source archive is unexpectedly large")
                target = stage / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                with source.open(entry) as reader, target.open("xb") as writer:
                    shutil.copyfileobj(reader, writer, length=1024 * 1024)
        if not (stage / "inference.py").is_file() or not (
                stage / "src/config/similarity_Lm3D_all.mat").is_file():
            raise RuntimeError("Official source ZIP is missing required SadTalker files")
        if code.exists():
            # A previous interrupted setup may have put valid model files in
            # code. Preserve them rather than replacing the directory.
            shutil.copytree(stage, code, dirs_exist_ok=True)
        else:
            stage.replace(code)
        progress(.12, "SadTalker source installed in isolated application data")
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def uuid4hex() -> str:
    import uuid
    return uuid.uuid4().hex


def _environment() -> dict:
    root = neural_home()
    env = os.environ.copy()
    env["CUDA_VISIBLE_DEVICES"] = "-1"
    env["OMP_NUM_THREADS"] = str(min(4, os.cpu_count() or 4))
    env["MKL_NUM_THREADS"] = env["OMP_NUM_THREADS"]
    env["OPENBLAS_NUM_THREADS"] = "2"
    env["NUMEXPR_NUM_THREADS"] = "2"
    env["TOKENIZERS_PARALLELISM"] = "false"
    env["UV_PYTHON_INSTALL_DIR"] = str(root.parent / "tools" / "python")
    env["UV_CACHE_DIR"] = str(root.parent / "tools" / "uv-cache")
    env["UV_NO_PROGRESS"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONPATH"] = str(root / "code")
    env["HF_HUB_OFFLINE"] = "1"
    env["TRANSFORMERS_OFFLINE"] = "1"
    ffmpeg_dir = root / "tools"
    windows = Path(env.get("SystemRoot", "C:/Windows"))
    env["PATH"] = os.pathsep.join((str(ffmpeg_dir), str(neural_python().parent),
                                   str(windows / "System32"), str(windows)))
    env["PYTHONFAULTHANDLER"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _run_checked(cmd: list[str], cwd: Path, env: dict, progress: Progress,
                 cancelled: Cancelled, timeout: float = 3600,
                 stage: str = "Preparing neural runtime") -> None:
    """Stream output and support cancellation without eating all child logs."""
    import queue
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    process = subprocess.Popen(
        cmd, cwd=cwd, env=env, creationflags=flags,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", bufsize=1)
    messages: queue.Queue[str] = queue.Queue()
    tail: list[str] = []

    def reader() -> None:
        if process.stdout is not None:
            for line in process.stdout:
                messages.put(line.rstrip())

    worker = threading.Thread(target=reader, daemon=True)
    worker.start()
    start = time.monotonic()
    last_update = 0.0
    try:
        while process.poll() is None or not messages.empty():
            _check_cancel(cancelled)
            if time.monotonic() - start > timeout:
                raise TimeoutError(f"{stage} exceeded the configured execution limit")
            try:
                msg = messages.get(timeout=.2)
            except queue.Empty:
                continue
            if not msg:
                continue
            tail.append(msg)
            tail = tail[-35:]
            if time.monotonic() - last_update > .25:
                progress(.5, f"{stage}: {msg[-170:]}")
                last_update = time.monotonic()
        if process.returncode:
            raise RuntimeError(f"{stage} failed (exit {process.returncode}):\n"
                               + "\n".join(tail[-15:]))
    except BaseException:
        if process.poll() is None:
            process.kill()
        process.wait(timeout=15)
        raise
    finally:
        if process.stdout is not None:
            process.stdout.close()


def _prepare_ffmpeg(progress: Progress) -> None:
    """SadTalker internally shells out to 'ffmpeg'; only the child PATH changes."""
    import imageio_ffmpeg
    bundled = Path(imageio_ffmpeg.get_ffmpeg_exe())
    tools = neural_home() / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    target = tools / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if target.is_file() and target.stat().st_size == bundled.stat().st_size:
        return
    temp = target.with_name(target.name + ".partial")
    shutil.copy2(bundled, temp)
    temp.replace(target)
    progress(.14, "Bundled local FFmpeg is ready; system PATH is unchanged")


def _uv_environment() -> dict:
    env = os.environ.copy()
    root = neural_home().parent / "tools"
    env["UV_PYTHON_INSTALL_DIR"] = str(root / "python")
    env["UV_CACHE_DIR"] = str(root / "uv-cache")
    env["UV_NO_PROGRESS"] = "1"
    return env


def _verify_imports(progress: Progress, cancelled: Cancelled) -> None:
    root = neural_home()
    statement = (
        "import sys; assert sys.version_info[:2] == (3,8); "
        "import torch; assert torch.version.cuda is None; "
        "assert not torch.cuda.is_available(); "
        "from src.utils.preprocess import CropAndExtract; "
        "from src.test_audio2coeff import Audio2Coeff; "
        "from src.facerender.animate import AnimateFromCoeff; "
        "from src.face3d.extract_kp_videos_safe import KeypointExtractor; "
        "print('TTV_NEURAL_CPU_IMPORTS_OK', flush=True)"
    )
    _run_checked(
        [str(neural_python()), "-u", "-c", statement],
        root / "code", _environment(), progress, cancelled,
        timeout=400, stage="Verifying neural face, landmark and CPU models")


def _verify_real_inference(progress: Progress, cancelled: Cancelled) -> None:
    """Run genuine pretrained CPU inference and decode its MP4 before marking ready.

    The official pinned source contains a demonstration portrait and audio,
    so this never reads user photos/recordings. Only a short sample is rendered
    once per installation to keep first-run work bounded.
    """
    root = neural_home()
    stamp = root / ".real-cpu-smoke-256-v1"
    if stamp.is_file():
        return
    code = root / "code"
    portrait = code / "examples/source_image/full_body_1.png"
    recording = code / "examples/driven_audio/bus_chinese.wav"
    if not portrait.is_file() or not recording.is_file():
        raise FileNotFoundError(
            "Pinned SadTalker source is missing the official inference test inputs")
    import imageio_ffmpeg
    with tempfile.TemporaryDirectory(prefix="ttv-neural-smoke-", dir=root) as name:
        sample = Path(name) / "short-speech.wav"
        results = Path(name) / "results"
        results.mkdir()
        progress(.95, "Checking actual 256px neural inference using official sample assets")
        _run_checked([
            imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error",
            "-nostdin", "-y", "-i", str(recording), "-t", "0.64",
            "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
            "-f", "wav", str(sample),
        ], code, _environment(), progress, cancelled, timeout=120,
            stage="Preparing neural inference smoke sample")
        _run_checked([
            str(neural_python()), "-u", str(code / "inference.py"),
            "--driven_audio", str(sample), "--source_image", str(portrait),
            "--checkpoint_dir", str(code / "checkpoints"),
            "--result_dir", str(results),
            "--cpu", "--size", "256", "--batch_size", "1",
            "--preprocess", "crop", "--pose_style", "0",
        ], code, _environment(), progress, cancelled, timeout=3600,
            stage="Real CPU neural talking-head smoke render")
        outputs = sorted(results.glob("*.mp4"))
        if not outputs or outputs[-1].stat().st_size < 10_000:
            raise RuntimeError(
                "Real CPU neural smoke render produced no playable MP4")
        _run_checked([
            imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error",
            "-nostdin", "-i", str(outputs[-1]), "-map", "0:v:0",
            "-map", "0:a:0", "-f", "null", "-",
        ], code, _environment(), progress, cancelled, timeout=120,
            stage="Decoding real neural test video and audio")
    stamp.write_text(
        "Real SadTalker 256px CPU face + audio inference completed\n",
        encoding="ascii")
    progress(.98, "Real neural CPU model and MP4/audio checks passed")


def install_neural_avatar(progress: Progress, cancelled: Cancelled) -> None:
    """Install a complete CPU neural renderer; retry interrupted work safely."""
    if neural_ready():
        progress(1.0, "Neural talking-head engine already installed")
        return
    if os.name != "nt":
        raise RuntimeError("TTV neural avatar installer currently targets Windows x64")
    root = neural_home()
    root.mkdir(parents=True, exist_ok=True)
    (root / INSTALL_MARKER).unlink(missing_ok=True)
    free = shutil.disk_usage(root).free
    if free < MIN_FREE_DISK_BYTES:
        raise RuntimeError(
            f"Neural avatar installation needs at least 6 GiB free disk space; "
            f"only {free / 1024 ** 3:.1f} GiB is available.")
    from ttv.core.optional_engines import _uv
    uv = _uv(progress, cancelled)
    env = _uv_environment()
    progress(.02, "Installing an isolated Python 3.8 CPU talking-head runtime")
    _run_checked([str(uv), "python", "install", "3.8"],
                 root, env, progress, cancelled, timeout=1800,
                 stage="Installing isolated Python 3.8")
    if not neural_python().is_file():
        _run_checked([str(uv), "venv", "--python", "3.8", str(root / "venv")],
                     root, env, progress, cancelled, timeout=300,
                     stage="Creating isolated neural Python environment")
    progress(.08, "Installing CPU-only PyTorch and image/video libraries")
    _run_checked([
        str(uv), "pip", "install", "--python", str(neural_python()),
        "--index-url", "https://download.pytorch.org/whl/cpu",
        "torch==2.1.2", "torchvision==0.16.2", "torchaudio==2.1.2",
    ], root, env, progress, cancelled, timeout=3600,
        stage="Installing CPU-only PyTorch")
    # SadTalker's 2023 requirements and the current TTV 3.11 environment
    # cannot be mixed: preserve a compatible Python 3.8 dependency set.
    packages = ("setuptools==68.2.2", "wheel==0.41.3") + ENGINE_PACKAGES
    _run_checked([
        str(uv), "pip", "install", "--python", str(neural_python()),
        *packages,
    ], root, env, progress, cancelled, timeout=3600,
        stage="Installing CPU-only facial animation dependencies")
    _prepare_ffmpeg(progress)
    _download_code(root, progress, cancelled)
    code = root / "code"
    for index, model in enumerate(MODEL_ASSETS):
        _check_cancel(cancelled)
        begin = .30 + index * (.58 / len(MODEL_ASSETS))
        progress(begin, f"Preparing verified neural model {index + 1}/{len(MODEL_ASSETS)}")
        _download_resumable(
            model, code,
            lambda fraction, message, begin=begin: progress(
                begin + fraction * (.58 / len(MODEL_ASSETS)), message),
            cancelled)
    _verify_imports(progress, cancelled)
    _verify_real_inference(progress, cancelled)
    (root / INSTALL_MARKER).write_text(
        json.dumps({"source_commit": SADTALKER_COMMIT, "python": "3.8",
                    "device": "cpu", "assets": [m.path for m in MODEL_ASSETS]},
                   indent=2) + "\n",
        encoding="utf-8")
    progress(1.0, "Real neural talking-head engine is installed and CPU-verified")


def verify_existing_neural(progress: Progress, cancelled: Cancelled) -> bool:
    if not neural_ready():
        return False
    root = neural_home()
    stamp = root / ".imports-verified-neural-v1"
    if stamp.is_file():
        return True
    _verify_imports(progress, cancelled)
    stamp.write_text("Isolated CPU neural imports passed\n", encoding="ascii")
    return True


def _normalize_audio(audio: Path, out: Path, progress: Progress, cancelled: Cancelled) -> float:
    import imageio_ffmpeg
    progress(.02, "Decoding your TTV voiceover for neural face animation")
    _run_checked([
        imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error",
        "-nostdin", "-y", "-i", str(audio), "-map", "0:a:0",
        "-vn", "-sn", "-dn", "-ac", "1", "-ar", "16000",
        "-c:a", "pcm_s16le", "-f", "wav", str(out),
    ], out.parent, _environment(), progress, cancelled,
        timeout=1200, stage="Preparing neural narration audio")
    import wave
    with wave.open(str(out), "rb") as wav:
        duration = wav.getnframes() / wav.getframerate()
    if duration < .5 or duration > 12 * 3600:
        raise ValueError("Neural avatar audio must last 0.5 seconds to 12 hours")
    return duration


def _segment_audio(wav: Path, folder: Path, start: float, duration: float,
                   cancelled: Cancelled) -> Path:
    import imageio_ffmpeg
    folder.mkdir(parents=True, exist_ok=True)
    result = folder / "clip.wav"
    length = max(2.5, duration)
    _run_checked([
        imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error",
        "-nostdin", "-y", "-ss", f"{start:.3f}", "-i", str(wav),
        "-af", "apad", "-t", f"{length:.3f}", "-ac", "1",
        "-ar", "16000", "-c:a", "pcm_s16le", "-f", "wav", str(result),
    ], folder, _environment(), lambda *_: None, cancelled,
        timeout=180, stage="Splitting voice audio")
    return result


def _prepare_photo(source: Path, target: Path) -> None:
    from PIL import Image, ImageOps
    with Image.open(source) as image:
        if image.width * image.height > 60_000_000:
            raise ValueError("Portrait exceeds 60 million pixels")
        portrait = ImageOps.exif_transpose(image).convert("RGB")
        # Keep full portrait framing for the neural face detector. Its crop
        # uses learned facial landmarks, not the manual mouth marker.
        portrait.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
        portrait.save(target, "PNG")


def _merge_video(chunks: list[Path], audio: Path, output: Path,
                 duration: float, resolution: int, fps: int,
                 cancelled: Cancelled, progress: Progress) -> None:
    import imageio_ffmpeg
    playlist = output.parent / "segments.txt"
    playlist.write_text(
        "".join("file '" + str(path.resolve()).replace("\\", "/").replace("'", "'\\''")
                + "'\n" for path in chunks),
        encoding="utf-8")
    _run_checked([
        imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error",
        "-nostdin", "-y", "-f", "concat", "-safe", "0",
        "-i", str(playlist), "-i", str(audio),
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", f"fps={fps},scale={resolution}:{resolution}:flags=lanczos",
        "-c:v", "libx264", "-preset", "veryfast", "-threads", "2",
        "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-t", f"{duration:.3f}",
        "-movflags", "+faststart", "-f", "mp4", str(output),
    ], output.parent, _environment(), progress, cancelled,
        timeout=3600, stage="Encoding finished neural talking-avatar MP4")


def render_neural_avatar(
        photo: Path, audio: Path, destination: Path, *,
        resolution: int = 512, fps: int = 20, size: int = 512,
        progress: Progress | None = None, cancelled: Cancelled | None = None) -> Path:
    """Real 3DMM + neural face render with predicted expression/blinks/head pose.

    A separate Python 3.8 process is started per ~8 second segment to ensure
    neural model memory is released before loading the next segment. Runs
    sequentially on CPU, never with other voice models in memory.
    """
    import imageio_ffmpeg
    from ttv.media.avatar_studio import PHOTO_TYPES, AUDIO_TYPES
    photo, audio, destination = Path(photo), Path(audio), Path(destination)
    report = progress or (lambda *_: None)
    stopped = cancelled or (lambda: False)
    if size not in (256, 512) or resolution not in (512, 640, 720) or fps not in (15, 20, 24):
        raise ValueError("Unsupported neural model size, output resolution or FPS")
    if not photo.is_file() or photo.suffix.lower() not in PHOTO_TYPES:
        raise ValueError("Choose an existing portrait")
    if not audio.is_file() or audio.suffix.lower() not in AUDIO_TYPES:
        raise ValueError("Choose an existing voice recording or generated TTV WAV")
    if destination.suffix.lower() != ".mp4":
        raise ValueError("Neural avatar output must be an MP4")
    if destination.exists() or destination.resolve() in (photo.resolve(), audio.resolve()):
        raise FileExistsError("Neural avatar output must be a new file and not an input")
    if not neural_ready():
        raise RuntimeError(
            "Neural avatar models are not ready. Run run_windows.cmd to "
            "automatically install/repair the CPU talking-head engine.")
    _check_cancel(stopped)
    destination.parent.mkdir(parents=True, exist_ok=True)
    work = destination.with_name(destination.name + ".ttv-render")
    signature = {"version": 2, "photo_sha256": _sha256(photo), "audio_sha256": _sha256(audio),
                 "size": size, "resolution": resolution, "fps": fps, "segment_seconds": 8}
    manifest = work / "job.json"
    if work.exists():
        try:
            previous = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise ValueError("The render folder is not a resumable TTV job. Choose another output filename.")
        if previous != signature:
            raise ValueError("Inputs or settings changed since the interrupted render. Choose another output filename.")
        report(.01, "Resuming saved neural sections")
    else:
        work.mkdir()
        manifest.write_text(json.dumps(signature, indent=2), encoding="utf-8")
    prepared_photo = work / "portrait.png"
    prepared_audio = work / "narration.wav"
    _prepare_photo(photo, prepared_photo)
    duration = _normalize_audio(audio, prepared_audio, report, stopped)
    # Eight-second clips avoid keeping a full-vlog frame tensor in RAM.
    # Whole video is assembled after the neural model workers have exited.
    segment_duration = 8.0
    count = math.ceil(duration / segment_duration)
    clips: list[Path] = []
    for index in range(count):
        _check_cancel(stopped)
        start = index * segment_duration
        length = min(segment_duration, duration - start)
        completed = work / f"part_{index:05d}.mp4"
        receipt = completed.with_suffix(".json")
        if completed.is_file() and receipt.is_file():
            try:
                verified = json.loads(receipt.read_text(encoding="utf-8"))
                if completed.stat().st_size > 1000 and verified.get("sha256") == _sha256(completed):
                    clips.append(completed)
                    report(.04 + .82 * ((index + 1) / count),
                           f"Reused saved neural section {index + 1}/{count}")
                    continue
            except (OSError, ValueError):
                pass
        segment = work / f"segment_{index:04d}"
        if segment.exists():
            if segment.resolve().parent != work.resolve():
                raise ValueError("Invalid neural section folder")
            shutil.rmtree(segment)
        wav = _segment_audio(prepared_audio, segment, start, length, stopped)
        result_dir = segment / "result"
        result_dir.mkdir(parents=True)
        report(.04 + .82 * (index / count),
               f"Neural face/head/eye animation: section {index + 1} of {count}")
        cmd = [
            str(neural_python()), "-u",
            str(neural_home() / "code" / "inference.py"),
            "--driven_audio", str(wav),
            "--source_image", str(prepared_photo),
            "--result_dir", str(result_dir),
            "--checkpoint_dir", str(neural_home() / "code" / "checkpoints"),
            "--cpu", "--size", str(size), "--batch_size", "1",
            "--preprocess", "crop",
            "--pose_style", "0", "--expression_scale", "1.0",
        ]
        _run_checked(
            cmd, neural_home() / "code", _environment(),
            lambda fraction, message, index=index: report(
                .04 + .82 * (index / count),
                f"Neural section {index + 1}/{count}: {message[-150:]}"),
            stopped, timeout=7200,
            stage=f"Neural face animation {index + 1}/{count}")
        files = sorted(result_dir.glob("*.mp4"))
        if not files:
            raise RuntimeError(
                "SadTalker neural inference completed without a rendered MP4. "
                "Check that a front-facing human face is detectable.")
        # Exact section lengths prevent frame rounding and padded tail audio
        # from accumulating lip-sync drift over hundreds of sections.
        _run_checked([
            imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error",
            "-nostdin", "-y", "-i", str(files[-1]), "-map", "0:v:0", "-an",
            "-vf", "fps=25,setpts=PTS-STARTPTS", "-t", f"{length:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-threads", "2",
            "-crf", "18", "-pix_fmt", "yuv420p", "-f", "mp4", str(completed),
        ], work, _environment(), report, stopped, timeout=300,
            stage="Saving completed neural section")
        receipt.write_text(json.dumps({"sha256": _sha256(completed)}), encoding="utf-8")
        clips.append(completed)
        if segment.resolve().parent != work.resolve():
            raise ValueError("Invalid neural section folder")
        shutil.rmtree(segment)
        report(.04 + .82 * ((index + 1) / count),
               f"Rendered neural section {index + 1}/{count}")
    output = work / "neural-result.mp4"
    report(.88, "Combining realistic head motion, lip-sync and your voice")
    _merge_video(clips, prepared_audio, output, duration, resolution, fps, stopped, report)
    if not output.is_file() or output.stat().st_size < 10_000:
        raise RuntimeError("Neural renderer created no usable MP4")
    _check_cancel(stopped)
    if destination.exists():
        raise FileExistsError(f"Neural avatar output already exists: {destination}")
    os.replace(output, destination)
    if work.resolve().parent == destination.parent.resolve() and work.name == destination.name + ".ttv-render":
        shutil.rmtree(work)
    report(1.0, f"Neural talking-head video saved: {destination}")
    return destination
