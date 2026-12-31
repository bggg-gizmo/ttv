"""Real MP3/MP4 reference-media checks using the bundled CPU FFmpeg binary.

Synthetic audio is used: no user recording, network access, GPU or external
FFmpeg installation is required. These run with the existing source tests.
"""
from __future__ import annotations

import hashlib
import math
import os
import struct
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path

import imageio_ffmpeg

from ttv.voice.character_studio import ActorLibrary
from ttv.core.optional_engines import normalise_reference


class ReferenceMediaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        self.speech = self.root / "sample.wav"
        with wave.open(str(self.speech), "wb") as writer:
            writer.setnchannels(1)
            writer.setsampwidth(2)
            writer.setframerate(24_000)
            writer.writeframes(
                b"".join(struct.pack("<h", round(
                    8_000 * math.sin(2 * math.pi * 330 * index / 24_000)
                )) for index in range(144_000))
            )

    def encode(self, *args: str) -> None:
        command = [
            self.ffmpeg, "-hide_banner", "-loglevel", "error",
            "-nostdin", "-y", *[str(arg) for arg in args],
        ]
        result = subprocess.run(
            command, capture_output=True, timeout=120,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode != 0:
            self.fail("FFmpeg fixture creation failed: "
                      + result.stderr.decode("utf-8", "replace"))

    def make_mp4(self, destination: Path, with_audio: bool = True) -> Path:
        arguments = [
            "-f", "lavfi", "-i", "color=c=black:s=128x128:r=1:d=6"
        ]
        if with_audio:
            arguments += ["-i", str(self.speech), "-c:v", "mpeg4",
                          "-c:a", "aac", "-shortest"]
        else:
            arguments += ["-c:v", "mpeg4", "-t", "6"]
        self.encode(*arguments, destination)
        self.assertTrue(destination.is_file())
        return destination

    def assert_reference_wav(self, filename: Path) -> None:
        self.assertTrue(filename.is_file())
        self.assertGreater(filename.stat().st_size, 24_000)
        with wave.open(str(filename), "rb") as voice:
            self.assertEqual(voice.getnchannels(), 1)
            self.assertEqual(voice.getsampwidth(), 2)
            self.assertEqual(voice.getframerate(), 24_000)
            self.assertGreater(voice.getnframes(), 24_000)
            self.assertLessEqual(voice.getnframes(), 24_000 * 20)

    def test_mp4_video_audio_is_extracted_for_both_voice_engines(self):
        recording = self.make_mp4(self.root / "my-voice.mp4")
        original_hash = hashlib.sha256(recording.read_bytes()).digest()
        for engine in ("chatterbox", "openvoice"):
            with self.subTest(engine=engine):
                output = self.root / (engine + "-reference.wav")
                normalise_reference(recording, output, lambda *_: None,
                                    lambda: False)
                self.assert_reference_wav(output)
                # Import produces a reusable actor profile with a WAV file;
                # the original MP4 isn't copied into the managed library.
                library = ActorLibrary(self.root / (engine + "-actors"))
                profile = library.add_profile("My speaking voice", recording, engine)
                self.assertEqual(profile.reference_file, profile.id + ".wav")
                managed = library.profile_reference(profile)
                self.assert_reference_wav(managed)
                self.assertEqual(
                    ActorLibrary(library.root).get_profile(profile.id), profile)
                self.assertEqual(
                    hashlib.sha256(recording.read_bytes()).digest(), original_hash)
                self.assertEqual(
                    list(library.references.glob("*.mp4")), [])

    def test_mp3_audio_is_still_accepted_and_normalised_for_synthesis(self):
        recording = self.root / "my-voice.mp3"
        self.encode("-i", self.speech, "-c:a", "libmp3lame",
                    "-q:a", "3", recording)
        output = self.root / "decoded.mp3-reference.wav"
        normalise_reference(recording, output, lambda *_: None,
                            lambda: False)
        self.assert_reference_wav(output)
        library = ActorLibrary(self.root / "mp3-actors")
        profile = library.add_profile("My MP3 voice", recording, "chatterbox")
        self.assertEqual(profile.reference_file, profile.id + ".mp3")
        self.assertEqual(library.profile_reference(profile).read_bytes(),
                         recording.read_bytes())

    def test_short_reference_is_rejected_without_leaving_partial_audio(self):
        output = self.root / "too-short.wav"
        with self.assertRaisesRegex(ValueError, "more than 7 seconds"):
            normalise_reference(self.speech, output, lambda *_: None,
                                lambda: False, min_seconds=7.0)
        self.assertFalse(output.exists())
        self.assertTrue(self.speech.is_file())

    def test_selected_reference_excerpt_has_the_requested_duration(self):
        original = self.speech.read_bytes()
        output = self.root / "selected-excerpt.wav"
        normalise_reference(self.speech, output, lambda *_: None, lambda: False,
                            start_seconds=1.25, duration_seconds=2.5)
        with wave.open(str(output), "rb") as audio:
            self.assertAlmostEqual(audio.getnframes() / audio.getframerate(), 2.5, places=2)
        self.assertEqual(self.speech.read_bytes(), original)

    def test_invalid_reference_range_is_rejected_before_encoding(self):
        output = self.root / "invalid.wav"
        with self.assertRaises(ValueError):
            normalise_reference(self.speech, output, lambda *_: None, lambda: False,
                                start_seconds=-2, duration_seconds=10)
        self.assertFalse(output.exists())

    def test_mp4_without_audio_stream_is_rejected_without_saving_profile(self):
        recording = self.make_mp4(self.root / "silent-video.mp4", with_audio=False)
        library = ActorLibrary(self.root / "no-audio-library")
        output = self.root / "never-usable.wav"
        with self.assertRaises(RuntimeError):
            normalise_reference(recording, output, lambda *_: None,
                                lambda: False)
        self.assertFalse(output.exists())
        with self.assertRaises(RuntimeError):
            library.add_profile("No audio", recording, "openvoice")
        self.assertEqual(library.profiles, [])
        self.assertFalse(list(library.references.glob("*.partial")))
        self.assertFalse(list(library.references.glob("*.wav")))

    def test_conversion_cannot_overwrite_the_original_recording(self):
        recording = self.make_mp4(self.root / "original-video.mp4")
        before = recording.read_bytes()
        with self.assertRaisesRegex(ValueError, "must not replace"):
            normalise_reference(recording, recording, lambda *_: None,
                                lambda: False)
        self.assertEqual(recording.read_bytes(), before)

    def test_cancelled_mp4_import_never_modifies_original_or_library(self):
        recording = self.make_mp4(self.root / "cancel-me.mp4")
        original = recording.read_bytes()
        library = ActorLibrary(self.root / "cancel-actors")
        with self.assertRaises(InterruptedError):
            library.add_profile(
                "Cancelled", recording, "chatterbox",
                cancelled=lambda: True)
        self.assertEqual(library.profiles, [])
        self.assertEqual(recording.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
