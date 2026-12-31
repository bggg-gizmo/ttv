"""Opt-in CPU engines installed in isolated, app-managed environments.

Kokoro/Piper and the already-built standalone EXE are deliberately untouched.
Chatterbox Nano and OpenVoice V2 run in separate Python processes to prevent
PyTorch version conflicts. No system PATH is required for Python, uv, or FFmpeg.
"""
from __future__ import annotations

from ttv.core.paths import resource_root, worker_path

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable

from ttv.voice.ttv_core import Progress

UV_VERSION = "0.12.20"
UV_URL = f"https://github.com/astral-sh/uv/releases/download/{UV_VERSION}/uv-x86_64-pc-windows-msvc.zip"
UV_SHA256 = "95f9bc30fbb3574d276e28ac4a6de932d25153645853d13da8c21eec3bc88d06"
OPENVOICE_CODE = "https://github.com/myshell-ai/OpenVoice/archive/refs/heads/main.zip"
OPENVOICE_HF = "https://huggingface.co/myshell-ai/OpenVoiceV2/resolve/main/converter"
OPENVOICE_CHECKPOINT_SHA256 = "9652c27e92b6b2a91632590ac9962ef7ae2b712e5c5b7f4c34ec55ee2b37ab9e"

def offline_bundle_root() -> Path:
    """All engines/models embedded in the full offline Windows EXE."""
    root = resource_root()
    return root / "offline"


def _bundled_engine_ready(kind: str) -> bool:
    bundle = offline_bundle_root()
    if not getattr(sys, "frozen", False):
        return False
    if kind == "chatterbox":
        return all((bundle / "nano" / file).is_file()
                   for file in ("t3_nano_v1.safetensors",
                                "s3gen_meanflow.safetensors", "ve.safetensors", "vocab.json"))
    if kind == "openvoice":
        return all((bundle / file).is_file() for file in (
            "openvoice_models/converter/checkpoint.pth",
            "openvoice_models/converter/config.json",
            "openvoice_code/openvoice/api.py"))
    if kind == "ptstyle":
        return _bundled_engine_ready("chatterbox")
    return False


def engine_home() -> Path:
    if os.environ.get("TTV_ENGINE_ROOT"):
        return Path(os.environ["TTV_ENGINE_ROOT"])
    portable = Path(sys.executable).resolve().parent / "engines"
    if getattr(sys, "frozen", False) and portable.is_dir():
        return portable
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share") / "BGGremlinGroup" / "TTV" / "engines"

def python_for(kind: str) -> Path:
    suffix = Path("Scripts/python.exe") if sys.platform == "win32" else Path("bin/python")
    return engine_home() / kind / "venv" / suffix

def engine_ready(kind: str) -> bool:
    if getattr(sys, "frozen", False):
        return _bundled_engine_ready(kind)
    root = engine_home() / kind
    if not python_for(kind).is_file() or not (root / ".ready-v1").is_file():
        return False
    if kind == "openvoice":
        return ((root / "code" / "openvoice" / "api.py").is_file()
                and (root / "models" / "converter" / "checkpoint.pth").is_file()
                and (root / "models" / "converter" / "config.json").is_file())
    if kind in ("chatterbox", "ptstyle"):
        return True
    return False

