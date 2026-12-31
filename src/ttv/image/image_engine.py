"""Local CPU image-to-image runtime, isolated from the voice engines."""
from __future__ import annotations

from ttv.core.paths import worker_path

import json
import os
from pathlib import Path
import sys
import tempfile

MODEL_ID = "Lykon/dreamshaper-8"
MODEL_REVISION = "a7e52b98680b1ba8ff7bce97c7f9f2e2e5337917"
MODEL_URL = "https://huggingface.co/Lykon/dreamshaper-8"


def image_home() -> Path:
    from ttv.core.optional_engines import engine_home
    return engine_home() / "image-studio"


def image_python() -> Path:
    portable = image_home() / "python" / "python.exe"
    if portable.is_file():
        return portable
    return image_home() / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def image_ready(model_dir=None) -> bool:
    root = image_home()
    if model_dir is not None:
        folder=Path(model_dir)
        from ttv.image.instruction_edit_backend import identify, installed
        identifier=identify(folder)
        if identifier:return installed(identifier)
        return (image_python().is_file() and (folder/'model_index.json').is_file()
                and all(any((folder/component).glob('*.safetensors'))
                        for component in ('unet','text_encoder','vae')))
    return (image_python().is_file() and (root / ".ready-v1").is_file()
            and (root / "model/unet/diffusion_pytorch_model.fp16.safetensors").is_file()
            and (root / "model/text_encoder/model.fp16.safetensors").is_file()
            and (root / "model/vae/diffusion_pytorch_model.fp16.safetensors").is_file())


def _peft_ok() -> bool:
    """diffusers 0.35.1 refuses to import below peft 0.17, so the pin must match the wheel."""
    site = image_python().parent.parent / "Lib/site-packages"
    return bool(list(site.glob("peft-0.17.*.dist-info")) or list(site.glob("peft-0.1[89]*.dist-info"))
                or list(site.glob("peft-0.[2-9]*.dist-info")))


