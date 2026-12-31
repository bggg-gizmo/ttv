"""Bounded speech rendering, checkpoint reuse and actual MP4 export checks."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import wave
from unittest.mock import patch

import numpy as np
from PIL import Image

import ttv.media.neural_avatar as neural_avatar
from ttv.media.avatar_studio import render_avatar
from ttv.voice.ttv_core import synthesize, VOICE_BY_KEY


class LongFormatTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.photo = self.root / "portrait.png"
        Image.new("RGB", (512, 512), (120, 80, 40)).save(self.photo)
        self.audio = self.root / "speech.wav"
        samples = (np.sin(np.arange(16000 * 9) * 2 * np.pi * 220 / 16000) * 5000).astype("<i2")
        with wave.open(str(self.audio), "wb") as recording:
            recording.setnchannels(1)
            recording.setsampwidth(2)
            recording.setframerate(16000)
            recording.writeframes(samples.tobytes())

    def test_kokoro_writes_segments_without_concatenating_entire_narration(self):
        class Voice:
            def create(self, *args, **kwargs):
                return np.ones(2400, dtype=np.float32) * .1, 24000
        output = self.root / "narration.wav"
        with patch('ttv.voice.ttv_core.ready', return_value=True), \
             patch('ttv.voice.ttv_core.located_model_files', return_value=[("", self.audio, 0)] * 2), \
             patch("kokoro_onnx.Kokoro", return_value=Voice()), \
             patch("numpy.concatenate", side_effect=AssertionError("Whole narration held in memory")):
            synthesize(VOICE_BY_KEY["bf_emma"], self.root,
                       "A sentence for a long narration. " * 60, 1., output,
                       None, lambda *_: None, lambda: False)
        with wave.open(str(output), "rb") as recording:
            self.assertGreater(recording.getnframes(), 2400 * 6)

    def test_still_image_and_full_audio_produce_playable_mp4(self):
        import imageio_ffmpeg
        output = self.root / "narrated.mp4"
        render_avatar(self.photo, self.audio, output, style="still", fps=15)
        result = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(output),
                                 "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"],
                                capture_output=True, timeout=60,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_neural_retry_reuses_verified_completed_sections(self):
        import imageio_ffmpeg
        actual_run = neural_avatar._run_checked
        attempts = []
        fail = True
        def worker(command, cwd, env, progress, cancelled, timeout=3600, stage="Preparing neural runtime"):
            nonlocal fail
            if "--source_image" not in command:
                return actual_run(command, cwd, env, progress, cancelled, timeout, stage)
            result = Path(command[command.index("--result_dir") + 1])
            attempts.append(result.parent.name)
            if result.parent.name == "segment_0001" and fail:
                raise RuntimeError("Interrupted test worker")
            audio = command[command.index("--driven_audio") + 1]
            actual_run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-f", "lavfi",
                        "-i", "color=c=blue:s=256x256:r=25", "-i", audio, "-shortest",
                        "-c:v", "libx264", "-preset", "ultrafast", "-threads", "2",
                        "-c:a", "aac", str(result / "render.mp4")], result, env, progress, cancelled)
        output = self.root / "resume.mp4"
        stages = []
        with patch('ttv.media.neural_avatar.neural_ready', return_value=True), \
             patch('ttv.media.neural_avatar._run_checked', side_effect=worker):
            with self.assertRaisesRegex(RuntimeError, "Interrupted"):
                neural_avatar.render_neural_avatar(self.photo, self.audio, output, size=256)
            checkpoint = output.with_name(output.name + ".ttv-render")
            self.assertTrue((checkpoint / "part_00000.mp4").is_file())
            self.assertFalse(output.exists())
            fail = False
            neural_avatar.render_neural_avatar(self.photo, self.audio, output, size=256,
                                                progress=lambda _, message: stages.append(message))
        self.assertEqual(attempts, ["segment_0000", "segment_0001", "segment_0001"])
        self.assertTrue(any("Reused saved" in message for message in stages))
        self.assertTrue(output.is_file())
        self.assertFalse(checkpoint.exists())

    def test_resume_refuses_changed_inputs(self):
        output = self.root / "changed.mp4"
        folder = output.with_name(output.name + ".ttv-render")
        folder.mkdir()
        (folder / "job.json").write_text(json.dumps({"photo_sha256": "other photo"}))
        with patch('ttv.media.neural_avatar.neural_ready', return_value=True):
            with self.assertRaisesRegex(ValueError, "Inputs or settings changed"):
                neural_avatar.render_neural_avatar(self.photo, self.audio, output)


if __name__ == "__main__":
    unittest.main()