def verify_engine_runtime(kind: str, progress: Progress,
                          cancelled: Callable[[], bool]) -> None:
    """Prove the isolated interpreter can import its CPU engine dependencies.

    An installation marker alone cannot detect a broken torch wheel, missing
    DLL, or incompatible local source checkout. The validation is performed in
    the actual isolated environment rather than in TTV's PySide6 interpreter.
    """
    if kind not in ("chatterbox", "openvoice", "ptstyle"):
        raise ValueError(f"Unknown CPU engine: {kind}")
    if getattr(sys, "frozen", False):
        if not _bundled_engine_ready(kind):
            raise RuntimeError(f"Frozen {kind} model is unavailable")
        return
    python = python_for(kind)
    if not python.is_file():
        raise RuntimeError(f"{kind} isolated Python interpreter is missing")
    basic = (
        "import torch; "
        "assert torch.version.cuda is None, 'CUDA-enabled torch wheel was installed'; "
        "assert not torch.cuda.is_available(), 'Unexpected CUDA device'; "
        "print('CPU-only torch is importable')"
    )
    if kind == "chatterbox":
        statement = (
            basic + "; import torchaudio, inspect; "
            "from chatterbox.tts_turbo import ChatterboxTurboTTS; "
            "assert 'nano' in inspect.signature(ChatterboxTurboTTS.from_pretrained).parameters; "
            "assert 'nano' in inspect.signature(ChatterboxTurboTTS.from_local).parameters; "
            "print('Chatterbox Nano API is importable')"
        )
    elif kind == "openvoice":
        statement = (
            basic + "; import torchaudio, librosa, soundfile; "
            "from openvoice.api import ToneColorConverter, OpenVoiceBaseClass; "
            "assert callable(ToneColorConverter.extract_se); "
            "print('OpenVoice V2 converter is importable')"
        )
    else:
        statement = basic
    progress(0.94, f"Verifying real {kind} CPU Python imports")
    _run([str(python), "-u", "-c", statement], progress, cancelled,
         _engine_environment(kind), timeout=300)
    if kind == "chatterbox":
        from ttv.voice.voice_discovery import find_nano_models
        config = engine_home() / kind / "local_nano.json"
        local = None
        if config.is_file():
            try:
                local = Path(json.loads(config.read_text(encoding="utf-8"))["folder"])
            except (OSError, KeyError, TypeError, ValueError):
                pass
        if local is not None and find_nano_models(local) == local.resolve():
            return
        # If the model was cached by from_pretrained, ensure at least one
        # complete snapshot is still available; a deleted HF cache is not ready.
        hub = engine_home() / kind / "model-cache" / "hub"
        snapshots = hub / "models--ResembleAI--chatterbox-nano" / "snapshots"
        if not snapshots.is_dir() or not any(find_nano_models(path) == path.resolve()
                                             for path in snapshots.iterdir()
                                             if path.is_dir()):
            raise RuntimeError("Chatterbox Nano model cache missing: rerun setup")


def _verification_stamp(kind: str) -> Path:
    return engine_home() / kind / ".cpu-verified-v1"


def verify_existing_engine(kind: str, progress: Progress,
                           cancelled: Callable[[], bool]) -> bool:
    """Validate an older installation once and remember its verified state."""
    if not engine_ready(kind):
        return False
    if getattr(sys, "frozen", False):
        return True
    stamp = _verification_stamp(kind)
    if stamp.is_file():
        return True
    verify_engine_runtime(kind, progress, cancelled)
    stamp.write_text("CPU imports and model files checked\n", encoding="ascii")
    return True


def _check_cancel(cancelled: Callable[[], bool]):
    if cancelled():
        raise InterruptedError("Engine operation cancelled")

def _download(url: str, output: Path, progress: Progress, cancelled: Callable[[], bool],
              expected_sha256: str | None = None, max_bytes: int = 300 * 1024 * 1024) -> None:
    if output.is_file() and expected_sha256:
        if _sha256(output) == expected_sha256:
            return
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(output.suffix + ".download")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "BGGremlin-TTV/1.1"})
        digest = hashlib.sha256()
        with urllib.request.urlopen(req, timeout=90) as response, temp.open("wb") as f:
            size = int(response.headers.get("Content-Length") or 0)
            if size > max_bytes:
                raise RuntimeError("Download exceeds configured size limit")
            total = 0
            while True:
                _check_cancel(cancelled)
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise RuntimeError("Download exceeds configured size limit")
                f.write(chunk)
                digest.update(chunk)
                progress(min(0.99, total / size) if size else 0.1,
                         f"Downloading {output.name} · {total // (1024 * 1024)} MiB")
            if size and total != size:
                raise RuntimeError(f"Incomplete download: {output.name}")
        if expected_sha256 and digest.hexdigest() != expected_sha256:
            raise RuntimeError(f"Checksum mismatch for {output.name}")
        if temp.stat().st_size < 100:
            raise RuntimeError(f"Download too small: {output.name}")
        temp.replace(output)
    finally:
        temp.unlink(missing_ok=True)

