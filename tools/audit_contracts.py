"""Import every app module and check the UI-to-function contracts.

Cheap, fast, and catches the class of failure that only shows up when a button is
pressed: a name that does not exist, or a keyword the receiving function never
learned. Run it before packaging, and after touching any call site.

    python tools/audit_contracts.py
"""
from __future__ import annotations

import importlib
import inspect
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))

MODULES = [
    'ttv.voice.ttv_core', 'ttv.core.optional_engines', 'ttv.image.image_engine', 'ttv.image.image_panel', 'ttv.media.avatar_studio',
    'ttv.voice.character_studio', 'ttv.media.neural_avatar', 'ttv.image.style_library', 'ttv.core.output_paths', 'ttv.image.prompt_check',
    'ttv.printing.print_studio', 'ttv.core.first_run', 'ttv.core.uninstall', 'ttv.ui.theme', 'ttv.voice.voice_cards', 'ttv.voice.voice_import',
    'ttv.voice.voice_training', 'ttv.image.image_worker', 'ttv.voice.optional_worker', 'ttv.voice.bootstrap_voices',
]


def check_imports() -> list[str]:
    problems = []
    for name in MODULES:
        try:
            importlib.import_module(name)
        except Exception as error:
            problems.append(f"import {name}: {error.__class__.__name__}: {error}")
    return problems


def check_signature(module_name: str, function_name: str, keywords: tuple[str, ...]) -> list[str]:
    """Every keyword the caller passes must exist on the callee."""
    try:
        module = importlib.import_module(module_name)
    except Exception:
        return []
    function = getattr(module, function_name, None)
    if function is None:
        return [f"{module_name}.{function_name}: MISSING"]
    parameters = inspect.signature(function).parameters
    if any(p.kind is inspect.Parameter.VAR_KEYWORD for p in parameters.values()):
        return []
    missing = [key for key in keywords if key not in parameters]
    return [f"{module_name}.{function_name}() lacks {missing}"] if missing else []


# The request dict Image Studio hands to the engine, plus the unremember variant.
IMAGE_REQUEST = ("source", "output", "prompt", "negative", "strength", "steps", "guidance",
                 "seed", "max_edge", "width", "height", "model_dir", "lora", "lora_scale",
                 "scheduler", "photo")
UNREMEMBER_REQUEST = tuple(k for k in IMAGE_REQUEST if k != "output") + ("gif", "fps")


def check_contracts() -> list[str]:
    problems: list[str] = []
    problems += check_signature('ttv.image.image_engine', "generate_image", IMAGE_REQUEST)
    problems += check_signature('ttv.image.image_engine', "unremember_image", UNREMEMBER_REQUEST)
    problems += check_signature('ttv.core.optional_engines', "run_engine",
                                ("kind", "text", "reference", "target", "speed", "progress",
                                 "cancelled", "base_audio", "reference_start", "reference_duration"))
    problems += check_signature('ttv.voice.ttv_core', "synthesize",
                                ("voice", "voice_dir", "text", "speed", "wav_path",
                                 "speaker_id", "progress", "cancelled"))
    problems += check_signature('ttv.media.avatar_studio', "render_avatar",
                                ("photo", "audio", "destination", "mouth_x", "mouth_y",
                                 "mouth_width", "intensity", "style", "resolution", "fps",
                                 "progress", "cancelled"))
    problems += check_signature('ttv.voice.voice_training', "prepare_dataset",
                                ("folder", "out_dir", "speaker", "ffmpeg", "transcribe_with",
                                 "progress", "cancelled"))
    problems += check_signature('ttv.voice.voice_import', "import_folder",
                                ("library", "folder", "engine", "base_voice", "excerpt_seconds",
                                 "catalog_csv", "progress", "cancelled"))
    problems += check_signature('ttv.printing.print_studio', "lithophane",
                                ("image_path", "output", "width_mm", "min_mm", "max_mm",
                                 "invert", "max_pixels"))
    problems += check_signature('ttv.printing.print_studio', "depth_relief",
                                ("image_path", "output", "width_mm", "base_mm", "depth_mm",
                                 "samples"))
    return problems


def main() -> int:
    problems = check_imports() + check_contracts()
    if not problems:
        print(f"OK: {len(MODULES)} modules import, all checked contracts match")
        return 0
    print(f"{len(problems)} problem(s):")
    for problem in problems:
        print("  -", problem)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
