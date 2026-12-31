"""Prepare every supported voice model for embedding in the standalone EXE.

Reuses compatible files from the existing user voice folder, including nested
directories, then fetches any missing models from upstream. No external PATH
dependencies are needed for this script. Fails the build if any voice is missing.
"""
from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import argparse
import json
import shutil

from ttv.voice.ttv_core import (
    CATALOGUE, Voice, default_voice_directory, install_voice, located_model_files,
    model_files, ready, rescan_voice_library,
)

def prepare_models(source: Path, destination: Path) -> dict:
    source = source.resolve()
    destination = destination.resolve()
    voices: list[Voice] = []
    seen = set()
    for voice in CATALOGUE:
        if voice.engine == "Kokoro":
            if "kokoro" in seen:
                continue
            seen.add("kokoro")
        voices.append(voice)

    print(f"Existing voice library: {source}", flush=True)
    print(f"Bundled model destination: {destination}", flush=True)
    print(f"Preparing {len(voices)} model sets for {len(CATALOGUE)} voices...", flush=True)

    manifest = {}
    for index, voice in enumerate(voices, 1):
        expected = model_files(voice, destination)
        external = located_model_files(voice, source)
        if (source != destination and all(p.is_file() and p.stat().st_size >= min_size
                                          for _, p, min_size in external)):
            print(f"[{index}/{len(voices)}] Reusing locally installed {voice.name}", flush=True)
            for (_, existing, _), (_, target, _) in zip(external, expected):
                target.parent.mkdir(parents=True, exist_ok=True)
                if existing.resolve() != target.resolve():
                    shutil.copy2(existing, target)
            rescan_voice_library()
        if not all(path.is_file() and path.stat().st_size >= min_size
                   for _, path, min_size in expected):
            print(f"[{index}/{len(voices)}] Downloading {voice.name} model from upstream...", flush=True)
            # Pass target library, not source; local files remain untouched.
            install_voice(voice, destination,
                          lambda fraction, msg: print(f"  {int(fraction * 100):3d}% {msg}", flush=True)
                          if fraction >= 0.98 or not fraction else None,
                          lambda: False)
        for _, filename, minimum in expected:
            if not filename.is_file() or filename.stat().st_size < minimum:
                raise RuntimeError(f"Missing required model after preparation: {filename}")
        manifest[voice.key] = [
            {"file": str(path.relative_to(destination)), "size": path.stat().st_size}
            for _, path, _ in expected
        ]
    for voice in CATALOGUE:
        if voice.engine == "Kokoro":
            manifest[voice.key] = list(manifest["bf_emma"])
    # Source metadata for attribution and reproducibility.
    info = {
        "description": "Offline models bundled into BG Gremlin Group TTV.",
        "voice_count": len(CATALOGUE),
        "model_sets": len(voices),
        "voices": manifest,
        "note": "Additional licences apply to individual Piper voices."
    }
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "manifest.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(f"COMPLETE: {len(CATALOGUE)} choices bundled", flush=True)
    return info

def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare built-in offline voice library")
    parser.add_argument("--source", type=Path, default=default_voice_directory(),
                        help="Existing model folder; only compatible ONNX/BIN assets are reused")
    parser.add_argument("--destination", type=Path,
                        default=Path(__file__).resolve().parents[1] / "bundle" / "voices")
    args = parser.parse_args()
    try:
        prepare_models(args.source, args.destination)
    except Exception as exc:
        print(f"ERROR: Could not bundle complete voice library: {exc}", file=sys.stderr, flush=True)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