def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

_UNIT = {"kib": 1/1024, "mib": 1, "gib": 1024, "kb": 0.000977, "mb": 1, "gb": 1024}


def _fraction_from(text: str) -> float | None:
    """Turn a worker progress line into a real fraction, or None if it has no numbers.

    Without this, every line reported a constant 0.5 or 0.6, so a progress bar
    jumped to 60% and stayed there for twenty minutes regardless of the step. The
    patterns here are the ones the workers actually print: "step 4 of 22",
    "12 MiB of 94 MiB", and bare percentages.
    """
    import re
    match = re.search(r"(?:step|frame|part|file)\s+(\d+)\s+of\s+(\d+)", text, re.I)
    if match:
        done, total = int(match.group(1)), int(match.group(2))
        return min(1.0, done / total) if total else None
    match = re.search(r"(\d+(?:\.\d+)?)\s*(KiB|MiB|GiB|KB|MB|GB)\s+of\s+"
                      r"(\d+(?:\.\d+)?)\s*(KiB|MiB|GiB|KB|MB|GB)", text, re.I)
    if match:
        done = float(match.group(1)) * _UNIT[match.group(2).lower()]
        total = float(match.group(3)) * _UNIT[match.group(4).lower()]
        return min(1.0, done / total) if total > 0 else None
    match = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
    if match:
        return min(1.0, float(match.group(1)) / 100.0)
    return None


def _process_memory(process):
    if os.name!='nt':return {}
    try:
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(key,ctypes.c_size_t) for key in
                ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage',
                 'QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
        counters=Counters();counters.cb=ctypes.sizeof(counters)
        query=ctypes.WinDLL('psapi',use_last_error=True).GetProcessMemoryInfo
        query.argtypes=[ctypes.c_void_p,ctypes.POINTER(Counters),wintypes.DWORD]
        if query(int(process._handle),ctypes.byref(counters),counters.cb):
            return dict(peak_working_set_bytes=counters.PeakWorkingSetSize,peak_commit_bytes=counters.PeakPagefileUsage)
    except (OSError,AttributeError,ValueError):pass
    return {}


def _run(cmd: list[str], progress: Progress, cancelled: Callable[[], bool],
         environment: dict | None = None, timeout: float = 2400,
         window: tuple[float, float] = (0.0, 1.0),resource_report: bool = False) -> None:
    import time
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, errors="replace", bufsize=1, encoding="utf-8",
                            env=environment, creationflags=flags)
    # Reader thread allows cancellation even when pip/model downloads are silent.
    import threading
    import queue
    lines: queue.Queue[str] = queue.Queue()
    def reader():
        assert proc.stdout is not None
        for line in proc.stdout:
            lines.put(line.strip())
    threading.Thread(target=reader, daemon=True).start()
    start = time.monotonic()
    last: list[str] = []
    measured={};last_sample=0.
    try:
        while proc.poll() is None:
            if resource_report and time.monotonic()-last_sample>=1:
                for key,value in _process_memory(proc).items():measured[key]=max(measured.get(key,0),value)
                last_sample=time.monotonic()
            if cancelled():
                proc.kill()
                raise InterruptedError("Engine operation cancelled")
            if time.monotonic() - start > timeout:
                proc.kill()
                raise TimeoutError("Engine installation/generation timed out")
            try:
                msg = lines.get(timeout=0.2)
                if msg:
                    last.append(msg)
                    last = last[-30:]
                    text = msg.removeprefix("TTV_PROGRESS ")
                    fraction = _fraction_from(text) if msg else None
                    low, high = window
                    if fraction is None:
                        # No numbers in the line: report the window start rather than
                        # inventing movement that does not reflect the work done.
                        progress(low, text)
                    else:
                        progress(low + (high - low) * fraction, text)
            except queue.Empty:
                pass
        while not lines.empty():
            last.append(lines.get_nowait())
        if proc.returncode:
            raise RuntimeError("Subprocess failed (exit " + str(proc.returncode) + "):\n" +
                               "\n".join(last[-15:]))
    finally:
        if resource_report:
            import json
            for key,value in _process_memory(proc).items():measured[key]=max(measured.get(key,0),value)
            progress(0.,'TTV_RESOURCE '+json.dumps(dict(scope='native instruction editor process',
                available=bool(measured),seconds=round(time.monotonic()-start,2),**measured)))
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=10)
        if proc.stdout is not None:
            proc.stdout.close()

