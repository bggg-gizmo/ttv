"""Run real CPU inference, recording timings and export evidence outside Git."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))


def verify(output, engines):
    output.mkdir(parents=True, exist_ok=True)
    os.environ["TTV_ENGINE_ROOT"] = str(engines)
    os.environ["APPDATA"] = str(output / "test-settings")
    os.environ["LOCALAPPDATA"] = str(output / "test-local")
    temporary = output / "temp"
    temporary.mkdir(exist_ok=True)
    os.environ["TEMP"] = os.environ["TMP"] = str(temporary)
    import tempfile
    tempfile.tempdir = str(temporary)
    report = {"device": "cpu", "checks": [], "complete": False}

    def check(name, action):
        started = time.monotonic()
        print("START", name, flush=True)
        try:
            value = action()
            item = dict(name=name, ok=True, seconds=round(time.monotonic()-started, 2), result=value)
        except Exception:
            item = dict(name=name, ok=False, seconds=round(time.monotonic()-started, 2), error=traceback.format_exc())
        report["checks"].append(item)
        (output / "model-verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(item), flush=True)

    from ttv.chat.persona_chat import complete, PersonaLibrary
    from ttv.image.image_engine import generate_image
    import ttv.models.studio_models as studio_models
    from PIL import Image, ImageDraw, ImageChops
    progress = lambda f, message: print(f"{f:.2f} {message}", flush=True)
    for identifier in ("qwen-05b", "qwen-15b"):
        def chat(identifier=identifier):
            reply = complete([{"role": "user", "content": "Say hello as a friendly fictional lighthouse keeper. Two short sentences."}], identifier, progress, max_tokens=64)
            if not reply.strip():
                raise AssertionError("Empty model response")
            return reply
        check(identifier, chat)

    def persona():
        library = PersonaLibrary(output / "test-personas")
        card = library.generate("A red-haired lighthouse keeper wearing a yellow raincoat, sunset harbour", "Fictional, friendly, adventurous", "qwen-15b", progress, lambda: False)
        if not card.get("name") or not card.get("first_mes"):
            raise AssertionError("Incomplete generated persona")
        reply = library.chat(card["id"], "What can you see from your lighthouse?", "qwen-15b", progress, lambda: False)
        return {"name": card["name"], "chat": reply}
    check("generated-persona-and-chat", persona)

    def generate(name, *, source=None, count=1, model="dreamshaper-8", lora=None, scheduler="lcm", guidance=1.):
        path = output / (name + ".png")
        generate_image(source, path, "Turn the scene into a colourful watercolour painting" if source else "A cosy lighthouse on a green cliff at sunset, watercolour painting, detailed illustration", "", .45, 4, guidance, 711, 256, progress, lambda: False,
                       model_dir=studio_models.model_path(model), lora=lora, width=256, height=256, scheduler=scheduler, count=count)
        paths = [path if i == 0 else path.with_name(f"{path.stem}-{i+1:02d}.png") for i in range(count)]
        seeds = []
        for image in paths:
            with Image.open(image) as opened:
                opened.load()
                if opened.size != (256, 256):
                    raise AssertionError("Incorrect image dimensions")
            seeds.append(json.loads(image.with_suffix(".json").read_text())["seed"])
        if len(set(seeds)) != count:
            raise AssertionError("Batch seeds are not distinct")
        if source:
            with Image.open(path) as edited, Image.open(source) as original:
                if ImageChops.difference(edited.convert("RGB"), original.convert("RGB")).getbbox() is None:
                    raise AssertionError("Editing returned the unchanged source")
        return {"files": [p.name for p in paths], "seeds": seeds}

    check("six-image-lcm-batch", lambda: generate("batch", count=6, lora=engines / "image-studio/lora/lcm-sd15.safetensors"))
    source = output / "source.png"
    image = Image.new("RGB", (256, 256), "skyblue")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 180, 256, 256), fill="green")
    draw.rectangle((105, 60, 150, 200), fill="white")
    draw.polygon(((100, 65), (128, 35), (155, 65)), fill="red")
    image.save(source)
    check("instruct-pix2pix-edit", lambda: generate("instruction-edit", source=source, model="instruct-pix2pix", scheduler="euler", guidance=7.5))
    check("sd15-image-to-image", lambda: generate("sd15-edit", source=source, lora=engines / "image-studio/lora/lcm-sd15.safetensors"))
    check("hyper-sd15-lora", lambda: generate("hyper", lora=studio_models.model_path("hyper-sd15")))
    if studio_models.installed("sd-turbo"):
        check("sd-turbo", lambda: generate("turbo", model="sd-turbo", scheduler="euler"))
    report["complete"] = True
    report["ok"] = all(item["ok"] for item in report["checks"])
    (output / "model-verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report["ok"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--engines", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(not verify(args.out.resolve(), args.engines.resolve()))