def _environment() -> dict:
    env = os.environ.copy()
    root = image_home()
    env.update({"CUDA_VISIBLE_DEVICES": "-1", "OMP_NUM_THREADS": "4", "MKL_NUM_THREADS": "4",
                "TOKENIZERS_PARALLELISM": "false", "PYTHONUNBUFFERED": "1",
                "HF_HOME": str(root / "download-cache"),
                "UV_PYTHON_INSTALL_DIR": str(root.parent / "tools/python"),
                "UV_CACHE_DIR": str(root.parent / "tools/uv-cache"), "UV_NO_PROGRESS": "1"})
    windows = Path(env.get("SystemRoot", "C:/Windows"))
    env["PATH"] = os.pathsep.join((str(image_python().parent), str(windows / "System32"), str(windows)))
    env["PYTHONFAULTHANDLER"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


_HF_COMPAT = '''"""Compatibility shim written by the TTV image engine.

diffusers 0.35.1 imports is_offline_mode from the top level of huggingface_hub,
but the huggingface_hub pinned for transformers 4.44.2 does not export it there.
sitecustomize is imported automatically for every interpreter that loads
site-packages, so defining the missing function here fixes the engine for both
the source build and the frozen EXE without changing a version pin.
"""
import os

_TRUE = {"1", "true", "yes", "on"}


def _install():
    try:
        import huggingface_hub
    except Exception:
        return
    if hasattr(huggingface_hub, "is_offline_mode"):
        return

    def is_offline_mode():
        for name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
            value = os.environ.get(name)
            if value and str(value).strip().lower() in _TRUE:
                return True
        return False

    huggingface_hub.is_offline_mode = is_offline_mode
    utils = getattr(huggingface_hub, "utils", None)
    if utils is not None and not hasattr(utils, "is_offline_mode"):
        utils.is_offline_mode = is_offline_mode


_install()
'''


def _ensure_hf_compat() -> None:
    """Keep the huggingface_hub/diffusers import shim present in the engine venv."""
    site = image_python().parent.parent / "Lib" / "site-packages"
    if not site.is_dir():
        return
    target = site / "sitecustomize.py"
    try:
        if target.is_file() and "is_offline_mode" in target.read_text(encoding="utf-8", errors="replace"):
            return
        target.write_text(_HF_COMPAT, encoding="utf-8")
    except OSError:
        pass


def progress_tee(log_path: Path, progress=None):
    """Wrap a progress callback so each update is also appended to a log file.

    The GUI job swallows the worker's output, which leaves nothing to inspect while
    a render is in progress: no step count, no seed, no way to tell a slow step from
    a stuck process. Writing the same lines to a dated log makes progress observable
    without changing anything the UI shows.
    """
    newline = chr(10)
    highest = 0.0

    def report(fraction: float, message: str) -> None:
        nonlocal highest
        highest = max(highest, min(1., float(fraction)))
        fraction = highest
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            from datetime import datetime as _dt
            line = f"{_dt.now():%Y-%m-%d %H:%M:%S} {float(fraction):.3f} {message}" + newline
            with open(log_path, "a", encoding="utf-8") as handle:
                handle.write(line)
        except OSError:
            pass
        if progress is not None:
            progress(fraction, message)
    return report


from ttv.core.render_guard import serialized

@serialized
def _worker(mode: str, request: dict, progress, cancelled) -> None:
    from ttv.core.optional_engines import _run
    _ensure_hf_compat()
    root = image_home()
    (root / "jobs").mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="image-", dir=root / "jobs") as temp:
        # Copy the worker out of the frozen bundle before running it. A PyInstaller
        # onefile puts _MEIPASS on sys.path[0], so a worker executed from there
        # imports the *bundled* transformers instead of the engine venv's, and the
        # bundled 5.x transformers cannot run against the venv's huggingface_hub.
        # Running it from the job directory keeps every import inside the engine venv.
        bundled = worker_path("image")
        script = Path(temp) / "image_worker.py"
        script.write_text(bundled.read_text(encoding="utf-8"), encoding="utf-8")
        if request.get('preview_interval') and not request.get('preview_dir'):
            request=dict(request,preview_dir=str(Path(temp)/'previews'))
        job = Path(temp) / "request.json"
        job.write_text(json.dumps(request), encoding="utf-8")
        # The job directory is temporary, so a failure leaves nothing to inspect.
        # Archive the request where it survives, next to the progress log.
        try:
            archive = root / "jobs" / "last-request.json"
            archive.parent.mkdir(parents=True, exist_ok=True)
            archive.write_text(json.dumps(request, indent=2), encoding="utf-8")
        except OSError:
            pass
        env = _environment()
        if mode != "prepare":
            env.update({"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"})
        from datetime import datetime as _dt
        log_path = root / "logs" / f"image-{_dt.now():%Y%m%d}.log"
        tee = progress_tee(log_path, progress)
        tee(0.0, f"{mode}: {request.get('prompt', '')[:160]}")
        def worker_progress(fraction, message):
            if mode != "prepare":
                if "denoising step" in message:
                    fraction = .15 + .8 * fraction
                elif "Loading pipeline components" in message:
                    fraction *= .15
                elif "Saved all" in message:
                    fraction = 1.
                else:
                    fraction = 0.
            tee(fraction, message)
        _run([str(image_python()), "-u", str(script), mode, str(job)], worker_progress,
             cancelled, env, timeout=7200)
        tee(1., "Image task finished")


def install_image_engine(progress, cancelled) -> None:
    from ttv.core.optional_engines import _uv, _run
    if image_ready():
        if not _peft_ok():
            _run([str(_uv(progress, cancelled)), "pip", "install", "--python", str(image_python()),
                  "peft==0.17.1"], progress, cancelled, _environment(), timeout=1800)
        progress(1.0, "Local image model is ready")
        return
    root = image_home()
    root.mkdir(parents=True, exist_ok=True)
    uv = _uv(progress, cancelled)
    env = _environment()
    progress(.02, "Preparing isolated Python 3.11 for image editing")
    _run([str(uv), "python", "install", "3.11"], progress, cancelled, env, timeout=1800)
    if not image_python().is_file():
        _run([str(uv), "venv", "--python", "3.11", str(root / "venv")], progress, cancelled, env)
    progress(.10, "Installing CPU-only image inference libraries")
    _run([str(uv), "pip", "install", "--python", str(image_python()), "--index-url",
          "https://download.pytorch.org/whl/cpu", "torch==2.6.0"], progress, cancelled, env,
         timeout=3600)
    _run([str(uv), "pip", "install", "--python", str(image_python()),
          "diffusers==0.31.0", "transformers==4.44.2", "accelerate==1.10.1",
          "huggingface-hub==0.34.4", "safetensors==0.5.3", "numpy==1.26.4",
          "Pillow==11.3.0", "peft==0.17.1", "httpx==0.28.1"], progress, cancelled, env, timeout=3600)
    progress(.4, "Preparing the local DreamShaper 8 model")
    _worker("prepare", {"model_id": MODEL_ID, "revision": MODEL_REVISION,
                        "model_dir": str(root / "model")}, progress, cancelled)
    (root / ".ready-v1").write_text(json.dumps({"model": MODEL_ID, "revision": MODEL_REVISION,
        "device": "cpu", "smoke_test": "real image-to-image passed", "optional_safety_checker": False}),
        encoding="utf-8")
    progress(1.0, "Image model installed and tested on CPU")


