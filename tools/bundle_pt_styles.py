"""Embed every compatible user Kokoro .pt voice style in the offline EXE.

The original source files remain untouched. Only small, safe-to-load,
English-style bf_/bm_/af_/am_ tensors are converted. No generic full
PyTorch checkpoints are unpickled or included.
"""
from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import argparse
import hashlib
import json
import re

import numpy as np
import torch

from ttv.voice.ttv_core import default_voice_directory

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "bundle" / "full" / "kokoro_styles"


def load_style(path: Path) -> np.ndarray:
    if path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError("Not a Kokoro voice style (file too large)")
    tensor = torch.load(str(path), map_location="cpu", weights_only=True)
    if isinstance(tensor, dict):
        tensor = tensor.get("style", tensor.get("embedding"))
    if not isinstance(tensor, torch.Tensor):
        raise ValueError("Not a tensor-based Kokoro voice style")
    array = tensor.detach().cpu().float().numpy()
    if array.ndim == 2 and array.shape[1] == 256:
        array = array[:, None, :]
    if (array.ndim != 3 or array.shape[1:] != (1, 256)
            or not 128 <= array.shape[0] <= 1024
            or not np.isfinite(array).all()):
        raise ValueError("Style must have shape (510, 1, 256) or equivalent")
    return array.astype(np.float32)


def prepare(source: Path) -> int:
    if not source.is_dir():
        print(f"No existing Kokoro PT voice library at {source}; built-in bank will be used.")
        DEST.mkdir(parents=True, exist_ok=True)
        (DEST / "manifest.json").write_text(json.dumps({"files": []}, indent=2), encoding="utf-8")
        return 0
    DEST.mkdir(parents=True, exist_ok=True)
    converted = 0
    skipped = 0
    manifest_files: list[dict] = []
    for item in sorted(source.rglob("*.pt")):
        # Ignore incomplete/full-model or non-English checkpoint files.
        if not re.fullmatch(r"[ab][fm]_[a-z0-9_]+", item.stem.lower()):
            skipped += 1
            continue
        destination = DEST / (item.stem.lower() + ".npy")
        try:
            array = load_style(item)
            np.save(destination, array, allow_pickle=False)
            converted += 1
            digest = hashlib.sha256(destination.read_bytes()).hexdigest()
            manifest_files.append({"filename": destination.name, "sha256": digest})
            print(f"Embedded PT style: {item.name} -> {destination.name}")
        except Exception as error:
            print(f"Skipped incompatible PT file {item.name}: {error}")
            skipped += 1
    (DEST / "manifest.json").write_text(
        json.dumps({"files": manifest_files}, indent=2), encoding="utf-8"
    )
    print(f"Done: {converted} Kokoro PT styles embedded; {skipped} incompatible files skipped.")
    return converted


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=default_voice_directory())
    args = parser.parse_args()
    prepare(args.source)


if __name__ == "__main__":
    main()
