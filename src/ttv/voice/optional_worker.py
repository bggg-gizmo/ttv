"""Subprocess entrypoint for optional PyTorch voice engines.

Runs only inside separately managed, CPU-only Python environments.
All model files, user reference clips and output paths remain local.
"""
from __future__ import annotations

import sys
from pathlib import Path
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import json
import os
import re

# Exact official Chatterbox Nano/Turbo tokenizer tokens. Other bracketed
# expressions (e.g. [screaming] or [sultry]) are not model controls.
SUPPORTED_NANO_TAGS = (
    "[angry]", "[happy]", "[crying]", "[fear]", "[surprised]",
    "[whispering]", "[sarcastic]", "[dramatic]", "[narration]",
    "[advertisement]", "[laugh]", "[chuckle]", "[sigh]", "[gasp]",
    "[cough]", "[sniff]", "[groan]", "[shush]", "[clear throat]",
)


def report(message: str) -> None:
    print("TTV_PROGRESS " + message, flush=True)


def chatterbox_model():
    from chatterbox.tts_turbo import ChatterboxTurboTTS
    report("Loading Chatterbox Nano on CPU")
    bundle = os.environ.get("TTV_OFFLINE_BUNDLE_ROOT")
    if bundle:
        root = Path(bundle) / "nano"
        if not (root / "t3_nano_v1.safetensors").is_file():
            raise FileNotFoundError("Embedded Chatterbox Nano model missing")
        return ChatterboxTurboTTS.from_local(str(root), device="cpu", nano=True)
    local = os.environ.get("TTV_NANO_LOCAL_MODEL")
    if local:
        root = Path(local)
        from ttv.voice.voice_discovery import NANO_REQUIRED
        if not all((root / name).is_file()
                   and (root / name).stat().st_size >= minimum
                   for name, minimum in NANO_REQUIRED.items()):
            raise FileNotFoundError("Selected local Chatterbox Nano model is incomplete")
        report(f"Reusing existing Chatterbox Nano checkpoint at {root}")
        return ChatterboxTurboTTS.from_local(str(root), device="cpu", nano=True)
    return ChatterboxTurboTTS.from_pretrained(device="cpu", nano=True)


def _chunks(text: str, limit: int = 260) -> list[str]:
    """Split long scripts without cutting '[clear throat]' or other tags.

    Nano uses exact 19 tokenizer tags, one of which contains a space. Splitting
    by whitespace can break that tag at a segment boundary, changing its
    effect into ordinary speech. Bracket spans are treated as atomic tokens.
    """
    if limit < 40:
        raise ValueError("Chunk limit must fit a complete acting tag")
    words = re.findall(r"\[[^\[\]\r\n]{1,39}\][,;.!?]*|\S+", text)
    segments: list[str] = []
    current = ""
    for word in words:
        if current and len(current) + 1 + len(word) > limit:
            segments.append(current)
            current = ""
        if len(word) > limit:
            for start in range(0, len(word), limit):
                portion = word[start:start + limit]
                if len(portion) == limit:
                    segments.append(portion)
                else:
                    current = portion
            continue
        current = f"{current} {word}".strip()
    if current:
        segments.append(current)
    return segments


def chatterbox_generate(request: dict) -> None:
    import numpy as np
    import soundfile as sf
    import librosa

    model = chatterbox_model()
    lines = _chunks(request["text"])
    if not lines:
        raise ValueError("Narration text is empty")
    sr = int(model.sr)
    with sf.SoundFile(request["output"], "w", samplerate=sr, channels=1,
                      subtype="PCM_16") as recording:
        for n, part in enumerate(lines):
            report(f"Chatterbox Nano: segment {n + 1} of {len(lines)}")
            audio = model.generate(part, audio_prompt_path=request["reference"])
            array = audio.detach().cpu().numpy().reshape(-1).astype(np.float32)
            speed = float(request.get("speed", 1))
            if not 0.99 <= speed <= 1.01:
                array = librosa.effects.time_stretch(array, rate=speed).astype(np.float32)
            recording.write(array)
            if n != len(lines) - 1:
                recording.write(np.zeros(int(sr * 0.12), dtype=np.float32))
            recording.flush()
    report("Chatterbox Nano narration complete")


