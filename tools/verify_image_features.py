"""Exercise every image-gen path the UI offers, and report what actually happened.

Each check calls the same function the button calls, with the same arguments, and
then inspects the file it produced. Nothing is assumed from the UI: a render that
returns without writing a valid PNG is a failure, and so is a GIF that is not a GIF.

Outputs go to IMAGE_OUT beside the program, because that is where the app puts them.

    .venv\\Scripts\\python.exe tools\\verify_image_features.py
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))

import ttv.image.image_engine as image_engine
import ttv.core.output_paths as output_paths
import ttv.image.prompt_check as prompt_check
import ttv.image.style_library as style_library
import ttv.voice.ttv_core as ttv_core

MODEL = Path(os.environ.get("LOCALAPPDATA", "")) / "BGGremlinGroup" / "TTV" / "engines" / "image-studio"
LCM = MODEL / "lora" / "lcm-sd15.safetensors"

results: list[tuple[str, bool, str]] = []


def record(name: str, ok: bool, detail: str) -> None:
    results.append((name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}", flush=True)


def out_folder() -> Path:
    return output_paths.output_dir("image", ttv_core.read_settings().get("output_root"))


def fresh(folder: Path, name: str) -> Path:
    target = folder / name
    for suffix in ("", ".json", ".mp4", ".partial"):
        candidate = Path(str(target) + suffix)
        if candidate.exists():
            candidate.unlink()
    return target


def progress(_fraction, _message):
    return None


def check_prompt_composition():
    prompt = "a woman by a lake, shot on a 90s disposable camera with on-camera flash"
    composed = style_library.compose(prompt)
    record("prompt passes through untouched", composed == prompt, "no dials selected")
    with_dial = style_library.compose(prompt, light_name="Window light")
    record("a chosen dial is appended", "side window light" in with_dial, with_dial[-60:])
    duplicated = style_library.compose(prompt, camera_name="90s Kodak disposable")
    record("a dial the prompt already covers is dropped", duplicated == prompt,
           "camera already named in prompt")
    findings = prompt_check.check(
        "a woman under saturn, flash photography, shot on a disposable camera, sunbathing")
    names = {finding.found for finding in findings}
    record("prompt check flags known traps", len(findings) >= 3, ", ".join(sorted(names)))


def render(name: str, **kwargs) -> tuple[bool, str]:
    folder = out_folder()
    stamp = time.strftime("%H%M%S")
    target = fresh(folder, f"verify-{name}-{stamp}.png")
    started = time.perf_counter()
    try:
        image_engine.generate_image(
            kwargs.pop("source", None), target, kwargs.pop("prompt"),
            kwargs.pop("negative", ""), kwargs.pop("strength", 0.7),
            kwargs.pop("steps"), kwargs.pop("guidance"), kwargs.pop("seed", 4242),
            kwargs.pop("max_edge"), progress, lambda: False, **kwargs)
    except Exception as error:
        return False, f"{error.__class__.__name__}: {error}"
    elapsed = time.perf_counter() - started
    if not target.is_file() or target.stat().st_size < 5000:
        return False, "no usable PNG written"
    from PIL import Image
    with Image.open(target) as opened:
        size = opened.size
    return True, f"{target.name} {size[0]}x{size[1]} {target.stat().st_size // 1024} KB in {elapsed:.0f}s"


def main() -> int:
    folder = out_folder()
    print(f"Output folder: {folder}\n", flush=True)
    check_prompt_composition()

    prompt = "unexpected photograph of a woman by a lake, neon green streaks through her hair, film grain"

    ok, detail = render("turbo", prompt=prompt, steps=6, guidance=1.5, max_edge=256,
                        scheduler="lcm", photo=True, lora=LCM if LCM.is_file() else None)
    record("text→image · Turbo (LCM-LoRA)", ok, detail)

    ok, detail = render("photo", prompt=prompt, steps=8, guidance=7, max_edge=256,
                        scheduler="dpmpp2m", photo=True)
    record("text→image · Photo look", ok, detail)

    ok, detail = render("uncanny", prompt=prompt, steps=8, guidance=7, max_edge=256,
                        scheduler="euler_a", photo=False)
    record("text→image · Uncanny look", ok, detail)

    # Image-to-image needs a source: use the photo render just made.
    sources = sorted(folder.glob("verify-photo-*.png"))
    if sources:
        ok, detail = render("i2i", source=sources[-1], prompt="the same scene at night, moonlight",
                            strength=0.65, steps=6, guidance=7, max_edge=256,
                            scheduler="dpmpp2m", photo=True)
        record("image→image", ok, detail)
    else:
        record("image→image", False, "no source image available")

    # Unremembering writes a GIF rather than a PNG.
    gif = fresh(folder, f"verify-unremember-{time.strftime('%H%M%S')}.gif")
    try:
        started = time.perf_counter()
        image_engine.unremember_image(None, gif, prompt, "", 0.7, 6, 7, 99, 256, 3,
                                      progress, lambda: False, scheduler="euler_a",
                                      photo=False, width=None, height=None)
        elapsed = time.perf_counter() - started
        header = gif.read_bytes()[:6] if gif.is_file() else b""
        ok = gif.is_file() and header in (b"GIF87a", b"GIF89a")
        record("unremembering GIF", ok, f"{gif.name} {gif.stat().st_size // 1024 if ok else 0} KB "
                                        f"in {elapsed:.0f}s")
    except Exception as error:
        record("unremembering GIF", False, f"{error.__class__.__name__}: {error}")

    # Proof that progress is recorded where it can be inspected.
    log_folder = MODEL / "logs"
    logs = sorted(log_folder.glob("image-*.log")) if log_folder.is_dir() else []
    if logs:
        lines = logs[-1].read_text(encoding="utf-8").splitlines()
        stepped = [line for line in lines if "step" in line and " of " in line]
        record("progress log records steps", bool(stepped),
               f"{logs[-1].name}: {len(stepped)} step lines, last {stepped[-1][:60] if stepped else 'none'}")
    else:
        record("progress log records steps", False, "no log written")

    passed = sum(1 for _n, ok, _d in results if ok)
    print(f"\n{passed}/{len(results)} checks passed")
    summary = folder / "verify-summary.json"
    summary.write_text(json.dumps([{"check": n, "ok": ok, "detail": d} for n, ok, d in results],
                                  indent=2), encoding="utf-8")
    print(f"summary: {summary}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
