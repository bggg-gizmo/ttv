"""CPU-only FLUX.2 Klein 4B models through the bundled stable-diffusion.cpp CLI.

The two diffusion checkpoints share a Qwen3 4B text encoder and FLUX.2 VAE.
Only the four SHA-256-pinned Apache-2.0 files below are downloaded. The CLI is
an isolated subprocess; using it never starts TTV's optional phone server.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import secrets
import shutil
import zipfile
from ttv.core.render_guard import serialized

RUNTIME_TAG = "master-1307-0a45f1e"
RUNTIME_ARCHIVE = "sd-master-0a45f1e-bin-win-cpu-x64.zip"
RUNTIME_SHA = "c607a9bff99c0c654561e666a26d95d266e559fca16b997b6eae28b244c137d8"
RUNTIME_URL = f"https://github.com/leejet/stable-diffusion.cpp/releases/download/{RUNTIME_TAG}/{RUNTIME_ARCHIVE}"
PUBLISHER_REPO = "black-forest-labs/FLUX.2-klein-4B"
PUBLISHER_REVISION = "e7b7dc27f91deacad38e78976d1f2b499d76a294"

# (repository, immutable commit, repository filename, size, SHA-256)
FILES = {
    "flux-klein-4b-q4": ("leejet/FLUX.2-klein-4B-GGUF", "3b1f5a9dc3abb32238b053aeb3d823c30afdacbd",
                         "flux-2-klein-4b-Q4_0.gguf", 2460378560,
                         "d1023499ef3f2f82ff7c50e6778495195c1b6cc34835741778868428111f9ff4"),
    "flux-klein-base-4b-q4": ("leejet/FLUX.2-klein-base-4B-GGUF", "d12671125306ca6b5f6db1b33ed4c80c8511a53f",
                              "flux-2-klein-base-4b-Q4_0.gguf", 2460378560,
                              "c3a2854510677b7aa37dd7547d908c54889a76c6d6aa3ffe902fcaa092d1328b"),
    "encoder": ("unsloth/Qwen3-4B-GGUF", "22c9fc8a8c7700b76a1789366280a6a5a1ad1120",
                "Qwen3-4B-Q4_K_S.gguf", 2383310112,
                "78cea0ccfd5fd7af5761f7dfdeebd2ec8f04328be0f1e6f70e2213a6f1309bc9"),
    "vae": ("Comfy-Org/Flux-2-Klein-4B", "5b3abca5c0dc1ecd4eaf3340868d09063fc1c965",
            "split_files/vae/flux2-vae.safetensors", 336211292,
            "868fe7b343cc8f3a19dbcfcafbc3d5f888802be3f89bd81b65b3621a066ce8f3"),
}


def home() -> Path:
    from ttv.models.studio_models import engines
    return engines() / "image-studio" / "flux2"


def model_dir(identifier: str) -> Path:
    if identifier not in FILES or identifier in ("encoder", "vae"):
        raise ValueError("Unknown FLUX image model")
    return home() / identifier


def cli() -> Path:
    return home() / "runtime" / "sd-cli.exe"


def component(key: str) -> Path:
    filename = Path(FILES[key][2]).name
    return (model_dir(key) if key not in ("encoder", "vae") else home() / "shared") / filename


def is_flux_model(path: Path) -> bool:
    return (Path(path) / "flux-model.json").is_file()


def installed(identifier: str) -> bool:
    if identifier not in ("flux-klein-4b-q4", "flux-klein-base-4b-q4"):
        return False
    card = model_dir(identifier) / "flux-model.json"
    return (cli().is_file() and card.is_file() and
            all(component(key).is_file() and component(key).stat().st_size == FILES[key][3]
                for key in (identifier, "encoder", "vae")))


def install(identifier: str, progress=lambda *_: None, cancelled=lambda: False) -> Path:
    if identifier not in ("flux-klein-4b-q4", "flux-klein-base-4b-q4"):
        raise ValueError("Unknown FLUX image model")
    if os.name != "nt":
        raise OSError("The bundled FLUX CPU runtime currently targets Windows x64")
    from ttv.core.acquisition import download; from ttv.models.studio_models import GIB
    from ttv.core.optional_engines import _run
    root = home();root.mkdir(parents=True, exist_ok=True)
    needed = sum(FILES[key][3] for key in ("encoder", "vae", identifier)
                 if not component(key).is_file()) + (0 if cli().is_file() else 25_000_000)
    if shutil.disk_usage(root).free < needed + 2 * GIB:
        raise OSError(f"Free at least {(needed + 2*GIB)/GIB:.1f} GiB on this drive for this FLUX model and output reserve")
    if not cli().is_file():
        archive = root / RUNTIME_ARCHIVE
        download(RUNTIME_URL, archive, 20744200, RUNTIME_SHA,
                 lambda fraction, message: progress(.02 + .08 * fraction, message), cancelled)
        stage = root / "runtime-stage";stage.mkdir(exist_ok=True)
        with zipfile.ZipFile(archive) as bundle:
            if bundle.testzip() is not None:raise RuntimeError("FLUX CPU runtime archive failed CRC validation")
            for entry in bundle.infolist():
                if entry.is_dir():continue
                name = Path(entry.filename).name
                if not name or Path(entry.filename).is_absolute() or ".." in Path(entry.filename).parts:
                    raise ValueError("Unsafe runtime archive entry")
                if name.lower() in {"sd-server.exe","start-server.bat","start-server.sh"}:
                    continue
                destination = stage / name
                if destination.exists():raise ValueError("Duplicate runtime archive filename")
                with bundle.open(entry) as source, destination.open("wb") as target:shutil.copyfileobj(source,target)
        if not (stage / "sd-cli.exe").is_file():raise RuntimeError("CPU runtime archive has no sd-cli.exe")
        _run([str(stage / "sd-cli.exe"), "-h"],lambda *_:None,cancelled,timeout=30)
        stage.rename(root / "runtime")
        archive.unlink(missing_ok=True)
    for index, key in enumerate(("encoder", "vae", identifier)):
        repo, revision, filename, size, sha = FILES[key]
        target = component(key);target.parent.mkdir(parents=True,exist_ok=True)
        url = f"https://huggingface.co/{repo}/resolve/{revision}/{filename}"
        download(url,target,size,sha,
                 lambda fraction,message,index=index:progress(.1 + .86*(index+fraction)/3,message),cancelled)
    card = model_dir(identifier) / "flux-model.json"
    card.write_text(json.dumps({"id":identifier,"family":"flux2-klein-4b","quantization":"Q4_0",
                                "device":"cpu","runtime":RUNTIME_TAG,
                                "components":{key:{"source":FILES[key][0],"revision":FILES[key][1],
                                                   "sha256":FILES[key][4]} for key in (identifier,"encoder","vae")}},
                               indent=2),encoding="utf-8")
    licenses=root/"licenses";licenses.mkdir(exist_ok=True)
    for name,size in (("LICENSE.md",9584),("README.md",9991)):
        download(f"https://huggingface.co/{PUBLISHER_REPO}/resolve/{PUBLISHER_REVISION}/{name}",
                 licenses/name,size,cancelled=cancelled)
    (licenses/"SOURCES.json").write_text(json.dumps({"publisher":PUBLISHER_REPO,
        "revision":PUBLISHER_REVISION,"diffusion_repos":[FILES[key][0] for key in
        ("flux-klein-4b-q4","flux-klein-base-4b-q4")],"runtime":RUNTIME_URL},indent=2),encoding="utf-8")
    if not installed(identifier):raise RuntimeError("FLUX model installation is incomplete")
    progress(1.,identifier+" installed with verified SHA-256 files")
    return model_dir(identifier)


@serialized
def generate(source, output, prompt, negative, seed, width, height, count, progress, cancelled,
             *, model_dir_path, steps=4, save_metadata=False, cpu_threads=None):
    from datetime import datetime
    from PIL import Image
    from ttv.core.optional_engines import _run
    from ttv.image.image_engine import progress_tee
    emit=progress_tee(home()/"logs"/f"flux-{datetime.now():%Y%m%d}.log",progress)
    identifier = json.loads((Path(model_dir_path)/"flux-model.json").read_text(encoding="utf-8"))["id"]
    if not installed(identifier) or Path(model_dir_path).resolve() != model_dir(identifier).resolve():
        raise RuntimeError("Install the selected FLUX model and CPU backend in Models first")
    if source and not Path(source).is_file():raise FileNotFoundError("Source image not found")
    total_steps = 4 if identifier == "flux-klein-4b-q4" else max(8,min(30,int(steps)))
    cfg = 1.0 if identifier == "flux-klein-4b-q4" else 4.0
    output = Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    outputs = [output if index == 0 else output.with_name(f"{output.stem}-{index+1:02d}.png") for index in range(count)]
    if any(path.exists() or path.with_suffix(".json").exists() for path in outputs):
        raise FileExistsError("A batch output filename is already in use")
    seed = secrets.randbelow(2**31-count) if seed < 0 else seed
    for index, target in enumerate(outputs):
        if cancelled():raise InterruptedError("FLUX render cancelled")
        partial = target.with_name(target.stem + ".partial.png")
        if partial.exists():raise FileExistsError("Previous partial output exists: " + str(partial))
        command = [str(cli()),"--backend","cpu","--diffusion-model",str(component(identifier)),
                   "--llm",str(component("encoder")),"--vae",str(component("vae")),
                   "-p",prompt,"-n",negative,"--cfg-scale",str(cfg),"--sampling-method","euler",
                   "--steps",str(total_steps),"--seed",str(seed+index),"-W",str(width),"-H",str(height),
                   "-o",str(partial),"-v"]
        if source:command.extend(["-r",str(source)])
        if cpu_threads is not None:
            if not 1<=int(cpu_threads)<=max(1,os.cpu_count() or 1):raise ValueError('Invalid CPU thread allocation')
            command.extend(['--threads',str(int(cpu_threads))])
        emit(index/count,f"FLUX {identifier}: image {index+1}/{count}; {total_steps} steps on CPU")
        emit(index/count,'TTV_IMAGE_INFO '+json.dumps(dict(seed=seed+index,output=str(target))))
        try:
            sampling_fraction=0.
            def report(fraction,message):
                nonlocal sampling_fraction
                match = re.search(r"(?:step|sampling)\s*(\d+)\s*(?:/|of)\s*(\d+)",message,re.I)
                if not match:
                    # sd.cpp's native progress bar prints `1/4 - 86.56s/it`.
                    # Ignore model-loading bars such as `30/58 - 90MB/s`.
                    match = re.search(r"\b(\d+)\s*/\s*(\d+)\s*-\s*[\d.]+(?:s/it|it/s)\b",message)
                measured = int(match[1])/max(1,int(match[2])) if match else 0.
                sampling_fraction=max(sampling_fraction,measured)
                emit((index+.05+.9*sampling_fraction)/count,message)
            _run(command,report,cancelled,timeout=14400)
            if not partial.is_file():raise RuntimeError("FLUX CPU backend returned without an image")
            with Image.open(partial) as image:
                image.verify()
            partial.replace(target)
            if save_metadata:
                target.with_suffix(".json").write_text(json.dumps({"model":identifier,"seed":seed+index,
                    "prompt":prompt,"negative":negative,"source":str(source) if source else None,
                    "width":width,"height":height,"steps":total_steps,"runtime":RUNTIME_TAG},indent=2),encoding="utf-8")
            emit((index+1)/count,"Saved: "+str(target))
        finally:
            partial.unlink(missing_ok=True)
