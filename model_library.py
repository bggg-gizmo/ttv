"""Desktop model/tensor imports. Never loads pickle or executes model repository code."""
from __future__ import annotations
import json
from pathlib import Path
import re
import shutil


def _name(path):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", Path(path).stem)[:90] or "local-model"


def inspect_tensor(path):
    from safetensors import safe_open
    with safe_open(str(path),framework="pt",device="cpu") as handle:
        keys=list(handle.keys())
        if not keys:raise ValueError("The safetensors file is empty")
        if any("lora_" in k.lower() or ".lora_a." in k.lower() for k in keys):
            if any("lora_te2" in k.lower() or "text_encoder_2" in k.lower() for k in keys):
                raise ValueError("This SDXL adapter does not match the SD 1.5 baseline pipelines")
            return "lora"
        shapes=[tuple(handle.get_slice(k).get_shape()) for k in keys[:8]]
        if len(keys)<=8 and all(shape and shape[-1]==768 and len(shape)<=2 for shape in shapes):return "embedding"
        if any(k.startswith("conditioner.embedders.") for k in keys):raise ValueError("This is an SDXL checkpoint; choose a baseline SD 1.5 checkpoint")
        if any(k.startswith("model.diffusion_model.") for k in keys):return "checkpoint"
        raise ValueError("Choose an SD 1.5 checkpoint, compatible LoRA, or 768-dimension embedding")


def copy_file(source,target,progress,cancelled):
    source,target=Path(source),Path(target)
    if target.exists():raise FileExistsError("Already installed: "+target.name)
    target.parent.mkdir(parents=True,exist_ok=True)
    size=source.stat().st_size
    if shutil.disk_usage(target.parent).free<size+128*1024**2:raise OSError("Not enough model-library space")
    partial=target.with_name(target.name+".importing")
    try:
        with source.open("rb") as reader,partial.open("xb") as writer:
            done=0
            for block in iter(lambda:reader.read(4*1024**2),b""):
                if cancelled():raise InterruptedError("Import cancelled")
                writer.write(block);done+=len(block);progress(done/max(1,size),"Importing "+source.name)
        partial.rename(target)
    finally:partial.unlink(missing_ok=True)
    return target


def import_model(source,progress=lambda *_:None,cancelled=lambda:False,token=""):
    from studio_models import engines
    source=Path(source)
    if source.is_dir():
        config=json.loads((source/"model_index.json").read_text())
        if config.get("_class_name") not in {"StableDiffusionPipeline","StableDiffusionImg2ImgPipeline","StableDiffusionInstructPix2PixPipeline"}:
            raise ValueError("Choose a supported SD 1.5/SD 2 or InstructPix2Pix Diffusers pipeline")
        target=engines()/"image-studio/models"/_name(source)
        if target.exists():raise FileExistsError("This pipeline is already installed")
        files=[p for p in source.rglob("*") if p.is_file() and p.suffix.lower() in {".json",".txt",".md",".safetensors"} and ".cache" not in p.parts]
        if not any(p.suffix==".safetensors" for p in files):raise ValueError("Pipeline requires safetensors weights")
        total=sum(p.stat().st_size for p in files)
        target.parent.mkdir(parents=True,exist_ok=True)
        if shutil.disk_usage(target.parent).free<total+128*1024**2:raise OSError("Not enough space for this pipeline")
        for i,path in enumerate(files):
            copy_file(path,target/path.relative_to(source),lambda f,m:progress((i+f)/len(files),m),cancelled)
        return "Pipeline installed: "+str(target)
    if source.suffix.lower()==".gguf":
        with source.open("rb") as stream:
            if stream.read(4)!=b"GGUF":raise ValueError("Invalid GGUF header")
        if source.stat().st_size>6*1024**3:raise ValueError("Choose a GGUF up to 6 GiB for this baseline")
        target=copy_file(source,engines()/"gguf/models"/source.name,progress,cancelled)
        return "GGUF installed: "+str(target)
    if source.suffix.lower()!=".safetensors":raise ValueError("Select GGUF, safetensors, or a complete Diffusers directory")
    kind=inspect_tensor(source)
    if kind=="checkpoint":
        from image_engine import _worker,image_home
        target=image_home()/"models"/_name(source)
        if target.exists():raise FileExistsError("A pipeline with this name already exists")
        _worker("import-checkpoint",dict(checkpoint=str(source.resolve()),model_dir=str(target),config_dir=str(image_home()/"model")),progress,cancelled)
        return "Safetensors checkpoint converted to offline pipeline: "+str(target)
    folder=engines()/"image-studio"/("lora" if kind=="lora" else "embeddings")
    target=copy_file(source,folder/(_name(source)+".safetensors"),progress,cancelled)
    if kind=="embedding":target.with_suffix(".json").write_text(json.dumps({"token":token or "<"+_name(source)+">"}))
    return kind.title()+" installed: "+str(target)


def embeddings():
    from studio_models import engines
    result=[]
    for path in sorted((engines()/"image-studio/embeddings").glob("*.safetensors")):
        try:token=json.loads(path.with_suffix(".json").read_text())["token"]
        except (OSError,ValueError,KeyError):token="<"+path.stem+">"
        result.append(dict(file=str(path),token=token))
    return result