def _ffmpeg() -> Path | None:
    """Reuse a bundled FFmpeg (the avatar engine ships one) instead of downloading another."""
    from ttv.core.optional_engines import engine_home
    for candidate in (engine_home() / "sadtalker" / "tools" / "ffmpeg.exe",
                      engine_home() / "sadtalker" / "ffmpeg" / "bin" / "ffmpeg.exe",
                      engine_home() / "tools" / "ffmpeg.exe"):
        if candidate.is_file():
            return candidate
    import shutil
    found = shutil.which("ffmpeg")
    return Path(found) if found else None


def unremember_image(source: Path | None, gif: Path, prompt: str, negative: str, strength: float,
                     steps: int, guidance: float, seed: int, max_edge: int, fps: int, progress,
                     cancelled, *, model_dir: Path | None = None, lora: Path | None = None,
                     lora_scale: float = 1., scheduler: str = "dpmpp2m",
                     photo: bool = False, width: int | None = None,
                     height: int | None = None, frames: int = 8,
                     method: str = "capture", depth: float = 0.5) -> None:
    """Render once, keep every denoising step, and save the reversed sequence as a GIF."""
    if not image_ready(model_dir):
        raise RuntimeError("Install the local image model first")
    gif = Path(gif)
    if gif.exists() or gif.with_suffix(".json").exists() or gif.with_suffix(".mp4").exists():
        raise ValueError("Choose a new output filename")
    if gif.suffix.lower() != ".gif":
        raise ValueError("Save the unremembering sequence as GIF")
    if source is not None and not Path(source).is_file():
        raise ValueError("Choose an existing source image")
    if not prompt.strip():
        raise ValueError("Describe the image you want")
    if not 2 <= steps <= 60 or not 1 <= guidance <= 15 or not 2 <= fps <= 30:
        raise ValueError("Frames, guidance or playback speed are outside the supported range")
    if max_edge not in (256, 384, 512, 768) or seed < -1 or seed > 2**31 - 1:
        raise ValueError("Invalid image size or seed")
    if model_dir and not (Path(model_dir) / "model_index.json").is_file():
        raise ValueError("Choose a local SD 1.5 Diffusers model folder with model_index.json")
    if lora and (not Path(lora).is_file() or Path(lora).suffix.lower() != ".safetensors"):
        raise ValueError("Choose a local SD 1.5 LoRA .safetensors file")
    if scheduler=='lcm' and not lora:raise ValueError('LCM sampling requires a compatible LoRA adapter')
    gif.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = _ffmpeg()
    _worker("unremember", {"source": str(source) if source else None, "gif": str(gif),
        "output": str(gif.with_name(gif.stem + ".png")),
        "frames_dir": str(gif.with_name(gif.stem + "-frames")),
        "prompt": prompt, "negative": negative, "strength": strength, "steps": steps,
        "guidance": guidance, "seed": seed, "max_edge": max_edge, "fps": fps,
        "width": width, "height": height, "frames": frames, "method": method, "depth": depth,
        "ffmpeg": str(ffmpeg) if ffmpeg else None,
        "model_dir": str(model_dir or image_home() / "model"),
        "lora": str(lora) if lora else None, "lora_scale": lora_scale,
        "scheduler": scheduler, "photo": bool(photo)}, progress, cancelled)
    if not gif.is_file() or gif.stat().st_size < 100:
        raise RuntimeError("The image engine did not produce a GIF")


