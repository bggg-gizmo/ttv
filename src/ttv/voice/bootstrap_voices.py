"""One-command CPU voice setup for TTV's Windows source launcher.

This detects models and source checkouts from the current user's own voice
folder. Missing original voices and both optional cloning runtimes are installed
sequentially. The existing model and source files are never removed, moved or
overwritten by discovery. No GitHub Actions or GPU installers are used.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import time
import uuid
import zipfile
from pathlib import Path

from ttv.core.optional_engines import (engine_home, engine_ready, install_engine,
                              import_kokoro_pt, verify_existing_engine)
from ttv.voice.ttv_core import (CATALOGUE, Voice, imported_style_root, install_voice,
                      model_files, ready, rescan_voice_library)
from ttv.voice.voice_discovery import choose_voice_source, discover
from ttv.media.neural_avatar import install_neural_avatar, neural_ready, verify_existing_neural

RESULT_NAME = "bootstrap-report.json"


def output_report_path() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    return base / "BGGremlinGroup" / "TTV" / RESULT_NAME


def _print_progress(prefix: str):
    last = {"message": "", "time": 0.0}

    def report(fraction: float, message: str) -> None:
        # Keep console output useful while downloading multiple gigabytes.
        clock = time.monotonic()
        if message != last["message"] or clock - last["time"] > 5:
            print(f"{prefix}: {min(100, max(0, round(fraction * 100))):3d}%  {message}",
                  flush=True)
            last["message"] = message
            last["time"] = clock
    return report



def reuse_piper_archive(voice: Voice, source: Path) -> bool:
    """Extract only a matching Piper ONNX/config pair from existing local ZIPs.

    Do not unpack arbitrary paths, follow ZIP entry names as destinations, or
    delete archives. Malformed/unrelated archives are ignored; ordinary model
    downloads remain the fallback.
    """
    if voice.engine != "Piper" or not source.is_dir():
        return False
    expected = model_files(voice, source)
    if all(p.is_file() and p.stat().st_size >= minimum
           for _, p, minimum in expected):
        return False
    for archive in sorted(source.rglob("*.zip")):
        try:
            with zipfile.ZipFile(archive) as packed:
                matches = {}
                for entry in packed.infolist():
                    if entry.is_dir():
                        continue
                    for _, destination, minimum in expected:
                        if Path(entry.filename.replace("\\", "/")).name.lower() == destination.name.lower():
                            if minimum <= entry.file_size <= (1024 * 1024 * 1024
                                                              if destination.suffix == ".onnx"
                                                              else 4 * 1024 * 1024):
                                matches[destination.name] = entry
                if len(matches) != len(expected):
                    continue
                temporary: list[tuple[Path, Path]] = []
                try:
                    for _, destination, minimum in expected:
                        if destination.is_file() and destination.stat().st_size >= minimum:
                            continue
                        destination.parent.mkdir(parents=True, exist_ok=True)
                        stage = destination.with_name(
                            destination.name + "." + uuid.uuid4().hex + ".partial")
                        temporary.append((stage, destination))
                        with packed.open(matches[destination.name]) as source_stream, stage.open("xb") as out:
                            shutil.copyfileobj(source_stream, out, length=1024 * 1024)
                        if stage.stat().st_size < minimum:
                            raise ValueError("Piper archive entry did not fully extract")
                        if destination.name.endswith(".onnx.json"):
                            import json as json_module
                            if "audio" not in json_module.loads(
                                    stage.read_text(encoding="utf-8")):
                                raise ValueError("Piper archive config has no audio field")
                    for stage, destination in temporary:
                        stage.replace(destination)
                finally:
                    for stage, _ in temporary:
                        stage.unlink(missing_ok=True)
            rescan_voice_library()
            if ready(voice, source):
                print(f"Reused existing Piper ZIP: {archive.name} / {voice.name}",
                      flush=True)
                return True
        except (OSError, ValueError, KeyError, zipfile.BadZipFile, RuntimeError) as error:
            print(f"Skipping incompatible archive {archive.name}: {error}", flush=True)
    return False


def _print_inventory(source: Path) -> dict:
    info = discover(source)
    print(f"Voice folder: {source}", flush=True)
    print(f"Built-in voices already detected: "
          f"{len(info.detected_voices)} / {len(CATALOGUE)}", flush=True)
    print("Kokoro ONNX: " + ("existing model detected" if info.kokoro_paths else "missing model"),
          flush=True)
    print("Piper model files: " + str(len(info.piper_paths) // 2) + " matching pair(s)",
          flush=True)
    print(f"Importable Kokoro PT voice styles: {len(info.kokoro_pt_files)}",
          flush=True)
    print("OpenVoice source: " +
          (str(info.openvoice_code) if info.openvoice_code else "not found"), flush=True)
    print("OpenVoice verified V2 checkpoint: " +
          (str(info.openvoice_converter) if info.openvoice_converter else "not found"),
          flush=True)
    print("Chatterbox Nano source: " +
          (str(info.chatterbox_code) if info.chatterbox_code else "not found"), flush=True)
    print("Chatterbox complete Nano checkpoint: " +
          (str(info.chatterbox_nano_models)
           if info.chatterbox_nano_models else "not found"), flush=True)
    for kind in ("chatterbox", "openvoice"):
        print(f"{kind} managed CPU runtime: " +
              ("already installed" if engine_ready(kind) else "needs setup"), flush=True)
    print("Realistic neural avatar CPU runtime: " +
          ("installed" if neural_ready() else "needs setup"), flush=True)
    return info.to_dict()


def bootstrap(source: Path, *, install_presets: bool = True,
              install_cloning: bool = True, install_neural: bool = False,
              status_only: bool = False) -> dict:
    source = Path(source).expanduser().resolve()
    print("TTV LOCAL VOICE DISCOVERY AND CPU SETUP", flush=True)
    report = {
        "version": 1,
        "source": str(source),
        "presets": {},
        "cloning_engines": {},
        "kokoro_pt_styles": {},
        "neural_avatar": "not requested",
        "errors": [],
    }
    report["discovery_before"] = _print_inventory(source)
    if status_only:
        report["mode"] = "status-only"
        return report

    if install_presets:
        print("\nChecking and installing missing Kokoro/Piper voice models...", flush=True)
        installed_kokoro = False
        for voice in CATALOGUE:
            if voice.engine == "Kokoro" and installed_kokoro:
                report["presets"][voice.key] = "existing shared Kokoro model"
                continue
            if voice.engine == "Kokoro":
                installed_kokoro = True
            if ready(voice, source):
                report["presets"][voice.key] = "reused existing model"
                continue
            try:
                print(f"Preparing {voice.name} ({voice.engine})", flush=True)
                if reuse_piper_archive(voice, source):
                    report["presets"][voice.key] = "reused existing Piper ZIP"
                    continue
                install_voice(voice, source, _print_progress(voice.key), lambda: False)
                if not ready(voice, source):
                    raise RuntimeError("Model was not discoverable after download")
                report["presets"][voice.key] = "installed missing model"
            except Exception as error:
                message = f"{voice.key}: {type(error).__name__}: {error}"
                report["errors"].append(message)
                report["presets"][voice.key] = "failed: " + str(error)
                print("WARNING: " + message, flush=True)
        # Reset the cache so the GUI sees files downloaded in this pass.
        rescan_voice_library()

    if install_cloning:
        print("\nPreparing voice cloning and voice conversion CPU engines...", flush=True)
        # Sequential installs help control the peak pressure on CPU-only PCs.
        for kind in ("chatterbox", "openvoice"):
            if engine_ready(kind):
                try:
                    verify_existing_engine(kind, _print_progress(kind), lambda: False)
                    report["cloning_engines"][kind] = "reused and verified CPU runtime"
                    print(f"{kind}: already installed and CPU-verified", flush=True)
                    continue
                except Exception as error:
                    # A stale readiness marker should not trap the user in a
                    # permanently broken installation. Clearing our own marker
                    # triggers a repair in the existing isolated environment;
                    # installed packages, models and personal files remain.
                    print(f"Repairing {kind} after failed CPU check: {error}", flush=True)
                    root = engine_home() / kind
                    (root / ".ready-v1").unlink(missing_ok=True)
                    (root / ".cpu-verified-v1").unlink(missing_ok=True)
            try:
                print(f"Preparing {kind} in isolated CPU environment...", flush=True)
                install_engine(kind, _print_progress(kind), lambda: False,
                               voice_source=source)
                if not engine_ready(kind):
                    raise RuntimeError("Engine readiness marker/checkpoint is missing")
                report["cloning_engines"][kind] = "installed and verified CPU runtime"
                print(f"{kind}: installed and ready", flush=True)
            except Exception as error:
                message = f"{kind}: {type(error).__name__}: {error}"
                report["errors"].append(message)
                report["cloning_engines"][kind] = "failed: " + str(error)
                print("WARNING: " + message, flush=True)

    if install_cloning and source.is_dir():
        # The existing importer only loads weights-only tensors, validates the
        # Kokoro style shape and writes inert .npy files to app-local storage.
        # This avoids copying executable PyTorch pickle content into the app.
        candidates = [
            file for file in source.rglob("*.pt")
            if re.fullmatch(r"[ab][fm]_[a-z0-9_]+", file.stem.lower())
            and file.is_file() and 100 <= file.stat().st_size <= 8 * 1024 * 1024
        ]
        for file in candidates:
            destination = imported_style_root() / (file.stem.lower() + ".npy")
            if destination.is_file():
                report["kokoro_pt_styles"][file.stem] = "existing imported style"
                continue
            try:
                if not any(engine_ready(k) for k in ("chatterbox", "openvoice", "ptstyle")):
                    install_engine("ptstyle", _print_progress("ptstyle"),
                                   lambda: False, voice_source=source)
                print(f"Importing existing Kokoro PT voice: {file.name}", flush=True)
                imported = import_kokoro_pt(file, _print_progress(file.stem),
                                             lambda: False)
                if not imported.is_file():
                    raise RuntimeError("Kokoro style import did not create a valid file")
                report["kokoro_pt_styles"][file.stem] = "imported .npy style"
            except Exception as error:
                message = f"{file.name}: {type(error).__name__}: {error}"
                report["kokoro_pt_styles"][file.stem] = "failed: " + str(error)
                report["errors"].append(message)
                print("WARNING: " + message, flush=True)

    if install_neural:
        print("\nPreparing a real neural talking-head engine for Avatar Studio...", flush=True)
        # Neural source uses an isolated Python 3.8 CPU environment, separate
        # from the existing TTV Python 3.11 and Chatterbox/OpenVoice versions.
        # The installation is entirely app-local and reuses valid checkpoints.
        try:
            if neural_ready():
                verify_existing_neural(_print_progress("neural-avatar"), lambda: False)
                report["neural_avatar"] = "reused and CPU-verified"
            else:
                install_neural_avatar(_print_progress("neural-avatar"), lambda: False)
                if not neural_ready():
                    raise RuntimeError("Neural Avatar engine is missing verified models")
                report["neural_avatar"] = "installed and CPU-verified"
            print("Neural avatar facial animation: CPU engine ready", flush=True)
        except Exception as error:
            message = f"neural-avatar: {type(error).__name__}: {error}"
            report["errors"].append(message)
            report["neural_avatar"] = "failed: " + str(error)
            print("WARNING: " + message, flush=True)
            print("The photo-animation fallback remains available; "
                  "rerun the launcher to resume neural model installation.", flush=True)

    report["discovery_after"] = _print_inventory(source)
    report["engine_home"] = str(engine_home())
    report["success"] = not report["errors"]
    filename = output_report_path()
    try:
        filename.parent.mkdir(parents=True, exist_ok=True)
        partial = filename.with_suffix(".partial.json")
        partial.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
        partial.replace(filename)
        print(f"Setup report: {filename}", flush=True)
    except OSError as error:
        print(f"WARNING: Could not save voice setup report: {error}", flush=True)
    if report["errors"]:
        print(f"\n{len(report['errors'])} voice component(s) were not ready. "
              "The app can still launch with the available voices; rerunning "
              "run_windows.cmd retries missing components.", flush=True)
    else:
        print("\nAll requested voice engines and models are ready.", flush=True)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Discover and prepare all TTV CPU voices from your local Windows library")
    parser.add_argument("--source", type=Path,
                        help="Existing voices folder; defaults to current user's voice library")
    parser.add_argument("--status-only", action="store_true",
                        help="Inspect only: do not create, copy or download anything")
    parser.add_argument("--skip-presets", action="store_true",
                        help="Do not download missing Kokoro/Piper voices")
    parser.add_argument("--skip-cloning", action="store_true",
                        help="Do not install optional Chatterbox/OpenVoice CPU environments")
    parser.add_argument("--skip-neural", action="store_true",
                        help="Do not automatically install the CPU neural talking-head avatar engine")
    args = parser.parse_args(argv)
    try:
        source = choose_voice_source(args.source)
        result = bootstrap(source, install_presets=not args.skip_presets,
                           install_cloning=not args.skip_cloning,
                           install_neural=(not args.skip_neural
                                           and os.environ.get("TTV_SKIP_NEURAL_AVATAR") != "1"),
                           status_only=args.status_only)
    except Exception as error:
        print(f"ERROR: Voice discovery failed: {type(error).__name__}: {error}",
              file=sys.stderr, flush=True)
        return 1
    return 0 if args.status_only or not result["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
