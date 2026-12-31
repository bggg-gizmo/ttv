"""Checks for CPU engine install verification and native Nano expression tags.

These tests do not download checkpoints, invoke paid workflows or load PyTorch.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import ttv.core.optional_engines as optional_engines
from ttv.voice.optional_worker import SUPPORTED_NANO_TAGS, _chunks


class NanoExpressionTests(unittest.TestCase):
    def test_official_nano_tokenizer_expressions_are_all_available(self):
        self.assertEqual(len(SUPPORTED_NANO_TAGS), 19)
        self.assertEqual(len(set(SUPPORTED_NANO_TAGS)), 19)
        for tag in (
            "[angry]", "[happy]", "[crying]", "[whispering]",
            "[laugh]", "[chuckle]", "[clear throat]", "[sarcastic]",
        ):
            self.assertIn(tag, SUPPORTED_NANO_TAGS)
        self.assertNotIn("[screaming]", SUPPORTED_NANO_TAGS)
        self.assertNotIn("[sultry]", SUPPORTED_NANO_TAGS)

    def test_chunker_never_splits_a_tag_containing_whitespace(self):
        text = (
            "This is a long introduction for a voiceover recording. "
            "Now the speaker will do something expressive. "
            "[clear throat] And here are the words afterwards. "
            "[whispering] This is a secret. "
            "[laugh] That's funny!"
        )
        parts = _chunks(text, limit=72)
        self.assertGreater(len(parts), 2)
        self.assertTrue(all(len(p) <= 72 for p in parts))
        self.assertIn("[clear throat]", " ".join(parts))
        self.assertIn("[whispering]", " ".join(parts))
        self.assertIn("[laugh]", " ".join(parts))
        self.assertNotIn("[clear\nthroat]", "\n".join(parts))
        self.assertNotIn("[clear ", parts[-1])

    def test_chunker_keeps_long_tokens_without_losing_characters(self):
        token = "A" * 800
        pieces = _chunks(token, limit=260)
        self.assertEqual("".join(pieces), token)
        self.assertTrue(all(len(p) <= 260 for p in pieces))

    def test_tag_chunker_rejects_unworkably_small_chunk_limit(self):
        with self.assertRaises(ValueError):
            _chunks("Text [clear throat] text", limit=20)


class CpuReadinessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.python = self.root / "python.exe"
        self.python.write_bytes(b"interpreter test stub")

    def test_openvoice_checks_actual_isolated_python_imports_and_cpu(self):
        with patch('ttv.core.optional_engines.python_for', return_value=self.python), \
             patch('ttv.core.optional_engines._engine_environment', return_value={}), \
             patch('ttv.core.optional_engines._run') as run:
            optional_engines.verify_engine_runtime(
                "openvoice", lambda *_: None, lambda: False)
        run.assert_called_once()
        command = run.call_args.args[0]
        self.assertEqual(command[0], str(self.python))
        self.assertIn("torch.version.cuda is None", command[-1])
        self.assertIn("from openvoice.api import ToneColorConverter", command[-1])

    def test_chatterbox_checks_local_nano_assets_not_just_a_marker(self):
        root = self.root / "chatterbox"
        root.mkdir()
        local = self.root / "weights"
        local.mkdir()
        (root / "local_nano.json").write_text(
            json.dumps({"folder": str(local)}), encoding="utf-8")
        with patch('ttv.core.optional_engines.python_for', return_value=self.python), \
             patch('ttv.core.optional_engines.engine_home', return_value=self.root), \
             patch('ttv.core.optional_engines._engine_environment', return_value={}), \
             patch('ttv.core.optional_engines._run') as run, \
             patch('ttv.voice.voice_discovery.find_nano_models', return_value=local):
            optional_engines.verify_engine_runtime(
                "chatterbox", lambda *_: None, lambda: False)
        run.assert_called_once()
        self.assertIn("ChatterboxTurboTTS", run.call_args.args[0][-1])

    def test_missing_nano_assets_fail_even_after_successful_torch_import(self):
        (self.root / "chatterbox").mkdir()
        with patch('ttv.core.optional_engines.python_for', return_value=self.python), \
             patch('ttv.core.optional_engines.engine_home', return_value=self.root), \
             patch('ttv.core.optional_engines._engine_environment', return_value={}), \
             patch('ttv.core.optional_engines._run'):
            with self.assertRaisesRegex(RuntimeError, "model cache missing"):
                optional_engines.verify_engine_runtime(
                    "chatterbox", lambda *_: None, lambda: False)

    def test_legacy_engine_installs_get_a_once_only_validation_stamp(self):
        root = self.root / "openvoice"
        root.mkdir()
        with patch('ttv.core.optional_engines.engine_ready', return_value=True), \
             patch('ttv.core.optional_engines.engine_home', return_value=self.root), \
             patch('ttv.core.optional_engines.verify_engine_runtime') as verified:
            self.assertTrue(optional_engines.verify_existing_engine(
                "openvoice", lambda *_: None, lambda: False))
            self.assertTrue((root / ".cpu-verified-v1").is_file())
            self.assertTrue(optional_engines.verify_existing_engine(
                "openvoice", lambda *_: None, lambda: False))
        verified.assert_called_once()

    def test_broken_existing_engine_is_repaired_by_bootstrap(self):
        import ttv.voice.bootstrap_voices as bootstrap_voices
        source = self.root / "voices"
        source.mkdir()
        root = self.root / "chatterbox"
        root.mkdir()
        (root / ".ready-v1").write_text("installed", encoding="ascii")
        installed = {"openvoice": True, "chatterbox": False}

        def fake_ready(kind):
            if kind == "chatterbox":
                return (root / ".ready-v1").exists()
            return installed.get(kind, False)

        def fake_verify(kind, progress, cancelled):
            if kind == "chatterbox":
                raise RuntimeError("simulated broken CPU wheel")
            return True

        def fake_install(kind, progress, cancelled, voice_source=None):
            self.assertEqual(kind, "chatterbox")
            self.assertEqual(voice_source, source)
            self.assertFalse((root / ".ready-v1").exists())
            (root / ".ready-v1").write_text("repaired", encoding="ascii")

        with patch('ttv.voice.bootstrap_voices._print_inventory', return_value={}), \
             patch('ttv.voice.bootstrap_voices.ready', return_value=True), \
             patch('ttv.voice.bootstrap_voices.engine_ready', side_effect=fake_ready), \
             patch('ttv.voice.bootstrap_voices.verify_existing_engine', side_effect=fake_verify), \
             patch('ttv.voice.bootstrap_voices.engine_home', return_value=self.root), \
             patch('ttv.voice.bootstrap_voices.install_engine', side_effect=fake_install) as install, \
             patch('ttv.voice.bootstrap_voices.output_report_path',
                   return_value=self.root / "report.json"):
            result = bootstrap_voices.bootstrap(source)
        self.assertTrue(result["success"])
        self.assertEqual(install.call_count, 1)
        self.assertEqual(result["cloning_engines"]["chatterbox"],
                         "installed and verified CPU runtime")


if __name__ == "__main__":
    unittest.main()