def openvoice_generate(request: dict) -> None:
    """Use the existing Kokoro TTS output as the base for OpenVoice V2.

    The OpenVoice reference encoder operates directly on clean WAV recordings;
    it does not require a Whisper VAD model, MeloTTS or a GPU.
    """
    import numpy as np
    import soundfile as sf
    bundle = os.environ.get("TTV_OFFLINE_BUNDLE_ROOT")
    if bundle:
        module_root = Path(bundle) / "openvoice_code"
        if not (module_root / "openvoice" / "api.py").is_file():
            raise FileNotFoundError("Embedded OpenVoice source is missing")
        sys.path.insert(0, str(module_root))
    from openvoice.api import ToneColorConverter, OpenVoiceBaseClass

    base = Path(request["base_audio"]) if request.get("base_audio") else None
    if not base or not base.is_file():
        raise ValueError("OpenVoice V2 requires a generated base narrator WAV")
    checkpoint = Path(request["models"]) / "converter"
    config = checkpoint / "config.json"
    model_file = checkpoint / "checkpoint.pth"
    if not config.is_file() or not model_file.is_file():
        raise FileNotFoundError("Missing OpenVoice V2 converter model/checkpoint")

    report("Loading OpenVoice V2 converter on CPU")
    # The official ToneColorConverter constructor always loads a heavyweight
    # watermark model. Initialise its documented base class explicitly instead
    # and keep the converter's own conversion/embedding methods untouched.
    converter = object.__new__(ToneColorConverter)
    OpenVoiceBaseClass.__init__(converter, str(config), device="cpu")
    converter.watermark_model = None
    converter.version = getattr(converter.hps, "_version_", "v2")
    converter.load_ckpt(str(model_file))

    report("Extracting reference speaker timbre")
    # Encoder embeddings from 12s of clean base speech are sufficient,
    # avoiding loading a long narration twice during embedding extraction.
    info = sf.info(str(base))
    source, source_sr = sf.read(str(base), frames=min(info.frames, info.samplerate * 12),
                                always_2d=False, dtype="float32")
    if hasattr(source, "ndim") and source.ndim > 1:
        source = np.mean(source, axis=1)
    if len(source) < info.samplerate // 2:
        raise ValueError("Base speech is too short for OpenVoice conversion")
    source_clip = base.with_name(base.stem + "_timbre.wav")
    try:
        sf.write(str(source_clip), source, source_sr)
        source_embedding = converter.extract_se(str(source_clip))
        target_embedding = converter.extract_se(str(request["reference"]))
        # Convert bounded sections with one loaded model instead of building
        # a whole audiobook's spectrogram and waveform in memory.
        import tempfile
        from contextlib import ExitStack
        with tempfile.TemporaryDirectory(prefix="ttv-convert-", dir=Path(request["output"]).parent) as temp, ExitStack() as stack:
            reader = stack.enter_context(sf.SoundFile(str(base)))
            writer = None
            block_size = reader.samplerate * 12
            count = (reader.frames + block_size - 1) // block_size
            for index in range(count):
                report(f"Converting reference voice: section {index + 1}/{count}")
                block = reader.read(block_size, dtype="float32", always_2d=True).mean(axis=1)
                clip, converted = Path(temp) / "input.wav", Path(temp) / "converted.wav"
                sf.write(str(clip), block, reader.samplerate)
                converter.convert(audio_src_path=str(clip), src_se=source_embedding,
                                  tgt_se=target_embedding, output_path=str(converted), message="@MyShell")
                samples, rate = sf.read(str(converted), dtype="float32", always_2d=True)
                if writer is None:
                    writer = stack.enter_context(sf.SoundFile(request["output"], "w", samplerate=rate,
                                                              channels=samples.shape[1], subtype="PCM_16"))
                if writer.samplerate != rate:
                    raise RuntimeError("Voice converter changed its sample rate")
                writer.write(samples)
                writer.flush()
    finally:
        source_clip.unlink(missing_ok=True)
    report("OpenVoice V2 voice conversion complete")


def import_style(request_path: Path) -> None:
    """Validate and convert a Kokoro voicepack without loading unsafe pickle objects."""
    import numpy as np
    import torch
    args = json.loads(request_path.read_text(encoding="utf-8"))
    path = Path(args["source"])
    result = Path(args["target"])
    tensor = torch.load(path, map_location="cpu", weights_only=True)
    if isinstance(tensor, dict):
        if "style" in tensor:
            tensor = tensor["style"]
        elif "embedding" in tensor:
            tensor = tensor["embedding"]
        else:
            raise ValueError("Voicepack has no 'style' or 'embedding' tensor")
    if not isinstance(tensor, torch.Tensor):
        raise ValueError("Kokoro PT voicepack must contain a tensor")
    array = tensor.detach().cpu().float().numpy()
    if array.ndim == 2 and array.shape[1] == 256:
        array = array[:, None, :]
    if (array.ndim != 3 or array.shape[1:] != (1, 256)
            or not 128 <= array.shape[0] <= 1024 or not np.isfinite(array).all()):
        raise ValueError("Kokoro voicepack must have shape [510, 1, 256] or [510, 256]")
    result.parent.mkdir(parents=True, exist_ok=True)
    np.save(result, array.astype(np.float32), allow_pickle=False)
    report(f"Converted Kokoro style {path.name}")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "import_style":
        import_style(Path(sys.argv[2]))
        return
    if len(sys.argv) >= 3 and sys.argv[1] == "prefetch" and sys.argv[2] == "chatterbox":
        chatterbox_model()
        report("Chatterbox Nano model cached for offline use")
        return
    if len(sys.argv) != 3 or sys.argv[1] != "generate":
        raise SystemExit("Usage: optional_worker.py prefetch chatterbox | generate request.json")
    request = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    kind = request.get("kind")
    if kind == "chatterbox":
        chatterbox_generate(request)
    elif kind == "openvoice":
        openvoice_generate(request)
    else:
        raise ValueError(f"Unknown optional engine: {kind}")


if __name__ == "__main__":
    main()
