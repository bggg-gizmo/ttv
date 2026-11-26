"""Local image-model catalogue for Image Studio.

Two jobs: describe the SD 1.5 checkpoints that are worth having on a CPU-only
Windows box, and install one *only* when there is really room for it. Nothing
here downloads on import, and every install states its cost before it starts.

Every entry is an SD 1.5-family Diffusers repo, because that is what runs at
usable speed without a GPU: SDXL and SD3 need far more memory and time than a
4-core laptop CPU can give. "Uncensored" here means the checkpoint itself is
trained without the filtered dataset and the pipeline runs with no safety
checker; it is not a claim that any output complies with any law.
"""
from __future__ import annotations

import json
import os
import shutil
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

GIB = 1024 ** 3
SAFETY_MARGIN_GIB = 1.5
ALLOW_PATTERNS = ["model_index.json", "README.md", "*.json", "*.txt",
                  "tokenizer/*", "scheduler/*",
                  "unet/diffusion_pytorch_model.fp16.safetensors",
                  "vae/diffusion_pytorch_model.fp16.safetensors",
                  "text_encoder/model.fp16.safetensors"]


@dataclass(frozen=True)
class ImageModel:
    id: str
    name: str
    repo_id: str
    approx_gib: float
    note: str
    tags: tuple[str, ...] = ()
    licence: str = "see repository"

    @property
    def uncensored(self) -> bool:
        return "uncensored" in self.tags


CATALOGUE: tuple[ImageModel, ...] = (
    ImageModel("dreamshaper-8", "DreamShaper 8 (bundled)", "Lykon/dreamshaper-8", 2.0,
               "The shipped default: versatile, illustration-friendly, OpenRAIL-M.",
               ("bundled", "general")),
    ImageModel("realistic-vision-51", "Realistic Vision V5.1", "SG161222/Realistic_Vision_V5.1_noVAE", 2.0,
               "Photoreal people and skin. Portrait work first, illustration second.",
               ("uncensored", "photoreal")),
    ImageModel("epicrealism", "epiCRealism", "emilianJR/epiCRealism", 2.0,
               "Punchy photoreal look with strong lighting. Popular for portraits.",
               ("uncensored", "photoreal")),
    ImageModel("majicmix-realistic", "MajicMIX Realistic", "digiplay/majicMIX_realistic_v6", 2.0,
               "Softer, film-like realism with warmer colour.", ("uncensored", "photoreal")),
    ImageModel("anything-v5", "Anything V5", "stablediffusionapi/anything-v5", 2.0,
               "Anime and illustration, the strongest stylised option in this family.",
               ("uncensored", "anime")),
    ImageModel("absolute-reality", "AbsoluteReality", "Lykon/absolute-reality", 2.0,
               "Balanced realism with clean detail, a good all-rounder alternative.",
               ("uncensored", "general")),
)


def model_root() -> Path:
    """Where extra checkpoints live; overridable so weights can sit on another volume."""
    override = os.environ.get("TTV_IMAGE_MODEL_ROOT")
    if override:
        return Path(override)
    home = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    return home / "BGGremlinGroup" / "TTV" / "engines" / "image-studio" / "models"


def catalogue() -> tuple[ImageModel, ...]:
    return CATALOGUE


def entry(identifier: str) -> ImageModel | None:
    return next((model for model in CATALOGUE if model.id == identifier), None)


def free_gib(path: Path) -> float:
    target = Path(path)
    while not target.exists() and target != target.parent:
        target = target.parent
    return shutil.disk_usage(target).free / GIB


def is_installed(model: ImageModel, root: Path | None = None) -> bool:
    directory = Path(root or model_root()) / model.id
    return all((directory / part).is_file() for part in (
        "model_index.json", "unet/diffusion_pytorch_model.fp16.safetensors",
        "vae/diffusion_pytorch_model.fp16.safetensors",
        "text_encoder/model.fp16.safetensors"))


def discover_models(root: Path | None = None) -> list[dict]:
    """Installed checkpoints under the model root, newest first."""
    base = Path(root or model_root())
    if not base.is_dir():
        return []
    found = []
    for directory in sorted(base.iterdir()):
        if directory.is_dir() and (directory / "model_index.json").is_file():
            found.append({"path": str(directory), "name": directory.name,
                          "modified": directory.stat().st_mtime,
                          "gib": round(sum(f.stat().st_size for f in directory.rglob("*")
                                           if f.is_file()) / GIB, 2)})
    return sorted(found, key=lambda item: item["modified"], reverse=True)


def install_plan(model: ImageModel, root: Path | None = None) -> dict:
    """What an install would cost, and whether the disk can take it."""
    base = Path(root or model_root())
    free = free_gib(base)
    needed = model.approx_gib + SAFETY_MARGIN_GIB
    return {"model": model.id, "target": str(base / model.id), "approx_gib": model.approx_gib,
            "safety_margin_gib": SAFETY_MARGIN_GIB, "free_gib": round(free, 2),
            "fits": free >= needed, "needed_gib": round(needed, 2),
            "installed": is_installed(model, base)}


def install_model(identifier: str, root: Path | None = None, progress=None,
                  cancelled=None, revision: str | None = None) -> Path:
    """Download one checkpoint into the model root, refusing when the disk cannot take it."""
    model = entry(identifier)
    if model is None:
        raise ValueError(f"Unknown image model: {identifier}")
    base = Path(root or model_root())
    plan = install_plan(model, base)
    if plan["installed"]:
        return base / model.id
    if not plan["fits"]:
        raise RuntimeError(
            f"Not enough free space: {plan['free_gib']:.1f} GiB free, "
            f"{plan['needed_gib']:.1f} GiB needed for {model.name}. Free space or set "
            f"TTV_IMAGE_MODEL_ROOT to a folder on a larger drive.")
    from huggingface_hub import snapshot_download
    target = base / model.id
    target.mkdir(parents=True, exist_ok=True)
    marker = target / ".ttv-install.json"
    try:
        if progress:
            progress(0.05, f"Downloading {model.name} ({model.approx_gib:.1f} GiB)")
        kwargs = {"repo_id": model.repo_id, "local_dir": target, "allow_patterns": ALLOW_PATTERNS,
                  "max_workers": 2}
        if revision:
            kwargs["revision"] = revision
        snapshot_download(**kwargs)
        if progress:
            progress(0.95, "Verifying checkpoint files")
        if not is_installed(model, base):
            raise RuntimeError(f"{model.name} finished downloading but the fp16 files are incomplete")
        marker.write_text(json.dumps({"id": model.id, "repo": model.repo_id,
                                      "revision": revision, "installed_by": "ttv"}, indent=2),
                          encoding="utf-8")
    except Exception:
        shutil.rmtree(target, ignore_errors=True)
        raise
    if progress:
        progress(1.0, f"{model.name} installed")
    return target


def summary() -> str:
    base = model_root()
    lines = [f"Model root: {base}", f"Free space: {free_gib(base):.1f} GiB", ""]
    for model in CATALOGUE:
        state = "installed" if is_installed(model, base) else "available"
        tags = ", ".join(model.tags)
        lines.append(f"{model.id:<22} {model.approx_gib:.1f}G  {state:<10} {model.name}")
        lines.append(f"{'':<22} {model.note}")
        if tags:
            lines.append(f"{'':<22} tags: {tags}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(summary())