def _uv(progress: Progress, cancelled: Callable[[], bool]) -> Path:
    uv = engine_home() / "tools" / ("uv.exe" if os.name == "nt" else "uv")
    if uv.is_file():
        return uv
    if os.name != "nt":
        raise RuntimeError("The optional engine installer currently supports Windows x64 only.")
    archive = uv.parent / "uv.zip"
    progress(0.05, "Installing isolated dependency manager (uv)")
    _download(UV_URL, archive, lambda p, msg: progress(0.05 + p * 0.10, msg),
              cancelled, UV_SHA256, 90 * 1024 * 1024)
    with zipfile.ZipFile(archive) as z:
        matches = [name for name in z.namelist() if name.split("/")[-1].lower() == "uv.exe"]
        if len(matches) != 1:
            raise RuntimeError("Official uv ZIP does not contain exactly one uv.exe")
        info = z.getinfo(matches[0])
        if info.file_size > 50 * 1024 * 1024:
            raise RuntimeError("uv executable is unexpectedly large")
        with z.open(info) as src, uv.open("wb") as dst:
            shutil.copyfileobj(src, dst)
    return uv

def _install_runtime(kind: str, progress: Progress, cancelled: Callable[[], bool]) -> Path:
    uv = _uv(progress, cancelled)
    root = engine_home() / kind
    root.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["UV_PYTHON_INSTALL_DIR"] = str(engine_home() / "tools" / "python")
    env["UV_CACHE_DIR"] = str(engine_home() / "tools" / "uv-cache")
    env["UV_NO_PROGRESS"] = "1"
    progress(0.16, "Checking isolated Python 3.11 installation")
    _run([str(uv), "python", "install", "3.11"], progress, cancelled, env, 900)
    python = python_for(kind)
    if not python.is_file():
        _run([str(uv), "venv", "--python", "3.11", str(root / "venv")],
             progress, cancelled, env, 300)
    if not python.is_file():
        raise RuntimeError("Isolated Python environment was not created")
    return uv

def _extract_openvoice_source(root: Path, progress: Progress, cancelled: Callable[[], bool]):
    code = root / "code"
    if (code / "openvoice" / "api.py").is_file():
        return
    archive = root / "source.zip"
    _download(OPENVOICE_CODE, archive, lambda p, s: progress(.36, s),
              cancelled, max_bytes=40 * 1024 * 1024)
    code.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for member in z.infolist():
            _check_cancel(cancelled)
            name = member.filename
            segments = Path(name.replace("\\", "/")).parts
            if not segments or len(segments) < 2 or member.is_dir():
                continue
            if any(p in ("..", "") for p in segments):
                raise RuntimeError("Unsafe OpenVoice archive path")
            relative = Path(*segments[1:])
            destination = (code / relative).resolve()
            if not destination.is_relative_to(code.resolve()):
                raise RuntimeError("Unsafe OpenVoice archive path")
            if member.file_size > 15 * 1024 * 1024:
                raise RuntimeError("Unexpected large OpenVoice source file")
            destination.parent.mkdir(parents=True, exist_ok=True)
            with z.open(member) as f, destination.open("wb") as out:
                shutil.copyfileobj(f, out)
    if not (code / "openvoice" / "api.py").is_file():
        raise RuntimeError("OpenVoice source download missing openvoice/api.py")

