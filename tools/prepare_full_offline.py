"""Prepare *all* optional CPU model assets before freezing the Windows EXE.

This script is build-time only. The app never downloads a checkpoint at runtime.
The unneeded s3gen.safetensors duplicate is deliberately excluded: Nano uses
s3gen_meanflow.safetensors in its documented from_local inference path.
"""
from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import hashlib
import json
import shutil

from ttv.core.optional_engines import (
    OPENVOICE_CHECKPOINT_SHA256, OPENVOICE_HF, _download,
    _extract_openvoice_source,
)

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "bundle" / "full"
NANO = STAGE / "nano"
CODE = STAGE / "openvoice_code"
CONVERTER = STAGE / "openvoice_models" / "converter"

NANO_ASSETS = (
    "t3_nano_v1.safetensors",
    "s3gen_meanflow.safetensors",
    "ve.safetensors",
    "vocab.json",
    "merges.txt",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "added_tokens.json",
    "conds.pt",
)

def progress(fraction: float, message: str) -> None:
    if message:
        print(f"[{int(fraction * 100):3d}%] {message}", flush=True)

def check_models() -> None:
    expected = {
        NANO / "t3_nano_v1.safetensors": 600_000_000,
        NANO / "s3gen_meanflow.safetensors": 700_000_000,
        NANO / "ve.safetensors": 1_000_000,
        NANO / "vocab.json": 100_000,
        NANO / "merges.txt": 100_000,
        CODE / "openvoice" / "api.py": 1000,
        CONVERTER / "checkpoint.pth": 100_000_000,
        CONVERTER / "config.json": 100,
    }
    for path, minimum in expected.items():
        if not path.is_file() or path.stat().st_size < minimum:
            raise RuntimeError(f"Required offline model asset is missing or too small: {path}")
    checksum = hashlib.sha256()
    with (CONVERTER / "checkpoint.pth").open("rb") as source:
        for chunk in iter(lambda: source.read(1 << 20), b""):
            checksum.update(chunk)
    if checksum.hexdigest() != OPENVOICE_CHECKPOINT_SHA256:
        raise RuntimeError("OpenVoice V2 converter hash verification failed")
    if (NANO / "s3gen.safetensors").exists():
        # Never include unused 1.06 GB duplicate: full model still works.
        (NANO / "s3gen.safetensors").unlink()
    (STAGE / "manifest.json").write_text(
        json.dumps({
            "engine": ["Kokoro ONNX", "Piper", "Chatterbox Nano", "OpenVoice V2"],
            "nano_repository": "ResembleAI/chatterbox-nano",
            "nano_weights": [name for name in NANO_ASSETS if (NANO / name).exists()],
            "openvoice_repository": "myshell-ai/OpenVoiceV2",
            "openvoice_sha256": OPENVOICE_CHECKPOINT_SHA256,
            "runtime_network_required": False,
        }, indent=2), encoding="utf-8"
    )

def prepare() -> None:
    STAGE.mkdir(parents=True, exist_ok=True)
    progress(0.01, "Preparing Chatterbox Nano CPU model for completely offline use")
    try:
        from huggingface_hub import snapshot_download
    except ImportError as exc:
        raise RuntimeError("Install huggingface-hub in the BUILD environment first") from exc
    snapshot_download(
        repo_id="ResembleAI/chatterbox-nano",
        local_dir=str(NANO),
        allow_patterns=list(NANO_ASSETS),
        max_workers=3,
    )
    progress(0.55, "Preparing official OpenVoice source")
    if not (CODE / "openvoice" / "api.py").is_file():
        staging = STAGE / "_source_staging"
        _extract_openvoice_source(staging, progress, lambda: False)
        shutil.copytree(staging / "code", CODE, dirs_exist_ok=True)
        shutil.rmtree(staging)
    CONVERTER.mkdir(parents=True, exist_ok=True)
    progress(0.7, "Downloading official OpenVoice V2 model and verifying checksum")
    _download(OPENVOICE_HF + "/config.json", CONVERTER / "config.json",
              progress, lambda: False, max_bytes=200_000)
    _download(OPENVOICE_HF + "/checkpoint.pth", CONVERTER / "checkpoint.pth",
              progress, lambda: False, expected_sha256=OPENVOICE_CHECKPOINT_SHA256,
              max_bytes=200_000_000)
    check_models()
    progress(1.0, "All Chatterbox Nano and OpenVoice V2 models staged offline")

if __name__ == "__main__":
    try:
        prepare()
    except Exception as error:
        print(f"FAILED: Full-offline model preparation failed: {error}", file=sys.stderr)
        sys.exit(1)
