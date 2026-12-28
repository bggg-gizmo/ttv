"""CPU-only local image-to-image worker; invoked by Image Studio's isolated Python."""
from __future__ import annotations

import json
import os
from pathlib import Path
import secrets
import subprocess
import sys


def _available_memory_gib() -> float:
    """Free physical memory, without adding a psutil dependency to the worker."""
    try:
        import ctypes

        class _Memory(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong),
                        ("total", ctypes.c_ulonglong), ("avail", ctypes.c_ulonglong),
                        ("total_page", ctypes.c_ulonglong), ("avail_page", ctypes.c_ulonglong),
                        ("total_virtual", ctypes.c_ulonglong), ("avail_virtual", ctypes.c_ulonglong),
                        ("avail_extended", ctypes.c_ulonglong)]

        memory = _Memory()
        memory.length = ctypes.sizeof(_Memory)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
            return memory.avail / (1024 ** 3)
    except Exception:
        pass
    try:
        with open("/proc/meminfo", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / (1024 ** 2)
    except Exception:
        pass
    return 8.0


def report(message):
    print("TTV_PROGRESS " + message, flush=True)


# Default negatives. Photographic work needs the illustration/CGI pull suppressed,
# but the style library depends on illustration being reachable, so the photo
# vocabulary only applies when the request asks for it.
QUALITY_NEGATIVE = "lowres, blurry, jpeg artifacts, deformed, extra limbs, watermark, text"
PHOTO_NEGATIVE = ("cartoon, illustration, painting, anime, 3d render, cgi, plastic skin, "
                  "airbrushed, doll-like, distorted face, extra limbs, watermark, text")


def default_negative(request):
    """The caller's own negative wins; otherwise fall back per mode."""
    negative = (request.get("negative") or "").strip()
    if negative:
        return negative
    return PHOTO_NEGATIVE if request.get("photo") else QUALITY_NEGATIVE


def sampler_name(name):
    name=(name or 'dpmpp2m').lower()
    if name not in ('dpmpp2m','euler','euler_a','euler-ancestral','uncanny','lcm','turbo'):
        raise ValueError('Unknown image sampler: '+name)
    return name


def apply_scheduler(pipeline, name):
    """Swap the sampler for one render; the loaded pipeline is reused.

    dpmpp2m is the photographic default (sharp, DreamShaper 8's intended solver).
    euler_a is kept because low-step Euler Ancestral is exactly what gives the
    uncanny old-SD look; removing it would remove a look, not a bug.
    """
    name = sampler_name(name)
    try:
        from diffusers import (DPMSolverMultistepScheduler, EulerAncestralDiscreteScheduler,
                               EulerDiscreteScheduler)
        base = getattr(pipeline, "_ttv_base_config", None) or dict(pipeline.scheduler.config)
        if name in ("euler_a", "euler-ancestral", "uncanny"):
            pipeline.scheduler = EulerAncestralDiscreteScheduler.from_config(base)
        elif name == "euler":
            pipeline.scheduler = EulerDiscreteScheduler.from_config(base)
        elif name in ("lcm", "turbo"):
            # Latent Consistency: a few steps instead of twenty, at the cost of
            # fine detail. Requires the LCM-LoRA adapter and a low guidance scale.
            from diffusers import LCMScheduler
            pipeline.scheduler = LCMScheduler.from_config(base)
        else:
            pipeline.scheduler = DPMSolverMultistepScheduler.from_config(
                base, use_karras_sigmas=True, algorithm_type="dpmsolver++")
        report(f"Sampler: {pipeline.scheduler.__class__.__name__}")
    except Exception as error:
        raise RuntimeError(f'Could not apply the selected {name} sampler: {error}') from error


def load_pipeline(model_dir, editing=True, masked=False, threads=None):
    import torch
    from diffusers import StableDiffusionImg2ImgPipeline, StableDiffusionPipeline, StableDiffusionInstructPix2PixPipeline
    assert torch.version.cuda is None, "A CPU-only PyTorch build is required"
    # Use every logical core but one, so the UI thread stays responsive. The old
    # hardcoded 4 left half of an 8-thread CPU idle during every render.
    threads = int(threads) if threads is not None else max(2, min(7, (os.cpu_count() or 4) - 1))
    if not 1<=threads<=max(1,os.cpu_count() or 1):raise ValueError('Invalid CPU thread allocation')
    torch.set_num_threads(threads)
    report(f"CPU inference on {threads} threads")
    report(f"Loading {Path(model_dir).name} locally on CPU")
    config = json.loads((Path(model_dir) / "model_index.json").read_text(encoding="utf-8"))
    instruct = config.get("_class_name") == "StableDiffusionInstructPix2PixPipeline"
    dedicated_inpaint = config.get('_class_name') == 'StableDiffusionInpaintPipeline'
    if dedicated_inpaint and not masked:
        raise ValueError('The selected inpainting model requires masked editing or canvas expansion')
    if instruct and not editing:
        raise ValueError("InstructPix2Pix needs a source image. Select Image → image.")
    pipeline_class = StableDiffusionInstructPix2PixPipeline if instruct else (StableDiffusionImg2ImgPipeline if editing else StableDiffusionPipeline)
    if masked:
        if instruct:raise ValueError('InstructPix2Pix does not support this mask workflow')
        from diffusers import StableDiffusionInpaintPipeline
        pipeline_class=StableDiffusionInpaintPipeline
    variant = {"variant": "fp16"} if (Path(model_dir) / "unet/diffusion_pytorch_model.fp16.safetensors").is_file() else {}
    pipeline = pipeline_class.from_pretrained(
        model_dir, torch_dtype=torch.float32, **variant, use_safetensors=True,
        local_files_only=True, safety_checker=None, feature_extractor=None,
        requires_safety_checker=False, low_cpu_mem_usage=True,
    ).to("cpu")
    # Attention slicing is a memory saver that costs speed. Keep it only on
    # genuinely small machines; with several GB spare the default is faster.
    available_gib = _available_memory_gib()
    if available_gib < 6:
        pipeline.enable_attention_slicing("max")
        report(f"Attention slicing on (only {available_gib:.1f} GiB free)")
    else:
        report(f"Attention slicing off ({available_gib:.1f} GiB free)")
    pipeline.enable_vae_slicing()
    # Remember the checkpoint's own scheduler config so per-render swaps always
    # start from a valid base instead of layering one solver's config on another.
    pipeline._ttv_base_config = dict(pipeline.scheduler.config)
    apply_scheduler(pipeline, "dpmpp2m")
    pipeline.enable_vae_tiling()
    pipeline.set_progress_bar_config(disable=True)
    return pipeline


def prepare_source(source, edge, width=None, height=None):
    from PIL import Image, ImageOps
    with Image.open(source) as opened:
        if opened.width * opened.height > 60_000_000:
            raise ValueError("Source image exceeds 60 million pixels")
        image = ImageOps.exif_transpose(opened).convert("RGB")
    if width and height:
        return ImageOps.fit(image, (int(width), int(height)), Image.Resampling.LANCZOS)
    scale = min(1., edge / max(image.size))
    size = tuple(max(64, int(d * scale) // 8 * 8) for d in image.size)
    return image.resize(size, Image.Resampling.LANCZOS)


def normalize_adapters(lora=None, lora_scale=1., adapters=None):
    """Resolve an explicit SD adapter stack; reject omissions and duplicates."""
    import math
    entries = ([dict(file=str(lora), scale=lora_scale)] if lora else []) + list(adapters or [])
    if len(entries) > 4:
        raise ValueError('Use at most four LoRA adapters per render')
    result = []
    seen = set()
    for entry in entries:
        path = Path(entry.get('file') or '')
        if path.suffix.lower() != '.safetensors' or not path.is_file():
            raise ValueError('Choose an existing LoRA .safetensors file')
        key = os.path.normcase(str(path.resolve()))
        if key in seen:
            raise ValueError('The same LoRA cannot appear twice in the adapter stack')
        scale = float(entry.get('scale', 1.))
        if not math.isfinite(scale) or not 0 <= scale <= 2:
            raise ValueError('Each LoRA weight must be between 0 and 2')
        result.append(dict(file=str(path.resolve()), scale=scale))
        seen.add(key)
    return result


def outpaint_canvas(image, margins):
    """Pad a prepared source and mask only the new canvas; never alter the input."""
    from PIL import Image, ImageOps
    values = [int(margins.get(side, 0)) for side in ('left', 'top', 'right', 'bottom')]
    if any(value < 0 or value > 512 or value % 8 for value in values) or not any(values):
        raise ValueError('Outpainting needs a nonzero margin; use 0–512 pixels in multiples of 8')
    left, top, right, bottom = values
    width, height = image.width + left + right, image.height + top + bottom
    if width > 1024 or height > 1024 or width*height > 786432:
        raise ValueError('Expanded canvas exceeds the CPU image limit; reduce source dimensions or margins')
    canvas = ImageOps.expand(image.convert('RGB'), border=tuple(values), fill=(127,127,127))
    mask = Image.new('L', (width,height), 255)
    mask.paste(0, (left,top,left+image.width,top+image.height))
    return canvas, mask


def configure_adapters(pipe, request):
    """Apply every requested adapter and weight to the reused pipeline."""
    entries = normalize_adapters(request.get('lora'), request.get('lora_scale', 1.), request.get('adapters'))
    files = tuple(entry['file'] for entry in entries)
    previous = getattr(pipe, '_ttv_adapter_files', ())
    if files != previous:
        if previous:
            pipe.unload_lora_weights()
        from safetensors.torch import load_file
        for index, entry in enumerate(entries):
            report('Loading SD 1.5 adapter ' + Path(entry['file']).name)
            pipe.load_lora_weights(load_file(entry['file'], device='cpu'),
                                   adapter_name='local' if index == 0 else f'local_{index}')
        pipe._ttv_adapter_files = files
    if entries:
        names = ['local' if i == 0 else f'local_{i}' for i in range(len(entries))]
        weights = [entry['scale'] for entry in entries]
        pipe.set_adapters(names, adapter_weights=weights)
        print('TTV_ADAPTERS ' + json.dumps([dict(name=name, file=Path(entry['file']).name, scale=entry['scale'])
                                          for name, entry in zip(names, entries)]), flush=True)


def render(request, pipeline=None):
    from PIL import Image, ImageOps
    import torch
    source = Path(request["source"]) if request.get("source") else None
    if request.get('outpaint') and not source:
        raise ValueError('Canvas expansion requires a source image')
    output = Path(request["output"])
    if output.exists() or output.with_suffix(".json").exists() or (source and output.resolve() == source.resolve()):
        raise ValueError("Output must be a new file")
    edge = int(request.get("max_edge", 512))
    if source:
        image = prepare_source(source, edge, request.get("width"), request.get("height"))
        if request.get('outpaint'):
            image, outpaint_mask = outpaint_canvas(image,request['outpaint'])
        width, height = image.size
        inputs = {"image": image, "strength": float(request.get("strength", .35))}
        report(f"Editing source {source.name} at {width}×{height}; change strength {inputs['strength']:.2f}")
    else:
        width = int(request.get("width") or edge)
        height = int(request.get("height") or edge)
        inputs = {"width": width, "height": height}
    seed = int(request.get("seed", -1))
    seed = secrets.randbelow(2**31) if seed < 0 else seed
    print('TTV_IMAGE_INFO '+json.dumps(dict(seed=seed,output=str(output))),flush=True)
    pipe = pipeline or load_pipeline(request["model_dir"], editing=bool(source),masked=bool(request.get('mask') or request.get('outpaint')),threads=request.get('cpu_threads'))
    mask_image=outpaint_mask if request.get('outpaint') else None
    if request.get('mask') or request.get('outpaint'):
        from PIL import ImageFilter
        if request.get('mask'):
            with Image.open(request['mask']) as mask:
                if mask.width*mask.height>60_000_000:raise ValueError('Mask exceeds 60 million pixels')
                mask_image=ImageOps.fit(ImageOps.exif_transpose(mask).convert('L'),image.size,Image.Resampling.NEAREST)
        if request.get('mask_blur'):mask_image=mask_image.filter(ImageFilter.GaussianBlur(float(request['mask_blur'])))
        inputs['mask_image']=mask_image
        inputs.update(width=width,height=height)
    if request.get("embeddings") and not getattr(pipe,"_ttv_embeddings",False):
        for embedding in request["embeddings"]:
            report("Loading textual inversion "+embedding["token"])
            pipe.load_textual_inversion(embedding["file"],token=embedding["token"],local_files_only=True)
        pipe._ttv_embeddings=True
    instruct = pipe.__class__.__name__ == "StableDiffusionInstructPix2PixPipeline"
    if instruct:
        if not source:
            raise ValueError("InstructPix2Pix requires a source image")
        inputs.pop("strength", None)
        inputs["image_guidance_scale"] = float(request.get("image_guidance", 1.5))
    apply_scheduler(pipe, request.get("scheduler"))
    # The callback names the total so the UI can compute a real fraction.
    steps = int(request.get("steps", 20))
    strength = float(request.get("strength", .35))
    if source and not instruct:
        import math
        steps = max(steps, math.ceil(1 / strength))
    total = max(1, int(steps * strength)) if source and not instruct else steps
    configure_adapters(pipe, request)
    def step_callback(pipe, step, timestep, callback_kwargs):
        batch_index = int(request.get("_batch_index", 0))
        batch_count = int(request.get("_batch_count", 1))
        report(f"Generating image {batch_index + 1}/{batch_count} · denoising step {batch_index * total + step + 1} of {batch_count * total}")
        interval=int(request.get('preview_interval',0))
        if interval and (step+1)%interval==0 and callback_kwargs.get('latents') is not None:
            preview=_decode_latents(pipe,callback_kwargs['latents'])
            folder=Path(request['preview_dir']);folder.mkdir(parents=True,exist_ok=True)
            path=folder/(f'image-{batch_index+1:02d}-step-{step+1:03d}.png' if request.get('save_intermediates') else 'latest.png')
            temporary=path.with_suffix('.partial');preview.save(temporary,format='PNG');temporary.replace(path)
            print('TTV_PREVIEW '+str(path),flush=True)
        return callback_kwargs
    import inspect
    modern = "callback_on_step_end" in inspect.signature(pipe.__call__).parameters
    callbacks = {"callback_on_step_end": step_callback} if modern else {"callback": lambda step,t,latents: step_callback(pipe,step,t,{'latents':latents}) , "callback_steps": 1}
    result = pipe(prompt=request["prompt"], negative_prompt=default_negative(request),
        **inputs,
        num_inference_steps=steps,
        guidance_scale=float(request.get("guidance", 7)),
        generator=torch.Generator(device="cpu").manual_seed(seed),
        **callbacks).images[0]
    if mask_image is not None:
        result=Image.composite(result.convert('RGB'),image,mask_image)
    partial = output.with_name(output.name + ".partial")
    try:
        result.save(partial, format="PNG")
        if output.exists():
            raise FileExistsError("The output filename is already in use")
        partial.replace(output)
    finally:
        partial.unlink(missing_ok=True)
    settings = {key: value for key, value in request.items() if key not in ("source", "model_dir")}
    settings.update({"seed": seed, "width": width, "height": height,
                     "effective_steps": total, "steps": steps,
                     "model": request["model_dir"], "device": "cpu",
                     "mode": "image-to-image" if source else "text-to-image"})
    if request.get("save_metadata",False):
        output.with_suffix(".json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
    report(f"Saved image · seed {seed}")


def report_memory():
    try:
        if os.name=='nt':
            import ctypes
            from ctypes import wintypes
            class Counters(ctypes.Structure):
                _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(name,ctypes.c_size_t) for name in
                    ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage',
                     'QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
            counters=Counters();counters.cb=ctypes.sizeof(counters)
            kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.GetCurrentProcess.restype=ctypes.c_void_p
            query=ctypes.WinDLL('psapi',use_last_error=True).GetProcessMemoryInfo
            query.argtypes=[ctypes.c_void_p,ctypes.POINTER(Counters),wintypes.DWORD]
            if not query(kernel.GetCurrentProcess(),ctypes.byref(counters),counters.cb):raise ctypes.WinError(ctypes.get_last_error())
            metrics=dict(peak_working_set_bytes=counters.PeakWorkingSetSize,working_set_bytes=counters.WorkingSetSize,page_faults=counters.PageFaultCount)
        else:
            import resource,sys
            metrics=dict(peak_working_set_bytes=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)))
        print('TTV_RESOURCE '+json.dumps(dict(scope='image inference worker process',**metrics)),flush=True)
    except Exception as error:print('TTV_RESOURCE '+json.dumps(dict(available=False,error=type(error).__name__)),flush=True)


def render_batch(request):
    count = int(request.get("count", 1))
    if not 1 <= count <= 6:
        raise ValueError("Choose 1–6 images")
    first = Path(request["output"])
    outputs = [first if i == 0 else first.with_name(f"{first.stem}-{i+1:02d}.png") for i in range(count)]
    if any(p.exists() or p.with_suffix(".json").exists() for p in outputs):
        raise FileExistsError("A batch output filename is already in use")
    pipeline = load_pipeline(request["model_dir"], editing=bool(request.get("source")),masked=bool(request.get('mask') or request.get('outpaint')),threads=request.get('cpu_threads'))
    seed = int(request.get("seed", -1))
    seed = secrets.randbelow(2**31 - count) if seed < 0 else seed
    for i, path in enumerate(outputs):
        report(f"Batch image {i+1} of {count}")
        render(dict(request, output=str(path), seed=(seed+i) % (2**31), _batch_index=i, _batch_count=count), pipeline)
    report(f"Saved all {count} images")
    report_memory()


def _decode_latents(pipe, latents):
    """Turn a captured latent back into a viewable frame (one VAE decode per step)."""
    import torch
    with torch.no_grad():
        tensor = pipe.vae.decode(latents / pipe.vae.config.scaling_factor, return_dict=False)[0]
        return pipe.image_processor.postprocess(tensor, output_type="pil")[0]


def write_gif(frames, path, fps):
    from PIL import Image
    if not frames:
        raise ValueError("No frames were produced")
    delay = max(20, int(1000 / max(1, int(fps))))
    first, rest = frames[0].convert("RGB"), [frame.convert("RGB") for frame in frames[1:]]
    first.save(path, format="GIF", save_all=True, append_images=rest, duration=delay,
               loop=0, optimize=False, disposal=2)


def render_unremembering(request, pipeline=None):
    """Render an image, keep every denoising step, and replay them backwards into noise."""
    from PIL import Image, ImageOps
    import torch
    source = Path(request["source"]) if request.get("source") else None
    gif, final_png = Path(request["gif"]), Path(request["output"])
    frames_dir = Path(request["frames_dir"])
    if gif.exists() or final_png.exists() or gif.with_suffix(".json").exists():
        raise ValueError("Output must be a new file")
    if gif.suffix.lower() != ".gif":
        raise ValueError("Unremembering sequences are saved as GIF")
    edge = int(request.get("max_edge", 512))
    steps = int(request.get("steps", 20))
    seed = int(request.get("seed", -1))
    seed = secrets.randbelow(2**31) if seed < 0 else seed
    pipe = pipeline or load_pipeline(request["model_dir"], editing=bool(source))
    apply_scheduler(pipe, request.get("scheduler"))
    captured: list = []

    def step_callback(_pipe, step, _timestep, kwargs):
        captured.append(kwargs["latents"].detach().clone())
        report(f"Captured denoising step {step + 1} of {steps}")
        return kwargs

    if source:
        with Image.open(source) as opened:
            if opened.width * opened.height > 60_000_000:
                raise ValueError("Source image exceeds 60 million pixels")
            image = ImageOps.exif_transpose(opened).convert("RGB")
        image.thumbnail((edge, edge), Image.Resampling.LANCZOS)
        width, height = max(64, image.width // 8 * 8), max(64, image.height // 8 * 8)
        image = image.resize((width, height), Image.Resampling.LANCZOS)
        inputs = {"image": image, "strength": float(request.get("strength", .5))}
    else:
        width = int(request.get("width") or edge)
        height = int(request.get("height") or edge)
        inputs = {"width": width, "height": height}
    if request.get("lora"):
        from safetensors.torch import load_file
        report("Loading local SD 1.5 LoRA adapter")
        pipe.load_lora_weights(load_file(request["lora"], device="cpu"), adapter_name="local")
        pipe.set_adapters("local", adapter_weights=float(request.get("lora_scale", 1.)))
    # One render, no second pass. Its own denoising trace is the memory; img2img was
    # the wrong tool because it redraws the picture and the picture drifts.
    result = pipe(prompt=request["prompt"], negative_prompt=default_negative(request), **inputs,
        num_inference_steps=steps, guidance_scale=float(request.get("guidance", 7)),
        generator=torch.Generator(device="cpu").manual_seed(seed),
        callback_on_step_end=step_callback).images[0]
    final_png.parent.mkdir(parents=True, exist_ok=True)
    result.save(final_png, format="PNG")
    frames_dir.mkdir(parents=True, exist_ok=True)
    # Reversed, the earliest steps are unborn noise, which is what made the sequence
    # read as shards. depth picks how far back into the trace to go: the steps where
    # the picture exists, so the whole GIF is the photograph losing its grip.
    depth = float(request.get("depth") or 0.5)
    depth = min(0.95, max(0.1, depth))
    keep = max(2, int(round(len(captured) * depth))) if captured else 0
    trace = captured[-keep:] if keep else []
    ordered = list(reversed(trace[:-1])) if len(trace) > 1 else []
    frames, total = [result], len(ordered)
    for index, latents in enumerate(ordered):
        report(f"Unremembering frame {index + 2} of {total + 1}")
        frame = _decode_latents(pipe, latents)
        frame.save(frames_dir / f"frame_{index + 1:03d}.png", format="PNG")
        frames.append(frame)
    write_gif(frames, gif, request.get("fps", 8))
    mp4 = None
    ffmpeg = request.get("ffmpeg")
    if ffmpeg and Path(ffmpeg).is_file() and len(frames) > 1:
        mp4 = gif.with_suffix(".mp4")
        command = [str(ffmpeg), "-y", "-loglevel", "error", "-framerate", str(int(request.get("fps", 8))),
                   "-i", str(frames_dir / "frame_%03d.png"), "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                   "-pix_fmt", "yuv420p", str(mp4)]
        if subprocess.run(command, capture_output=True).returncode != 0:
            mp4 = None
    settings = {key: value for key, value in request.items() if key not in ("source", "model_dir", "ffmpeg")}
    settings.update({"seed": seed, "width": width, "height": height, "frames": len(frames),
                     "trace_depth": depth, "steps_captured": len(captured),
                     "model": request["model_dir"], "device": "cpu", "mode": "unremembering-photograph",
                     "gif": str(gif), "mp4": str(mp4) if mp4 else None})
    gif.with_suffix(".json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
    report(f"Saved {len(frames)}-frame unremembering GIF · seed {seed}")


def render_forgetting_ladder(request, pipeline=None):
    """The second unremembering method: complete renders at descending step counts.

    Same seed each pass, so the scene stays put; what changes is how many steps the
    model had to work with. The sharpest memory comes first and the faintest last,
    which reads as a face being remembered less and less rather than a dissolve.
    """
    from PIL import Image, ImageOps
    import torch

    source = Path(request["source"]) if request.get("source") else None
    gif, final_png = Path(request["gif"]), Path(request["output"])
    frames_dir = Path(request["frames_dir"])
    if gif.exists() or final_png.exists() or gif.with_suffix(".json").exists():
        raise ValueError("Output must be a new file")
    if gif.suffix.lower() != ".gif":
        raise ValueError("Unremembering sequences are saved as GIF")

    edge = int(request.get("max_edge", 512))
    fps = int(request.get("fps", 8))
    top_steps = max(4, int(request.get("steps", 20)))
    frames_wanted = max(2, int(request.get("frames", 8)))
    seed = int(request.get("seed", -1))
    seed = secrets.randbelow(2**31) if seed < 0 else seed

    floor = 4
    if top_steps <= floor + 1:
        ladder = [top_steps, floor]
    else:
        span = top_steps - floor
        ladder = sorted({max(floor, round(top_steps - span * index / max(1, frames_wanted - 1)))
                         for index in range(frames_wanted)}, reverse=True)

    pipe = pipeline or load_pipeline(request["model_dir"], editing=bool(source))
    apply_scheduler(pipe, request.get("scheduler"))
    if request.get("lora"):
        from safetensors.torch import load_file
        report("Loading local SD 1.5 LoRA adapter")
        pipe.load_lora_weights(load_file(request["lora"], device="cpu"), adapter_name="local")
        pipe.set_adapters("local", adapter_weights=float(request.get("lora_scale", 1.)))

    if source:
        with Image.open(source) as opened:
            image = ImageOps.exif_transpose(opened).convert("RGB")
        image.thumbnail((edge, edge), Image.Resampling.LANCZOS)
        width, height = max(64, image.width // 8 * 8), max(64, image.height // 8 * 8)
        image = image.resize((width, height), Image.Resampling.LANCZOS)
        inputs = {"image": image, "strength": float(request.get("strength", .5))}
    else:
        width = int(request.get("width") or edge)
        height = int(request.get("height") or edge)
        inputs = {"width": width, "height": height}

    frames_dir.mkdir(parents=True, exist_ok=True)
    final_png.parent.mkdir(parents=True, exist_ok=True)
    frames = []
    for index, step_count in enumerate(ladder):
        report(f"Fading memory · {step_count} steps · frame {index + 1} of {len(ladder)}")
        result = pipe(prompt=request["prompt"], negative_prompt=default_negative(request),
                      **inputs, num_inference_steps=step_count,
                      guidance_scale=float(request.get("guidance", 7)),
                      generator=torch.Generator(device="cpu").manual_seed(seed)).images[0]
        result.save(frames_dir / f"frame_{index + 1:03d}.png", format="PNG")
        frames.append(result)
    if not frames:
        raise RuntimeError("No frames were produced")
    frames[0].save(final_png, format="PNG")
    write_gif(frames, gif, fps)
    write_sequence_meta(request, gif, frames, width, height, seed,
                        extra={"step_ladder": ladder, "method": "fading-memory"})


def render_drift_chain(request, pipeline=None):
    """The third method: one photograph, each frame rendered from the last.

    The ladder re-rolls the composition because every rung starts from noise. Here
    frame N is image-to-image of frame N-1 with a rising change strength, so the
    picture stays the same picture while detail, symmetry and identity erode - the
    effect of a memory being re-remembered wrong, rather than three different photos.
    """
    from PIL import Image, ImageOps
    import torch

    source = Path(request["source"]) if request.get("source") else None
    gif, final_png = Path(request["gif"]), Path(request["output"])
    frames_dir = Path(request["frames_dir"])
    if gif.exists() or final_png.exists() or gif.with_suffix(".json").exists():
        raise ValueError("Output must be a new file")

    edge = int(request.get("max_edge", 512))
    fps = int(request.get("fps", 8))
    frames_wanted = max(2, int(request.get("frames", 6)))
    base_steps = max(4, int(request.get("steps", 12)))
    seed = int(request.get("seed", -1))
    seed = secrets.randbelow(2**31) if seed < 0 else seed

    if source:
        pipe = pipeline or load_pipeline(request["model_dir"], editing=True)
    else:
        pipe = pipeline or load_pipeline(request["model_dir"], editing=False)
    apply_scheduler(pipe, request.get("scheduler"))
    if request.get("lora"):
        from safetensors.torch import load_file
        report("Loading local SD 1.5 LoRA adapter")
        pipe.load_lora_weights(load_file(request["lora"], device="cpu"), adapter_name="local")
        pipe.set_adapters("local", adapter_weights=float(request.get("lora_scale", 1.)))

    if source:
        with Image.open(source) as opened:
            image = ImageOps.exif_transpose(opened).convert("RGB")
        image.thumbnail((edge, edge), Image.Resampling.LANCZOS)
        width, height = max(64, image.width // 8 * 8), max(64, image.height // 8 * 8)
        frame = image.resize((width, height), Image.Resampling.LANCZOS)
    else:
        width = int(request.get("width") or edge)
        height = int(request.get("height") or edge)
        report("Rendering the starting photograph")
        frame = pipe(prompt=request["prompt"], negative_prompt=default_negative(request),
                     width=width, height=height, num_inference_steps=base_steps,
                     guidance_scale=float(request.get("guidance", 7)),
                     generator=torch.Generator(device="cpu").manual_seed(seed)).images[0]
        # The chain needs the editing pipeline, built from the same components so the
        # LoRA and sampler carry over; handing a frame to the wrong pipeline class is
        # what made this method fail outright.
        from diffusers import StableDiffusionImg2ImgPipeline
        pipe = StableDiffusionImg2ImgPipeline.from_pipe(pipe)
        apply_scheduler(pipe, request.get("scheduler"))
    frame = frame.convert("RGB")

    frames_dir.mkdir(parents=True, exist_ok=True)
    final_png.parent.mkdir(parents=True, exist_ok=True)
    frames = [frame]
    frame.save(frames_dir / "frame_001.png", format="PNG")

    # Rising change strength: each pass remembers the previous one a little less.
    low, high = 0.12, 0.55
    for index in range(1, frames_wanted):
        strength = low + (high - low) * index / max(1, frames_wanted - 1)
        report(f"Remembering less · frame {index + 1} of {frames_wanted} · strength {strength:.2f}")
        frame = pipe(prompt=request["prompt"], negative_prompt=default_negative(request),
                     image=frame, strength=strength,
                     num_inference_steps=max(4, int(base_steps * strength)),
                     guidance_scale=float(request.get("guidance", 7)),
                     generator=torch.Generator(device="cpu").manual_seed(seed + index)).images[0]
        frame.save(frames_dir / f"frame_{index + 1:03d}.png", format="PNG")
        frames.append(frame)

    frames[0].save(final_png, format="PNG")
    write_gif(frames, gif, fps)
    write_sequence_meta(request, gif, frames, width, height, seed, extra={"method": "drift-chain"})


def write_sequence_meta(request, gif, frames, width, height, seed, extra=None):
    """Record what produced a sequence, beside the GIF, including any mp4."""
    mp4 = None
    ffmpeg = request.get("ffmpeg")
    if ffmpeg and Path(ffmpeg).is_file() and len(frames) > 1:
        mp4 = gif.with_suffix(".mp4")
        command = [str(ffmpeg), "-y", "-loglevel", "error", "-framerate", str(int(request.get("fps", 8))),
                   "-i", str(Path(request["frames_dir"]) / "frame_%03d.png"),
                   "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p", str(mp4)]
        if subprocess.run(command, capture_output=True).returncode != 0:
            mp4 = None
    settings = {key: value for key, value in request.items()
                if key not in ("source", "model_dir", "ffmpeg")}
    settings.update({"seed": seed, "width": width, "height": height, "frames": len(frames),
                     "model": request["model_dir"], "device": "cpu",
                     "mode": "unremembering-photograph", "gif": str(gif),
                     "mp4": str(mp4) if mp4 else None})
    settings.update(extra or {})
    gif.with_suffix(".json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
    report(f"Saved {len(frames)}-frame unremembering GIF · seed {seed}")


def import_checkpoint(request):
    import torch
    from diffusers import StableDiffusionPipeline
    target=Path(request["model_dir"])
    if target.exists():raise FileExistsError("A pipeline with this name already exists")
    report("Reading local safetensors checkpoint and bundled pipeline configuration")
    pipe=StableDiffusionPipeline.from_single_file(request["checkpoint"],config=request["config_dir"],
            local_files_only=True,torch_dtype=torch.float16,use_safetensors=True,safety_checker=None,requires_safety_checker=False)
    report("Saving self-contained Diffusers pipeline")
    pipe.save_pretrained(target,safe_serialization=True,variant="fp16")
    report("Safetensors pipeline import complete")


def prepare(request):
    from huggingface_hub import snapshot_download
    from PIL import Image
    root = Path(request["model_dir"])
    report("Downloading pinned DreamShaper 8 weights")
    snapshot_download(repo_id=request["model_id"], revision=request["revision"], local_dir=root,
        allow_patterns=["model_index.json", "README.md", "unet/config.json",
            "unet/diffusion_pytorch_model.fp16.safetensors", "vae/config.json",
            "vae/diffusion_pytorch_model.fp16.safetensors", "text_encoder/config.json",
            "text_encoder/model.fp16.safetensors", "tokenizer/*", "scheduler/*"], max_workers=2)
    os.environ.update({"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"})
    report("Testing real image-to-image inference offline")
    sample = root.parent / "image-smoke-input.png"
    output = root.parent / "image-smoke-output.png"
    Image.linear_gradient("L").resize((256, 256)).convert("RGB").save(sample)
    output.unlink(missing_ok=True)
    output.with_suffix(".json").unlink(missing_ok=True)
    render({"source": str(sample), "output": str(output), "model_dir": str(root),
        "prompt": "a small watercolor landscape with green hills and a blue sky",
        "negative": "", "steps": 4, "strength": .75, "guidance": 6, "seed": 42, "max_edge": 384})
    with Image.open(output) as result:
        result.verify()
    report("Real CPU image-to-image verification passed")


if __name__ == "__main__":
    request = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    if sys.argv[1] == "prepare":
        prepare(request)
    elif sys.argv[1] == "import-checkpoint":
        import_checkpoint(request)
    elif sys.argv[1] == "generate":
        render_batch(request)
    elif sys.argv[1] == "unremember":
        # Two methods, chosen by the caller: captured denoising steps played back
        # reversed, or complete renders at descending step counts.
        method = str(request.get("method", "capture")).lower()
        if method in ("ladder", "fading-memory", "fading"):
            render_forgetting_ladder(request)
        elif method in ("drift", "drift-chain", "chain"):
            render_drift_chain(request)
        else:
            render_unremembering(request)
    else:
        raise SystemExit("Unknown image worker command")