def install_engine(kind: str, progress: Progress, cancelled: Callable[[], bool],
                   voice_source: Path | None = None) -> None:
    if getattr(sys, "frozen", False):
        if _bundled_engine_ready(kind):
            progress(1.0, f"{kind} is embedded and offline-ready")
            return
        raise RuntimeError("Incomplete full-offline EXE: rebuild on Windows with build_windows.cmd")
    if kind not in ("chatterbox", "openvoice", "ptstyle"):
        raise ValueError(f"Unknown optional engine: {kind}")
    if engine_ready(kind):
        progress(1.0, f"{kind} already installed")
        return
    root = engine_home() / kind
    root.mkdir(parents=True, exist_ok=True)
    from ttv.voice.voice_discovery import (choose_voice_source, find_chatterbox_code,
                                 find_openvoice_code, find_openvoice_converter,
                                 find_nano_models)
    source = Path(voice_source).expanduser().resolve() if voice_source is not None else choose_voice_source()
    # Markers are written only after all imports and model checks succeed.
    # Preserve existing model files and runtime for a safe repair/retry.
    (root / ".ready-v1").unlink(missing_ok=True)
    _verification_stamp(kind).unlink(missing_ok=True)
    uv = _install_runtime(kind, progress, cancelled)
    python = python_for(kind)
    env = os.environ.copy()
    env["UV_PYTHON_INSTALL_DIR"] = str(engine_home() / "tools" / "python")
    env["UV_CACHE_DIR"] = str(engine_home() / "tools" / "uv-cache")
    env["UV_NO_PROGRESS"] = "1"
    def pip(*packages: str, index: str | None = None, no_deps: bool = False):
        command = [str(uv), "pip", "install", "--python", str(python)]
        if no_deps:
            command.append("--no-deps")
        if index:
            command += ["--index-url", index]
        command += list(packages)
        _run(command, progress, cancelled, env)

    progress(.28, "Installing CPU-only PyTorch runtime (large download)")
    if kind == "ptstyle":
        pip("torch==2.5.1", index="https://download.pytorch.org/whl/cpu")
        pip("numpy==1.26.4")
    elif kind == "chatterbox":
        pip("torch==2.6.0", "torchaudio==2.6.0",
            index="https://download.pytorch.org/whl/cpu")
        progress(.48, "Installing Chatterbox Nano and speech dependencies")
        # Avoid CUDA builds and a Git executable dependency from the upstream
        # project's VCS-pinned Perth entry. Install its source ZIP ourselves.
        local_chatterbox = find_chatterbox_code(source)
        if local_chatterbox:
            progress(.45, f"Reusing existing local Chatterbox source: {local_chatterbox}")
            try:
                pip(str(local_chatterbox), no_deps=True)
            except RuntimeError as error:
                progress(.47, f"Local Chatterbox setup was incompatible ({error}); "
                              "using the tested pinned CPU source")
                local_chatterbox = None
        if not local_chatterbox:
            pip("https://github.com/resemble-ai/chatterbox/archive/5de7a54aa4e5e2baadb0182dde554908b48b85c2.zip", no_deps=True)
        pip("numpy==1.26.4", "librosa==0.11.0", "s3tokenizer",
            "transformers==5.2.0", "diffusers==0.29.0",
            "conformer==0.3.2", "safetensors==0.5.3",
            "spacy-pkuseg", "pykakasi==2.3.0", "pyloudnorm",
            "omegaconf", "soundfile", "huggingface-hub", "setuptools<81")
        pip("resemble-perth==1.0.1")
        local_nano = find_nano_models(source)
        config_path = root / "local_nano.json"
        if local_nano:
            progress(.73, f"Reusing existing local Chatterbox Nano weights: {local_nano}")
            config_path.write_text(json.dumps({"folder": str(local_nano)}), encoding="utf-8")
        else:
            config_path.unlink(missing_ok=True)
            progress(.75, "Downloading and caching the Nano model")
        script = embedded_worker_path()
        env.update(_engine_environment(kind))
        try:
            _run([str(python), "-u", str(script), "prefetch", "chatterbox"],
                 lambda p, s: progress(.8, s), cancelled, env, timeout=3600)
        except RuntimeError:
            if not local_chatterbox:
                raise
            # A local checkout may have changed its Turbo/Nano APIs. Preserve
            # the original source and retry in the isolated environment with
            # the known compatible pinned version.
            progress(.83, "Local Chatterbox API incompatible; retrying pinned Nano source")
            pip("https://github.com/resemble-ai/chatterbox/archive/5de7a54aa4e5e2baadb0182dde554908b48b85c2.zip", no_deps=True)
            _run([str(python), "-u", str(script), "prefetch", "chatterbox"],
                 lambda p, s: progress(.9, s), cancelled, env, timeout=3600)
    else:
        pip("torch==2.5.1", "torchaudio==2.5.1",
            index="https://download.pytorch.org/whl/cpu")
        progress(.45, "Installing OpenVoice V2 inference libraries")
        pip("numpy==1.26.4", "librosa==0.10.2.post1", "soundfile",
            "pydub", "eng_to_ipa", "inflect", "Unidecode",
            "pypinyin", "cn2an", "jieba", "langid", "scipy")
        local_openvoice = find_openvoice_code(source)
        if local_openvoice:
            progress(.52, f"Reusing existing local OpenVoice source: {local_openvoice}")
            destination = root / "code" / "openvoice"
            destination.parent.mkdir(parents=True, exist_ok=True)
            if not (destination / "api.py").is_file():
                shutil.copytree(local_openvoice / "openvoice", destination,
                                dirs_exist_ok=True)
        else:
            _extract_openvoice_source(root, progress, cancelled)
        model = root / "models" / "converter"
        local_converter = find_openvoice_converter(source)
        if local_converter:
            progress(.67, f"Reusing verified OpenVoice checkpoint: {local_converter}")
            model.mkdir(parents=True, exist_ok=True)
            for filename in ("config.json", "checkpoint.pth"):
                destination = model / filename
                original = local_converter / filename
                if not destination.is_file() or (filename == "checkpoint.pth" and
                        _sha256(destination) != OPENVOICE_CHECKPOINT_SHA256):
                    shutil.copy2(original, destination)
        else:
            progress(.65, "Downloading OpenVoice V2 CPU converter checkpoint")
            _download(OPENVOICE_HF + "/config.json", model / "config.json",
                      lambda p, s: progress(.68, s), cancelled, max_bytes=1024 * 1024)
            _download(OPENVOICE_HF + "/checkpoint.pth", model / "checkpoint.pth",
                      lambda p, s: progress(.7 + p * .27, s), cancelled,
                      expected_sha256=OPENVOICE_CHECKPOINT_SHA256, max_bytes=250 * 1024 * 1024)
        if _sha256(model / "checkpoint.pth") != OPENVOICE_CHECKPOINT_SHA256:
            raise RuntimeError("OpenVoice checkpoint failed SHA256 verification")
        if not (root / "code" / "openvoice" / "api.py").is_file():
            raise RuntimeError("OpenVoice module is missing after installation.")
    verify_engine_runtime(kind, progress, cancelled)
    (root / ".ready-v1").write_text("installed\n", encoding="ascii")
    _verification_stamp(kind).write_text(
        "CPU imports and model files checked\n", encoding="ascii")
    progress(1.0, f"{kind.title()} CPU runtime installed and verified")

