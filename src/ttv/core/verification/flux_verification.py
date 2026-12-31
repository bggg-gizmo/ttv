"""Run an actual FLUX render inside the packaged TTV executable."""
from __future__ import annotations
import json
from pathlib import Path
import sys
import time
import traceback


def verify(destination, identifier, edit=False):
    from PIL import Image, ImageDraw
    from ttv.image.flux_backend import generate, model_dir, installed

    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    report = {"ok": False, "model": identifier, "mode": "image-to-image" if edit else "text-to-image",
              "frozen": bool(getattr(sys, "frozen", False)), "phone_server_started": False}
    started = time.monotonic()
    try:
        if not installed(identifier):
            raise RuntimeError("Selected FLUX model is not installed in this portable build")
        source = None
        if edit:
            source = destination / "reference.png"
            image = Image.new("RGB", (256, 256), "#30488a")
            canvas = ImageDraw.Draw(image)
            canvas.ellipse((54, 54, 202, 202), fill="#e9c451")
            image.save(source)
        output = destination / ("flux-edit.png" if edit else "flux-text.png")
        log = destination / "progress.log"
        def progress(fraction, message):
            with log.open("a", encoding="utf-8") as stream:
                stream.write(f"{fraction:.1%} {message}\n")
        generate(source, output,
                 "A blue ceramic plate with a yellow circle on a white table, studio photograph" if edit
                 else "A small red ceramic teapot on a plain white table, studio photograph",
                 "", 42, 256, 256, 1, progress, lambda: False,
                 model_dir_path=model_dir(identifier), steps=8 if identifier.endswith("base-4b-q4") else 4)
        with Image.open(output) as image:
            image.verify()
        report.update(ok=True, output=str(output), output_bytes=output.stat().st_size,
                      seconds=round(time.monotonic()-started, 1))
    except Exception:
        report["error"] = traceback.format_exc()
    (destination / "flux-verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0 if report["ok"] else 1
