"""Build-time end-to-end CPU-only audio verification.

Use the staged offline model library: real Kokoro and Piper inference, WAV playback
format validation and MP3 export. Build fails rather than shipping a broken EXE.
"""
from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import tempfile
import wave

from ttv.voice.ttv_core import VOICE_BY_KEY, export_audio, ready, synthesize


def main() -> None:
    voices = Path(__file__).resolve().parents[1] / "bundle" / "voices"
    cases = ("bf_emma", "piper_cori_medium")
    with tempfile.TemporaryDirectory(prefix="ttv-smoke-") as folder:
        temporary = Path(folder)
        for key in cases:
            voice = VOICE_BY_KEY[key]
            if not ready(voice, voices):
                raise RuntimeError(f"Cannot perform voice engine smoke test: missing {key} model.")
            wav = temporary / f"{key}.wav"
            mp3 = temporary / f"{key}.mp3"
            print(f"Verifying {voice.engine} synthesis ({voice.name})...", flush=True)
            synthesize(voice, voices,
                       "Welcome to BG Gremlin Group. Your voiceover is ready.",
                       1.0, wav, None,
                       lambda progress, message: print(f"  {progress * 100:.0f}% {message}", flush=True)
                       if progress == 1.0 else None,
                       lambda: False)
            with wave.open(str(wav), "rb") as audio:
                if audio.getnframes() < 2400 or audio.getframerate() < 16000:
                    raise RuntimeError(f"Invalid output audio for {voice.name}")
            export_audio(wav, mp3)
            if not mp3.is_file() or mp3.stat().st_size < 1024:
                raise RuntimeError(f"Invalid MP3 export for {voice.name}")
            print(f"  PASSED: {voice.name} WAV and MP3 export", flush=True)
    print("All CPU-only audio smoke tests passed.", flush=True)


if __name__ == "__main__":
    main()
