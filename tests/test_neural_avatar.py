"""Deterministic CPU neural-avatar integration tests; no model downloads.

Real FFmpeg muxing and the full TTV renderer path are tested. Neural model
checkpoints are explicitly mocked because first-launch tests must not download
gigabytes or require a GPU.
"""
from __future__ import annotations

import hashlib
import io
import math
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
import zipfile
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import ttv.media.neural_avatar as neural_avatar
from ttv.media.avatar_studio import render_avatar


class _Response(io.BytesIO):
    def __init__(self, content: bytes, *, status: int, headers: dict):
        super().__init__(content)
        self.status = status
        self.headers = headers


class NeuralAvatarInstallerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def test_neural_models_use_official_sources_and_real_checksums(self):
        self.assertEqual(len(neural_avatar.MODEL_ASSETS), 5)
        for asset in neural_avatar.MODEL_ASSETS:
            with self.subTest(name=asset.path):
                self.assertTrue(asset.url.startswith("https://github.com/"))
                self.assertGreater(asset.size, 10_000_000)
                self.assertEqual(len(asset.sha256), 64)
                self.assertNotIn("example", asset.sha256)
        self.assertEqual(
            neural_avatar.SADTALKER_COMMIT,
            "cd4c0465ae0b54a6f85af57f5c65fec9fe23e7f8",
        )

    def test_resume_partial_model_download_and_check_sha256(self):
        payload = b"neural-checkpoint-bytes" * 200
        model = neural_avatar.VerifiedModel(
            "models/test.safetensors", "https://github.com/official/model",
            len(payload), hashlib.sha256(payload).hexdigest())
        folder = self.root / "models"
        folder.mkdir()
        partial = folder / "test.safetensors.partial"
        cut = len(payload) // 2
        partial.write_bytes(payload[:cut])
        headers_seen = []

        def open_url(request, timeout):
            headers_seen.append(request.get_header("Range"))
            return _Response(
                payload[cut:], status=206,
                headers={"Content-Range":
                         f"bytes {cut}-{len(payload) - 1}/{len(payload)}"})

        with patch('ttv.media.neural_avatar.urllib.request.urlopen', side_effect=open_url):
            neural_avatar._download_resumable(
                model, self.root, lambda *_: None, lambda: False)
        self.assertEqual(headers_seen, [f"bytes={cut}-"])
        target = self.root / model.path
        self.assertEqual(target.read_bytes(), payload)
        self.assertFalse(partial.exists())
        with patch('ttv.media.neural_avatar.urllib.request.urlopen') as network:
            neural_avatar._download_resumable(
                model, self.root, lambda *_: None, lambda: False)
        network.assert_not_called()

    def test_pin_specific_upstream_commit_and_preserve_source_files(self):
        root = self.root
        archive = root / "sadtalker-source.zip"
        prefix = "SadTalker-" + neural_avatar.SADTALKER_COMMIT + "/"
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr(prefix + "inference.py", "print('official source')\n")
            z.writestr(prefix + "src/config/similarity_Lm3D_all.mat", b"MAT")
            z.writestr(prefix + "LICENSE", b"Apache-2.0 license")
        neural_avatar._download_code(root, lambda *_: None, lambda: False)
        self.assertEqual(
            (root / "code/inference.py").read_text(encoding="utf-8"),
            "print('official source')\n")
        self.assertTrue((root / "code/LICENSE").is_file())
        self.assertTrue(archive.is_file())

    def test_source_archive_rejects_path_traversal(self):
        archive = self.root / "sadtalker-source.zip"
        prefix = "SadTalker-" + neural_avatar.SADTALKER_COMMIT + "/"
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr(prefix + "../../escaped.txt", b"secret")
            z.writestr(prefix + "inference.py", b"test")
            z.writestr(prefix + "src/config/similarity_Lm3D_all.mat", b"MAT")
        with self.assertRaisesRegex(ValueError, "Unsafe path"):
            neural_avatar._download_code(self.root, lambda *_: None, lambda: False)
        self.assertFalse((self.root / "escaped.txt").exists())

    def test_neural_readiness_requires_models_source_and_interpreter(self):
        root = self.root
        code = root / "code"
        (code / "src/config").mkdir(parents=True)
        (code / "src/config/similarity_Lm3D_all.mat").write_bytes(b"MAT")
        (code / "inference.py").write_text("print('source')", encoding="utf-8")
        (root / neural_avatar.INSTALL_MARKER).write_text("installed", encoding="utf-8")
        python = root / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        python.parent.mkdir(parents=True)
        python.write_bytes(b"fake interpreter")
        model = neural_avatar.VerifiedModel("checkpoints/weights.bin",
                "https://github.com/test/weights", 6, hashlib.sha256(b"WEIGHT").hexdigest())
        (code / "checkpoints").mkdir()
        (code / model.path).write_bytes(b"WEIGHT")
        with patch('ttv.media.neural_avatar.neural_home', return_value=root), \
             patch('ttv.media.neural_avatar.MODEL_ASSETS', (model,)):
            self.assertTrue(neural_avatar.neural_ready())
            (code / model.path).unlink()
            self.assertFalse(neural_avatar.neural_ready())


class NeuralAvatarRenderingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.portrait = self.root / "myface.png"
        Image.new("RGB", (512, 512), color=(190, 138, 117)).save(self.portrait)
        self.voice = self.root / "voice.wav"
        with wave.open(str(self.voice), "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(16000)
            file.writeframes(b"".join(
                struct.pack("<h", int(5000 * math.sin(2 * math.pi * 260 * n / 16000)))
                for n in range(16000 * 9)))

    def test_neural_selection_does_not_silently_fall_back_without_model(self):
        destination = self.root / "should-not-exist.mp4"
        with patch('ttv.media.neural_avatar.neural_ready', return_value=False):
            with self.assertRaisesRegex(RuntimeError, "run_windows.cmd"):
                render_avatar(self.portrait, self.voice, destination,
                              style="neural512", resolution=512)
        self.assertFalse(destination.exists())

    def test_neural_high_quality_requests_512px_weights(self):
        destination = self.root / "high-quality.mp4"
        with patch('ttv.media.neural_avatar.render_neural_avatar',
                   return_value=destination) as render:
            result = render_avatar(
                self.portrait, self.voice, destination,
                style="neural512", resolution=720, fps=24)
        self.assertEqual(result, destination)
        self.assertEqual(render.call_args.kwargs["size"], 512)
        self.assertEqual(render.call_args.kwargs["resolution"], 720)
        self.assertEqual(render.call_args.kwargs["fps"], 24)

    def test_low_memory_setting_requests_256px_neural_weights(self):
        destination = self.root / "low-memory.mp4"
        with patch('ttv.media.neural_avatar.render_neural_avatar',
                   return_value=destination) as render:
            result = render_avatar(
                self.portrait, self.voice, destination,
                style="neural256", resolution=512, fps=15)
        self.assertEqual(result, destination)
        self.assertEqual(render.call_args.kwargs["size"], 256)

    def test_complete_neural_pipeline_merges_real_mp4_audio_without_model_download(self):
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        real_run = neural_avatar._run_checked
        inferred: list[tuple[int, int]] = []

        def fake_neural_worker(command, cwd, env, progress, cancelled, timeout=3600,
                               stage="Preparing neural runtime"):
            if "--source_image" not in command:
                return real_run(command, cwd, env, progress, cancelled, timeout, stage)
            self.assertIn("--cpu", command)
            self.assertEqual(command[command.index("--batch_size") + 1], "1")
            self.assertEqual(command[command.index("--size") + 1], "256")
            audio = Path(command[command.index("--driven_audio") + 1])
            result_dir = Path(command[command.index("--result_dir") + 1])
            with wave.open(str(audio), "rb") as original:
                duration = original.getnframes() / original.getframerate()
            inferred.append((int(duration), len(inferred)))
            video = result_dir / "synthetic-neural-output.mp4"
            encode = subprocess.run([
                ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                "-f", "lavfi", "-i", "color=c=black:s=256x256:r=25",
                "-i", str(audio), "-c:v", "libx264", "-preset", "ultrafast",
                "-threads", "2", "-pix_fmt", "yuv420p", "-c:a", "aac",
                "-shortest", "-f", "mp4", str(video),
            ], capture_output=True, timeout=120,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.assertEqual(encode.returncode, 0,
                             encode.stderr.decode("utf-8", "replace"))
            progress(.6, "Neural worker test generated actual video/audio")

        finished = self.root / "combined.mp4"
        original_photo_hash = hashlib.sha256(self.portrait.read_bytes()).digest()
        original_audio_hash = hashlib.sha256(self.voice.read_bytes()).digest()
        stages = []
        with patch('ttv.media.neural_avatar.neural_ready', return_value=True), \
             patch('ttv.media.neural_avatar._run_checked', side_effect=fake_neural_worker), \
             patch('ttv.media.neural_avatar.neural_python', return_value=Path(sys.executable)):
            result = neural_avatar.render_neural_avatar(
                self.portrait, self.voice, finished,
                size=256, resolution=512, fps=20,
                progress=lambda p, message: stages.append((p, message)),
                cancelled=lambda: False)
        self.assertEqual(result, finished)
        self.assertTrue(finished.is_file())
        self.assertGreater(finished.stat().st_size, 10000)
        self.assertEqual(len(inferred), 2)
        self.assertEqual(stages[-1][0], 1.0)
        self.assertEqual(hashlib.sha256(self.portrait.read_bytes()).digest(),
                         original_photo_hash)
        self.assertEqual(hashlib.sha256(self.voice.read_bytes()).digest(),
                         original_audio_hash)
        verify = subprocess.run([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin",
            "-i", str(finished), "-map", "0:v:0", "-map", "0:a:0",
            "-f", "null", "-"
        ], capture_output=True, timeout=120,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.assertEqual(verify.returncode, 0,
                         verify.stderr.decode("utf-8", "replace"))

    def test_cancel_does_not_create_avatar_file_or_modify_originals(self):
        output = self.root / "cancelled.mp4"
        before = self.portrait.read_bytes()
        with patch('ttv.media.neural_avatar.neural_ready', return_value=True):
            with self.assertRaises(InterruptedError):
                neural_avatar.render_neural_avatar(
                    self.portrait, self.voice, output,
                    cancelled=lambda: True)
        self.assertFalse(output.exists())
        self.assertEqual(self.portrait.read_bytes(), before)

    def test_neural_export_never_replaces_an_existing_video(self):
        output = self.root / "existing.mp4"
        output.write_bytes(b"existing valuable export")
        with patch('ttv.media.neural_avatar.neural_ready', return_value=True):
            with self.assertRaises(FileExistsError):
                neural_avatar.render_neural_avatar(self.portrait, self.voice, output)
        self.assertEqual(output.read_bytes(), b"existing valuable export")


if __name__ == "__main__":
    unittest.main()
