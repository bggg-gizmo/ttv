import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ttv.voice.ttv_core import (
    CATALOGUE, VOICE_BY_KEY, Voice, export_audio, model_files,
    ready, settings_file, split_text, speaker_options,
)


class VoiceLibraryTests(unittest.TestCase):
    def test_voice_catalogue_unique(self):
        keys = [v.key for v in CATALOGUE]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertIn("bf_emma", VOICE_BY_KEY)
        self.assertIn("piper_cori_high", VOICE_BY_KEY)

    def test_kokoro_model_shared_across_voices(self):
        with tempfile.TemporaryDirectory() as temp:
            a = model_files(VOICE_BY_KEY["bf_emma"], Path(temp))
            b = model_files(VOICE_BY_KEY["bf_lily"], Path(temp))
            self.assertEqual([p for _, p, _ in a], [p for _, p, _ in b])
            self.assertTrue(all(p.is_relative_to(temp) for _, p, _ in a))

    def test_piper_model_download_structure(self):
        with tempfile.TemporaryDirectory() as temp:
            files = model_files(VOICE_BY_KEY["piper_alba"], Path(temp))
            self.assertEqual(len(files), 2)
            self.assertTrue(files[0][0].endswith("en_GB-alba-medium.onnx"))
            self.assertTrue(files[1][0].endswith("en_GB-alba-medium.onnx.json"))
            # A previous local build may have already staged bundled models.
            # Isolate this test from the project-wide staging directory.
            with patch('ttv.voice.ttv_core.bundled_voice_directory',
                       return_value=Path(temp) / "nonexistent-bundle"):
                self.assertFalse(ready(VOICE_BY_KEY["piper_alba"], Path(temp)))

    def test_split_text_preserves_every_word(self):
        text = "This is a sample narration! " * 47
        segments = split_text(text, max_chars=92)
        self.assertGreater(len(segments), 1)
        self.assertTrue(all(len(part) <= 92 for part in segments))
        self.assertEqual(" ".join(segments), " ".join(text.split()))

    def test_split_long_token_without_losing_text(self):
        text = "A" * 650
        self.assertEqual("".join(split_text(text)), text)
        self.assertTrue(all(len(chunk) <= 260 for chunk in split_text(text)))

    def test_empty_text_has_no_segments(self):
        self.assertEqual(split_text("  \n  \t"), [])

    def test_unknown_extension_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                export_audio(Path(directory) / "source.wav",
                             Path(directory) / "test.ogg")

    def test_wav_export_copies_original(self):
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory) / "original.wav"
            original.write_bytes(b"test wav payload")
            output = Path(directory) / "copy.wav"
            export_audio(original, output)
            self.assertEqual(output.read_bytes(), original.read_bytes())

    def test_speaker_options_default_when_voice_not_installed(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch('ttv.voice.ttv_core.bundled_voice_directory',
                       return_value=Path(directory) / "nonexistent-bundle"):
                self.assertEqual(
                    speaker_options(VOICE_BY_KEY["piper_vctk"], Path(directory)),
                    [("Default speaker", None)]
                )


if __name__ == "__main__":
    unittest.main()