def _engine_environment(kind: str) -> dict:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    if getattr(sys, "frozen", False):
        env["HF_HUB_OFFLINE"] = "1"
        env["TRANSFORMERS_OFFLINE"] = "1"
        env["HF_HUB_DISABLE_TELEMETRY"] = "1"
        env["TTV_FULL_OFFLINE"] = "1"
        env["TTV_OFFLINE_BUNDLE_ROOT"] = str(offline_bundle_root())
    env["CUDA_VISIBLE_DEVICES"] = "-1"
    env["HF_HOME"] = str(engine_home() / kind / "model-cache")
    env["HF_HUB_CACHE"] = str(engine_home() / kind / "model-cache" / "hub")
    env["OMP_NUM_THREADS"] = str(min(8, os.cpu_count() or 4))
    if kind == "chatterbox" and not getattr(sys, "frozen", False):
        config = engine_home() / "chatterbox" / "local_nano.json"
        if config.is_file():
            try:
                from ttv.voice.voice_discovery import find_nano_models
                source_dir = Path(json.loads(config.read_text(encoding="utf-8"))["folder"])
                if find_nano_models(source_dir) == source_dir.resolve():
                    env["TTV_NANO_LOCAL_MODEL"] = str(source_dir.resolve())
            except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
                pass
    env["PYTHONUNBUFFERED"] = "1"
    if kind == "openvoice":
        env["PYTHONPATH"] = str(
            offline_bundle_root() / "openvoice_code"
            if getattr(sys, "frozen", False)
            else engine_home() / kind / "code"
        )
    return env

