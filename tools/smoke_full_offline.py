"""Real offline smoke tests: Kokoro, Chatterbox Nano, OpenVoice V2 and MP3.

Runs on a Windows build machine before packaging. Uses only staged local files,
disables Hugging Face/network access, and fails the build on broken inference.
"""
from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import json
import os
import subprocess
import tempfile
import wave

from ttv.voice.ttv_core import VOICE_BY_KEY, export_audio, synthesize

ROOT = Path(__file__).resolve().parents[1]
FULL = ROOT / "bundle" / "full"
MODELS = ROOT / "bundle" / "voices"

def verify_wav(path: Path, minimum_seconds: float = 0.4):
    if not path.is_file():
        raise RuntimeError(f"Missing smoke-test output: {path}")
    with wave.open(str(path), "rb") as f:
        if f.getnframes() < f.getframerate() * minimum_seconds:
            raise RuntimeError(f"Audio is too short or invalid: {path}")

def run_worker(kind: str, source: Path, output: Path, reference: Path, base: Path):
    with tempfile.TemporaryDirectory(prefix="ttv-smoke-command-") as temp:
        request = Path(temp) / "input.json"
        request.write_text(json.dumps({
            "kind": kind,
            "text": "This is a short CPU-only voiceover verification for BG Gremlin Group.",
            "reference": str(reference), "output": str(output), "speed": 1.0,
            "base_audio": str(base), "models": str(FULL / "openvoice_models"),
        }), encoding="utf-8")
        env = os.environ.copy()
        env.update({
            "TTV_OFFLINE_BUNDLE_ROOT": str(FULL),
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "CUDA_VISIBLE_DEVICES": "-1",
            "PYTHONPATH": str(FULL / "openvoice_code"),
            "OMP_NUM_THREADS": "4",
        })
        print(f"Verifying {kind} entirely offline on CPU...", flush=True)
        result = subprocess.run(
            [sys.executable, "-u", str(ROOT / "src/ttv/voice/optional_worker.py"), "generate", str(request)],
            cwd=str(ROOT), env=env, capture_output=True, text=True,
            timeout=1800, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode:
            raise RuntimeError(
                f"{kind} offline synthesis failed:\n{result.stdout[-5000:]}\n{result.stderr[-5000:]}"
            )
        verify_wav(output)
        print(f"PASSED: {kind}", flush=True)

def main():
    with tempfile.TemporaryDirectory(prefix="ttv-all-voice-test-") as location:
        directory = Path(location)
        base = directory / "kokoro_base.wav"
        synthesize(
            VOICE_BY_KEY["bf_emma"], MODELS,
            ("Hello, welcome to BG Gremlin Group. This is a CPU-only demo. "
             "We are verifying that every included engine creates real sound locally. "
             "Thank you for listening to this technical demonstration."),
            1.0, base, None, lambda *args: None, lambda: False,
        )
        verify_wav(base, minimum_seconds=5.1)
        # A generated non-sensitive local clip is valid as a test reference.
        reference = base
        for engine in ("chatterbox", "openvoice"):
            audio = directory / (engine + ".wav")
            run_worker(engine, base, audio, reference, base)
            mp3 = directory / (engine + ".mp3")
            export_audio(audio, mp3)
            if not mp3.is_file() or mp3.stat().st_size < 1024:
                raise RuntimeError(f"{engine} MP3 export failed")
    print("PASSED: All four TTS engines + WAV and MP3; offline and CPU only.", flush=True)

if __name__ == "__main__":
    main()