def _check_size(width: int | None, height: int | None) -> tuple[int | None, int | None]:
    """Aspect presets must stay inside what a 4-core CPU can actually render."""
    if width is None and height is None:
        return None, None
    width, height = int(width or 512), int(height or 512)
    for value in (width, height):
        if not 64 <= value <= 1024 or value % 8:
            raise ValueError("Image size must be 64–1024 px and a multiple of 8")
    if width * height > 786_432:
        raise ValueError("Image area is too large for CPU inference (max 786,432 px)")
    return width, height


def generate_image(source: Path | None, output: Path, prompt: str, negative: str, strength: float,
                   steps: int, guidance: float, seed: int, max_edge: int, progress, cancelled,
                   *, model_dir: Path | None = None, lora: Path | None = None,
                   lora_scale: float = 1., width: int | None = None,
                   height: int | None = None, scheduler: str = "dpmpp2m",
                   photo: bool = False, image_guidance: float = 1.5, count: int = 1, embeddings: list | None = None,
                   save_metadata: bool = False, mask: Path | None = None,
                   mask_blur: float = 0., cpu_threads: int | None = None,
                   preview_interval: int = 0, save_intermediates: bool = False,
                   adapters: list | None = None, outpaint: dict | None = None,
                   preserve_subject: bool = True,focus_mask: bool = False) -> None:
    if not 1 <= count <= 6:
        raise ValueError("Choose 1–6 images")
    from ttv.image.instruction_edit_backend import identify as identify_edit, generate as generate_edit
    if model_dir and identify_edit(model_dir):
        if source is None:raise ValueError('The selected instruction editor requires a source image')
        if outpaint or lora or adapters or embeddings:
            raise ValueError('The selected instruction editor does not support SD outpaint controls, LoRAs or embeddings; use a pullback edit for wider framing')
        if preview_interval or save_intermediates:
            raise ValueError('Intermediate previews are not implemented for this native editor')
        width,height=_check_size(width,height);width,height=width or max_edge,height or max_edge
        if preserve_subject:
            prompt='Preserve the reference subject identity and composition except for changes explicitly requested. '+prompt
        generate_edit(source,output,prompt,negative,steps,guidance,seed,width,height,count,progress,cancelled,
                      model_dir_path=Path(model_dir),save_metadata=save_metadata,cpu_threads=cpu_threads,mask=mask,mask_blur=mask_blur,focus_mask=focus_mask)
        return
    from ttv.image.flux_backend import is_flux_model
    if focus_mask:raise ValueError('Focused selected-area editing is available for Mage only')
    if model_dir and is_flux_model(Path(model_dir)):
        if mask or outpaint:raise ValueError('Masked editing requires a compatible SD 1.5 model; FLUX masking is not implemented')
        if preview_interval or save_intermediates:raise ValueError('Intermediate previews are not implemented for the FLUX CPU backend')
        if not prompt.strip():raise ValueError("Describe the FLUX image or edit")
        if lora or adapters or embeddings:raise ValueError("SD 1.5 LoRAs and embeddings are not compatible with FLUX.2 Klein")
        width,height=_check_size(width,height)
        width,height=width or max_edge,height or max_edge
        if width%16 or height%16:raise ValueError("FLUX image dimensions must be multiples of 16")
        if source and Path(source).resolve()==Path(output).resolve():raise ValueError("Choose a new output filename")
        if Path(output).suffix.lower()!=".png":raise ValueError("Save FLUX images as PNG")
        if seed < -1 or seed > 2**31-1:raise ValueError("Invalid FLUX seed")
        from ttv.image.flux_backend import generate as generate_flux
        generate_flux(source,output,prompt,negative,seed,width,height,count,progress,cancelled,
                      model_dir_path=Path(model_dir),steps=steps,save_metadata=save_metadata,cpu_threads=cpu_threads)
        return
    if not image_ready(model_dir):
        raise RuntimeError("Install the local image model first")
    source, output = Path(source) if source is not None else None, Path(output)
    from ttv.image.image_worker import sampler_name
    sampler_name(scheduler)
    if source is not None and not source.is_file():
        raise ValueError("Choose an existing source image")
    if mask or outpaint:
        if source is None or (mask and not Path(mask).is_file()):raise ValueError('Masked editing requires a source image and an existing mask')
        if mask and outpaint:raise ValueError('Choose mask editing or canvas expansion, not both')
        config=json.loads((Path(model_dir or image_home()/'model')/'model_index.json').read_text())
        if config.get('_class_name') not in ('StableDiffusionPipeline','StableDiffusionImg2ImgPipeline','StableDiffusionInpaintPipeline'):
            raise ValueError('Choose a compatible SD 1.5 pipeline for masked editing')
        if not 0<=float(mask_blur)<=64:raise ValueError('Mask feather must be between 0 and 64 pixels')
    if cpu_threads is not None and not 1<=int(cpu_threads)<=max(1,os.cpu_count() or 1):raise ValueError('Invalid CPU thread allocation')
    if not 0<=int(preview_interval)<=60:raise ValueError('Preview interval must be between 0 and 60')
    if save_intermediates and not preview_interval:preview_interval=1
    if output.exists() or output.with_suffix(".json").exists() or (source and source.resolve() == output.resolve()):
        raise ValueError("Choose a new output filename")
    if output.suffix.lower() != ".png":
        raise ValueError("Save edited images as PNG")
    if not prompt.strip():
        raise ValueError("Describe the edit you want")
    if not .1 <= strength <= .95 or not 1 <= steps <= 60 or not 0 <= guidance <= 15:
        raise ValueError("Image settings are outside the supported range")
    width, height = _check_size(width, height)
    if outpaint:
        from ttv.image.image_worker import prepare_source,outpaint_canvas
        outpaint_canvas(prepare_source(source,max_edge,width,height),outpaint)
    if width is None and max_edge not in (256, 384, 512, 640, 768):
        raise ValueError("Invalid image size or seed")
    if seed < -1 or seed > 2**31 - 1:
        raise ValueError("Invalid image size or seed")
    if model_dir and not (Path(model_dir) / "model_index.json").is_file():
        raise ValueError("Choose a local SD 1.5 Diffusers model folder with model_index.json")
    model_config=json.loads((Path(model_dir)/'model_index.json').read_text(encoding='utf-8')) if model_dir else {}
    if model_config.get('_class_name')=='StableDiffusionInpaintPipeline' and not (mask or outpaint):
        raise ValueError('The selected inpainting model requires masked editing or canvas expansion')
    if lora and (not Path(lora).is_file() or Path(lora).suffix.lower() != ".safetensors"):
        raise ValueError("Choose a local SD 1.5 LoRA .safetensors file")
    from ttv.image.image_worker import normalize_adapters
    selected_adapters=normalize_adapters(lora,lora_scale,adapters)
    if selected_adapters:
        from ttv.image.image_capabilities import describe
        if not describe(None,model_dir or image_home()/'model')['lora']:
            raise ValueError('The selected model does not support SD 1.5 LoRA adapters')
    if scheduler=='lcm' and not selected_adapters:raise ValueError('LCM sampling requires a compatible LoRA adapter')
    if not 0 <= lora_scale <= 2:
        raise ValueError("LoRA weight must be between 0 and 2")
    output.parent.mkdir(parents=True, exist_ok=True)
    _worker("generate", {"source": str(source) if source else None, "output": str(output),
        "prompt": prompt, "negative": negative, "strength": strength, "steps": steps,
        "guidance": guidance, "seed": seed, "max_edge": max_edge,
        "width": width, "height": height,
        "model_dir": str(model_dir or image_home() / "model"),
        "lora": str(lora) if lora else None, "lora_scale": lora_scale,
        "adapters": list(adapters or []),
        "scheduler": scheduler, "photo": bool(photo), "image_guidance": image_guidance,
        "count": count,"embeddings": embeddings or [],"save_metadata":save_metadata,
        "mask":str(mask) if mask else None,"mask_blur":float(mask_blur),"cpu_threads":cpu_threads,
        "outpaint":dict(outpaint) if outpaint else None,
        "preview_interval":int(preview_interval),
        "preview_dir":str(output.with_name(output.stem+'-intermediates')) if save_intermediates else None,
        "save_intermediates":bool(save_intermediates)}, progress, cancelled)
    if not output.is_file() or output.stat().st_size < 100:
        raise RuntimeError("The image engine did not produce an output")