def embedded_worker_path() -> Path:
    bundle = resource_root()
    return worker_path("voice")

def _worker_command(kind: str, command: str, request: Path) -> list[str]:
    if getattr(sys, "frozen", False):
        # Spawn the SAME portable EXE, not system Python or a downloaded runtime.
        return [sys.executable, "--ttv-worker", command, str(request)]
    return [str(python_for(kind)), "-u", str(embedded_worker_path()), command, str(request)]


def normalise_reference(reference: Path, destination: Path, progress: Progress,
                        cancelled: Callable[[], bool], *, min_seconds: float = 0.5,
                        start_seconds: float = 0.0, duration_seconds: float = 20.0) -> None:
    """Extract only the first audio stream to a 20-second mono 24 kHz WAV.

    MP4 video is never processed as frames or copied into the profile library.
    The bundled FFmpeg binary is used, so no system FFmpeg installation or GPU
    is required. MP4 can be large because only a short audio sample is decoded.
    """
    reference = Path(reference)
    destination = Path(destination)
    import math
    if (not math.isfinite(start_seconds) or not math.isfinite(duration_seconds)
            or not 0 <= start_seconds <= 86400 or not .5 <= duration_seconds <= 20):
        raise ValueError("Choose a valid reference start time and a 0.5–20 second excerpt")
    if reference.resolve() == destination.resolve():
        raise ValueError("Reference conversion output must not replace the original recording")
    suffix = reference.suffix.lower()
    if suffix not in (".wav", ".mp3", ".flac", ".ogg", ".m4a", ".mp4"):
        raise ValueError("Reference audio must be WAV, MP3, MP4, FLAC, OGG or M4A.")
    if not reference.is_file():
        raise ValueError("Reference recording does not exist")
    size = reference.stat().st_size
    maximum = 4 * 1024 * 1024 * 1024 if suffix == ".mp4" else 80 * 1024 * 1024
    if size < 1000 or size > maximum:
        raise ValueError("Reference recording must be at least 1 KB; "
                         "audio is limited to 80 MB and MP4 to 4 GB")
    if cancelled():
        raise InterruptedError("Voice reference conversion cancelled")
    import imageio_ffmpeg
    progress(.1, f"Preparing reference · start {start_seconds:g}s · length {duration_seconds:g}s")
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        _run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error",
              "-nostdin", "-y", "-ss", str(start_seconds), "-i", str(reference), "-map", "0:a:0",
              "-vn", "-sn", "-dn", "-t", str(duration_seconds), "-ac", "1",
              "-ar", "24000", "-c:a", "pcm_s16le", "-f", "wav",
              str(destination)],
             progress, cancelled, timeout=180)
        if cancelled():
            raise InterruptedError("Voice reference conversion cancelled")
        import wave
        with wave.open(str(destination), "rb") as audio:
            duration = audio.getnframes() / audio.getframerate()
        if duration <= min_seconds:
            raise ValueError(f"Reference recording needs more than {min_seconds:g} seconds of speech")
    except Exception:
        destination.unlink(missing_ok=True)
        raise

from ttv.core.render_guard import serialized

