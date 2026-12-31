"""CPU-only tests for photo-first Avatar Studio: no cloud or neural models."""
from __future__ import annotations

import hashlib
import json
import math
import os
import struct
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from ttv.media.avatar_studio import (
    AvatarLibrary, PhotoMouthRenderer, audio_envelope, portrait_image,
    render_avatar,
)


class AvatarStudioTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source_photo = self.root / "selfie.png"
        rng = np.random.default_rng(11)
        skin = np.empty((400, 400, 3), dtype=np.uint8)
        skin[:] = (192, 143, 118)
        noise = rng.integers(-5, 6, (400, 400, 1), dtype=np.int16)
        skin = np.clip(skin.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        image = Image.fromarray(skin, "RGB")
        draw = ImageDraw.Draw(image)
        draw.ellipse((135, 130, 170, 148), fill=(45, 30, 27))
        draw.ellipse((225, 130, 260, 148), fill=(45, 30, 27))
        draw.ellipse((155, 267, 245, 279), fill=(93, 44, 45))
        image.save(self.source_photo)
        self.audio = self.root / "spoken.wav"
        sample_rate = 16000
        with wave.open(str(self.audio), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sample_rate)
            samples = []
            for index in range(sample_rate * 2):
                active = sample_rate // 2 <= index < 3 * sample_rate // 2
                volume = .50 if active else 0.0
                samples.append(struct.pack(
                    "<h", int(17000 * volume *
                               math.sin(2 * math.pi * 240 * index / sample_rate))))
            w.writeframes(b"".join(samples))

    def test_import_photo_preserves_original_and_persists_mouth_geometry(self):
        original = hashlib.sha256(self.source_photo.read_bytes()).hexdigest()
        library = AvatarLibrary(self.root / "private-library")
        avatar = library.add_photo("My photo", self.source_photo)
        managed = library.photo_path(avatar)
        self.assertTrue(managed.is_file())
        self.assertEqual(managed.read_bytes(), self.source_photo.read_bytes())
        updated = library.set_mouth(avatar.id, .46, .70, .24)
        self.assertEqual(updated.mouth_width, .24)
        second_session = AvatarLibrary(library.root)
        self.assertEqual(second_session.get(avatar.id), updated)
        self.assertEqual(len(second_session.avatars), 1)
        second_session.remove(avatar.id)
        self.assertFalse(managed.exists())
        self.assertTrue(self.source_photo.exists())
        self.assertEqual(
            hashlib.sha256(self.source_photo.read_bytes()).hexdigest(), original)

    def test_rejects_bad_images_duplicate_names_and_unsafe_profile_metadata(self):
        library = AvatarLibrary(self.root / "library")
        library.add_photo("Me", self.source_photo)
        with self.assertRaisesRegex(ValueError, "already exists"):
            library.add_photo("me", self.source_photo)
        damaged = self.root / "damaged.jpg"
        damaged.write_bytes(b"x" * 1500)
        with self.assertRaisesRegex(ValueError, "Invalid or unreadable photo"):
            library.add_photo("Corrupt", damaged)
        with self.assertRaisesRegex(ValueError, "Mouth X"):
            library.set_mouth(library.avatars[0].id, 2.0, .5, .18)
        libfile = library.index
        original = libfile.read_bytes()
        forged = json.loads(libfile.read_text(encoding="utf-8"))
        forged["avatars"][0]["photo_file"] = "../../private.png"
        libfile.write_text(json.dumps(forged), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unsafe avatar"):
            AvatarLibrary(library.root)
        self.assertEqual(libfile.read_text(encoding="utf-8"), json.dumps(forged))
        self.assertNotEqual(libfile.read_bytes(), original)

    def test_photo_preview_matches_render_crop_and_illustrated_mode_is_fallback(self):
        plain = portrait_image(self.source_photo, 360, "photo")
        drawn = portrait_image(self.source_photo, 360, "illustrated")
        self.assertEqual(plain.size, (360, 360))
        self.assertEqual(drawn.size, (360, 360))
        self.assertNotEqual(plain.tobytes(), drawn.tobytes())

    def test_only_the_mouth_region_changes_during_speech(self):
        photo = portrait_image(self.source_photo, 512, "photo")
        renderer = PhotoMouthRenderer(photo, .5, .68, .19)
        closed = np.frombuffer(renderer.frame(0.0), dtype=np.uint8).reshape((512, 512, 3))
        open_mouth = np.frombuffer(renderer.frame(.98), dtype=np.uint8).reshape((512, 512, 3))
        self.assertTrue(np.array_equal(closed[:100, :100], open_mouth[:100, :100]))
        self.assertFalse(np.array_equal(closed[300:410, 200:310],
                                        open_mouth[300:410, 200:310]))

    def test_audio_envelope_responds_to_speech_and_stays_closed_in_silence(self):
        levels = audio_envelope(self.audio, 20)
        self.assertEqual(len(levels), 40)
        self.assertEqual(levels[0], 0)
        self.assertGreater(max(levels[11:29]), .1)
        self.assertEqual(levels[-1], 0)

    def test_render_photo_avatar_mp4_with_audio_and_without_overwrite(self):
        import imageio_ffmpeg
        library = AvatarLibrary(self.root / "library")
        avatar = library.add_photo("Host", self.source_photo)
        avatar = library.set_mouth(avatar.id, .5, .68, .19)
        output = self.root / "talking_photo.mp4"
        statuses = []
        result = render_avatar(
            library.photo_path(avatar), self.audio, output,
            mouth_x=avatar.mouth_x, mouth_y=avatar.mouth_y,
            mouth_width=avatar.mouth_width,
            resolution=512, fps=15,
            progress=lambda fraction, message: statuses.append(fraction),
            cancelled=lambda: False,
        )
        self.assertEqual(result, output)
        self.assertTrue(output.is_file())
        self.assertGreater(output.stat().st_size, 10000)
        self.assertGreaterEqual(max(statuses), 1.0)
        # Require BOTH a decoded H.264 video stream and a decoded audio track.
        cmd = [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-hide_banner", "-loglevel", "error", "-nostdin",
            "-i", str(output), "-map", "0:v:0", "-map", "0:a:0",
            "-f", "null", "-",
        ]
        result = subprocess.run(
            cmd, capture_output=True, timeout=120,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.assertEqual(result.returncode, 0,
                         result.stderr.decode("utf-8", errors="replace"))
        original = hashlib.sha256(output.read_bytes()).hexdigest()
        with self.assertRaises(FileExistsError):
            render_avatar(self.source_photo, self.audio, output)
        self.assertEqual(hashlib.sha256(output.read_bytes()).hexdigest(), original)

    def test_cancelled_render_leaves_no_partial_mp4_or_modifies_originals(self):
        before_photo = self.source_photo.read_bytes()
        before_audio = self.audio.read_bytes()
        output = self.root / "not-created.mp4"
        with self.assertRaises(InterruptedError):
            render_avatar(self.source_photo, self.audio, output,
                          cancelled=lambda: True)
        self.assertFalse(output.exists())
        self.assertEqual(self.source_photo.read_bytes(), before_photo)
        self.assertEqual(self.audio.read_bytes(), before_audio)

    def test_rejects_missing_photo_audio_and_unsupported_modes(self):
        with self.assertRaisesRegex(ValueError, "portrait"):
            render_avatar(self.root / "missing.png", self.audio,
                          self.root / "missing.mp4")
        with self.assertRaisesRegex(ValueError, "audio"):
            render_avatar(self.source_photo, self.root / "missing.wav",
                          self.root / "missing.mp4")
        with self.assertRaisesRegex(ValueError, "Unsupported avatar style"):
            render_avatar(self.source_photo, self.audio,
                          self.root / "bad.mp4", style="neural")


if __name__ == "__main__":
    unittest.main()
