"""Internal frozen-EXE smoke test: prove bundled voices work without network.

Writes a machine-readable report for verify_offline_exe.py. This intentionally
tests the packaged file itself, including its packaged worker subprocesses.
"""
from __future__ import annotations

import json
import os
import tempfile
import traceback
from pathlib import Path


def verify(output: Path) -> int:
    result = {"result": "failed", "engines": {}, "offline": True}
    # Ensure optional providers can never fetch remote model data during tests.
    os.environ.update({
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "CUDA_VISIBLE_DEVICES": "-1",
    })
    try:
        import torch
        import sys
        from ttv.core.optional_engines import engine_ready, run_engine
        from ttv.voice.ttv_core import CATALOGUE, VOICE_BY_KEY, ready, synthesize, export_audio
        from ttv.voice.ttv_core import bundled_voice_directory

        if torch.cuda.is_available():
            raise RuntimeError("Unexpected CUDA runtime; CPU-only package required")
        # Instantiate the real packaged interface without showing a window or
        # changing the user's saved settings.
        from PySide6.QtWidgets import QApplication, QTabWidget
        studio_class = getattr(sys.modules.get("__main__"), "Studio", None)
        if studio_class is not None:
            previous = {key: os.environ.get(key) for key in ("APPDATA", "LOCALAPPDATA")}
            with tempfile.TemporaryDirectory(prefix="ttv-ui-check-") as ui_temp:
                try:
                    os.environ.update({"APPDATA": ui_temp, "LOCALAPPDATA": ui_temp})
                    qt = QApplication.instance() or QApplication([])
                    window = studio_class()
                    tabs = window.findChild(QTabWidget, "studioTabs")
                    if tabs is None:
                        tabs = window.findChild(QTabWidget)
                    names = [tabs.tabText(i) for i in range(tabs.count())] if tabs else []
                    from ttv.ui.native_studios import TAB_NAMES
                    if names != TAB_NAMES:
                        raise RuntimeError("Packaged studio tabs are incomplete: " + str(names))
                    result["interface"] = names
                    window.deleteLater()
                    qt.processEvents()
                finally:
                    for key, value in previous.items():
                        if value is None:
                            os.environ.pop(key, None)
                        else:
                            os.environ[key] = value
        root = bundled_voice_directory()
        missing = [voice.name for voice in CATALOGUE if not ready(voice, root)]
        if missing:
            raise RuntimeError("Missing embedded voice files: " + ", ".join(missing))
        result["engines"]["kokoro_piper"] = {"voices": len(CATALOGUE), "ready": True}
        # Prove that each compatible user .pt style discovered during the build
        # survived into the executable, with the expected inert array bytes.
        import hashlib
        import numpy as np
        from ttv.voice.ttv_core import bundled_style_root
        style_dir = bundled_style_root()
        manifest = style_dir / "manifest.json"
        if not manifest.is_file():
            raise RuntimeError("Embedded PT voice-style manifest is missing")
        assets = json.loads(manifest.read_text(encoding="utf-8")).get("files", [])
        for item in assets:
            filename = item["filename"]
            if Path(filename).name != filename or not filename.endswith(".npy"):
                raise RuntimeError("Invalid embedded PT style manifest filename")
            item_path = style_dir / filename
            if not item_path.is_file():
                raise RuntimeError(f"Bundled PT style missing: {filename}")
            if hashlib.sha256(item_path.read_bytes()).hexdigest() != item["sha256"]:
                raise RuntimeError(f"Bundled PT style checksum mismatch: {filename}")
            shape = np.load(item_path, mmap_mode="r", allow_pickle=False).shape
            if len(shape) != 3 or shape[1:] != (1, 256):
                raise RuntimeError(f"Bundled PT style shape invalid: {filename}")
        result["engines"]["embedded_pt_styles"] = len(assets)
        for optional in ("chatterbox", "openvoice", "ptstyle"):
            if not engine_ready(optional):
                raise RuntimeError(f"Embedded {optional} runtime/checkpoints unavailable")
        result["engines"]["optional_assets"] = True

        with tempfile.TemporaryDirectory(prefix="ttv-frozen-check-") as temp:
            directory = Path(temp)
            base = directory / "base.wav"
            narration = ("Welcome to the BG Gremlin Group offline voice studio. "
                         "This computer needs no graphics card or internet access "
                         "to narrate your software demonstrations and training videos. "
                         "Every model is embedded inside the application.")
            synthesize(VOICE_BY_KEY["bf_emma"], root, narration,
                       1.0, base, None, lambda *_: None, lambda: False)
            if base.stat().st_size < 160_000:
                raise RuntimeError("Kokoro base narration is unexpectedly short")
            result["engines"]["kokoro"] = True
            for engine in ("chatterbox", "openvoice"):
                wav = directory / (engine + ".wav")
                run_engine(engine,
                           "Welcome to our offline voiceover demonstration.",
                           base, wav, 1.0, lambda *_: None, lambda: False,
                           base_audio=base)
                if not wav.is_file() or wav.stat().st_size < 10_000:
                    raise RuntimeError(f"Bundled {engine} failed to generate usable WAV")
                mp3 = directory / (engine + ".mp3")
                export_audio(wav, mp3)
                if not mp3.is_file() or mp3.stat().st_size < 2000:
                    raise RuntimeError(f"Bundled {engine} MP3 encoding failed")
                result["engines"][engine] = True
            # Exercise the new character studio inside the actual frozen EXE,
            # using both original engines and the bundled FFmpeg encoder.
            from ttv.voice.character_studio import ActorLibrary, render_dialogue
            library = ActorLibrary(directory / "actor-library")
            library.add_character("Host", "preset", "bf_emma")
            library.add_character("Guest", "preset", "piper_cori_medium")
            batch = render_dialogue(
                library,
                "Host: This is a fully local character voiceover.\n"
                "Guest: Multiple characters can share one episode.",
                directory / "character-vlog", root,
                lambda *_: None, lambda: False,
            )
            if not all(item.is_file() for item in (
                    batch.master_wav, batch.master_mp3, batch.subtitles, batch.manifest)):
                raise RuntimeError("Packaged character studio did not export complete audio")
            if len(list((batch.directory / "tracks").glob("*.wav"))) != 2:
                raise RuntimeError("Character studio omitted dialogue tracks")
            manifest = json.loads(batch.manifest.read_text(encoding="utf-8"))
            if len(manifest.get("cues", [])) != 2:
                raise RuntimeError("Character studio render manifest is incomplete")
            result["engines"]["character_studio"] = True

            # Verify photo-first Avatar Studio in the actual packaged EXE.
            # A synthetic portrait is sufficient to exercise Pillow, NumPy,
            # the actual MP4 encoder and audio mux without user photos.
            from PIL import Image
            from ttv.media.avatar_studio import AvatarLibrary, render_avatar
            import imageio_ffmpeg
            import subprocess
            portrait = directory / "synthetic-avatar.png"
            Image.effect_noise((512, 512), 45).convert("RGB").save(portrait)
            short_voice = directory / "avatar-short.wav"
            subprocess.run([
                imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel",
                "error", "-nostdin", "-y", "-i", str(base),
                "-t", "2.0", "-ac", "1", "-ar", "16000",
                "-c:a", "pcm_s16le", "-f", "wav", str(short_voice),
            ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=60,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            avatars = AvatarLibrary(directory / "avatars")
            photo_profile = avatars.add_photo("My sample portrait", portrait)
            video = render_avatar(
                avatars.photo_path(photo_profile), short_voice,
                directory / "avatar.mp4", mouth_x=0.5, mouth_y=0.68,
                style="photo", resolution=512, fps=15,
                progress=lambda *_: None, cancelled=lambda: False)
            if not video.is_file() or video.stat().st_size < 10_000:
                raise RuntimeError("Packaged Avatar Studio did not export a playable MP4")
            result["engines"]["photo_avatar"] = True
        result["result"] = "passed"
        return 0
    except BaseException as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
        result["traceback"] = traceback.format_exc()[-8000:]
        return 1
    finally:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    import sys
    raise SystemExit(verify(Path(sys.argv[1])))