@serialized
def run_engine(kind: str, text: str, reference: Path, target: Path, speed: float,
               progress: Progress, cancelled: Callable[[], bool],
               base_audio: Path | None = None, reference_start: float = 0,
               reference_duration: float = 20) -> None:
    if not engine_ready(kind):
        raise RuntimeError(f"{kind} is not installed; run run_windows.cmd to prepare all CPU engines, or use the voice engine installer.")
    with tempfile.TemporaryDirectory(prefix="ttv-voice-ref-") as d:
        prepared = Path(d) / "reference.wav"
        normalise_reference(reference, prepared, progress, cancelled,
                            min_seconds=5.0 if kind == "chatterbox" else 0.5,
                            start_seconds=reference_start, duration_seconds=reference_duration)
        payload = {"kind": kind, "text": text, "reference": str(prepared),
                   "output": str(target), "speed": speed,
                   "base_audio": str(base_audio) if base_audio else None,
                   "models": str(
                       offline_bundle_root() / "openvoice_models"
                       if getattr(sys, "frozen", False) and kind == "openvoice"
                       else engine_home() / kind / "models")}
        request = Path(d) / "request.json"
        request.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        _run(_worker_command(kind, "generate", request),
             progress, cancelled, _engine_environment(kind), timeout=7 * 86400)
    if not target.is_file() or target.stat().st_size < 5000:
        raise RuntimeError(f"{kind} did not create a usable WAV file")


def pt_style_environment() -> tuple[Path, str]:
    """Use embedded CPU PyTorch in the full-offline EXE when packaged."""
    if getattr(sys, "frozen", False):
        if _bundled_engine_ready("ptstyle"):
            return Path(sys.executable), "ptstyle"
        raise RuntimeError("Embedded CPU PyTorch unavailable; full-offline build is incomplete.")
    for kind in ("chatterbox", "openvoice", "ptstyle"):
        if engine_ready(kind):
            return python_for(kind), kind
    raise RuntimeError("Install the Kokoro PT import runtime first.")


def import_kokoro_pt(source: Path, progress: Progress,
                     cancelled: Callable[[], bool]) -> Path:
    """Convert a trusted Kokoro voicepack to an inert .npy style array.

    PyTorch weights_only=True prevents arbitrary pickle-object deserialization.
    The source .pt is read-only and never moved/deleted.
    """
    import re
    from ttv.voice.ttv_core import imported_style_root
    if source.suffix.lower() != ".pt" or not source.is_file():
        raise ValueError("Choose an existing Kokoro .pt voicepack.")
    if source.stat().st_size > 8 * 1024 * 1024:
        raise ValueError("Voicepack exceeds 8 MiB; expected a 510×1×256 Kokoro style.")
    name = re.sub(r"[^a-z0-9_]+", "_", source.stem.lower()).strip("_")
    if not re.fullmatch(r"[ab][fm]_[a-z0-9_]+", name):
        raise ValueError("Kokoro voice filenames must begin af_, am_, bf_ or bm_.")
    target = imported_style_root() / (name + ".npy")
    python, kind = pt_style_environment()
    with tempfile.TemporaryDirectory(prefix="ttv-pt-") as temp:
        request = Path(temp) / "import.json"
        staging = Path(temp) / "style.npy"
        request.write_text(json.dumps({"source": str(source), "target": str(staging)}),
                           encoding="utf-8")
        progress(.15, "Checking and converting Kokoro .pt voicepack")
        _run(_worker_command(kind, "import_style", request),
             progress, cancelled, _engine_environment(kind), timeout=300)
        import numpy as np
        arr = np.load(staging, allow_pickle=False)
        if (arr.ndim != 3 or arr.shape[1:] != (1, 256)
                or not 128 <= arr.shape[0] <= 1024
                or not np.isfinite(arr).all()):
            raise ValueError("This .pt does not contain a valid Kokoro style.")
        target.parent.mkdir(parents=True, exist_ok=True)
        staging.replace(target)
    progress(1.0, f"Imported Kokoro PT voice: {name}")
    return target
