"""Offline regression tests for per-user voice discovery and first-run setup.

No test downloads a model, runs Windows installers, or changes the user's voice
folder. Temporary voices and ZIP assets are created beneath a sandbox only.
"""
from __future__ import annotations

import importlib

import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import ttv.voice.bootstrap_voices as bootstrap_voices
import ttv.voice.voice_discovery as voice_discovery
from ttv.voice.ttv_core import VOICE_BY_KEY, default_voice_directory, model_files


class VoicePathDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_windows_desktop_uses_current_user_not_a_hardcoded_account(self):
        existing = self.root / "Desktop" / "TextToVoice" / "voices"
        existing.mkdir(parents=True)
        with patch.object(Path, "home", return_value=self.root), \
             patch.dict(os.environ, {"TTV_VOICE_SOURCE": ""}):
            self.assertEqual(voice_discovery.choose_voice_source(), existing)
            self.assertEqual(default_voice_directory(), existing)
            self.assertEqual(voice_discovery.choose_voice_source().relative_to(self.root),
                             Path("Desktop/TextToVoice/voices"))

    def test_onedrive_desktop_is_reused_when_normal_desktop_is_absent(self):
        existing = self.root / "OneDrive" / "Desktop" / "TextToVoice" / "voices"
        existing.mkdir(parents=True)
        with patch.object(Path, "home", return_value=self.root), \
             patch.dict(os.environ, {"TTV_VOICE_SOURCE": ""}):
            self.assertEqual(voice_discovery.choose_voice_source(), existing)
            self.assertEqual(default_voice_directory(), existing)

    def test_explicit_voice_override_takes_precedence(self):
        custom = self.root / "My Models"
        custom.mkdir()
        with patch.dict(os.environ, {"TTV_VOICE_SOURCE": str(custom)}):
            self.assertEqual(voice_discovery.choose_voice_source(), custom)
            self.assertEqual(default_voice_directory(), custom)

    def test_invalid_explicit_path_is_not_silently_replaced(self):
        invalid = self.root / "missing-model-folder"
        with self.assertRaises(FileNotFoundError):
            voice_discovery.choose_voice_source(invalid)
        with patch.dict(os.environ, {"TTV_VOICE_SOURCE": str(invalid)}):
            with self.assertRaises(FileNotFoundError):
                voice_discovery.choose_voice_source()

    def test_real_source_checkouts_detected_without_checkpoints(self):
        openvoice = self.root / "OpenVoice-main" / "openvoice"
        openvoice.mkdir(parents=True)
        for file in ("api.py", "__init__.py", "se_extractor.py"):
            (openvoice / file).write_text("# test source", encoding="utf-8")
        chatterbox = self.root / "chatterbox-master" / "src" / "chatterbox"
        chatterbox.mkdir(parents=True)
        for file in ("tts_turbo.py", "__init__.py"):
            (chatterbox / file).write_text("# test source", encoding="utf-8")
        (chatterbox.parent.parent / "pyproject.toml").write_text(
            "[build-system]\n", encoding="utf-8")
        self.assertEqual(voice_discovery.find_openvoice_code(self.root),
                         openvoice.parent)
        self.assertEqual(voice_discovery.find_chatterbox_code(self.root),
                         chatterbox.parent.parent)
        self.assertIsNone(voice_discovery.find_openvoice_converter(self.root))
        self.assertIsNone(voice_discovery.find_nano_models(self.root))

    def test_incomplete_nano_checkpoint_does_not_count_as_ready(self):
        folder = self.root / "nano"
        folder.mkdir()
        (folder / "t3_nano_v1.safetensors").write_bytes(b"x" * 200)
        with patch.dict(voice_discovery.NANO_REQUIRED,
                        {"t3_nano_v1.safetensors": 100, "missing.json": 1},
                        clear=True):
            self.assertIsNone(voice_discovery.find_nano_models(self.root))
            (folder / "missing.json").write_bytes(b"x")
            self.assertEqual(voice_discovery.find_nano_models(self.root), folder)

    def test_missing_library_is_not_created_by_scan(self):
        missing = self.root / "no voices"
        report = voice_discovery.discover(missing)
        self.assertFalse(missing.exists())
        self.assertEqual(len(report.missing_voices), len(
            importlib.import_module('ttv.voice.ttv_core').CATALOGUE))


class BootstrapSafetyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_status_only_performs_no_installations(self):
        source = self.root / "voices"
        source.mkdir()
        with patch('ttv.voice.bootstrap_voices.install_voice') as download, \
             patch('ttv.voice.bootstrap_voices.install_engine') as install:
            result = bootstrap_voices.bootstrap(source, status_only=True)
        download.assert_not_called()
        install.assert_not_called()
        self.assertEqual(result["mode"], "status-only")
        self.assertFalse(bootstrap_voices.RESULT_NAME in os.listdir(source))

    def test_installed_engines_are_reused_without_reinstallation(self):
        source = self.root / "voices"
        source.mkdir()
        report_path = self.root / "report.json"
        with patch('ttv.voice.bootstrap_voices._print_inventory', return_value={}), \
             patch('ttv.voice.bootstrap_voices.ready', return_value=True), \
             patch('ttv.voice.bootstrap_voices.engine_ready', return_value=True), \
             patch('ttv.voice.bootstrap_voices.verify_existing_engine', return_value=True), \
             patch('ttv.voice.bootstrap_voices.install_engine') as install, \
             patch('ttv.voice.bootstrap_voices.install_voice') as download, \
             patch('ttv.voice.bootstrap_voices.output_report_path', return_value=report_path):
            result = bootstrap_voices.bootstrap(source)
        install.assert_not_called()
        download.assert_not_called()
        self.assertTrue(result["success"])
        self.assertIn("chatterbox", result["cloning_engines"])
        self.assertIn("openvoice", result["cloning_engines"])
        self.assertTrue(report_path.exists())

    def test_failed_optional_engine_does_not_block_other_engine(self):
        source = self.root / "voices"
        source.mkdir()
        installed = set()

        def simulate_install(kind, progress, cancelled, voice_source=None):
            self.assertEqual(voice_source, source)
            if kind == "chatterbox":
                raise RuntimeError("Simulated unavailable network")
            installed.add(kind)

        with patch('ttv.voice.bootstrap_voices._print_inventory', return_value={}), \
             patch('ttv.voice.bootstrap_voices.ready', return_value=True), \
             patch('ttv.voice.bootstrap_voices.engine_ready',
                   side_effect=lambda kind: kind in installed), \
             patch('ttv.voice.bootstrap_voices.install_engine',
                   side_effect=simulate_install), \
             patch('ttv.voice.bootstrap_voices.output_report_path',
                   return_value=self.root / "report.json"):
            result = bootstrap_voices.bootstrap(source)
        self.assertFalse(result["success"])
        self.assertIn("openvoice", installed)
        self.assertTrue(result["cloning_engines"]["openvoice"].startswith("installed"))
        self.assertEqual(len(result["errors"]), 1)

    def test_preexisting_piper_zip_supplies_models_without_download(self):
        source = self.root / "voices"
        source.mkdir()
        voice = VOICE_BY_KEY["piper_alba"]
        files = model_files(voice, source)
        archive = source / "piper-backup.zip"
        config = json.dumps({"audio": {"sample_rate": 22050}, "dummy": "x" * 130})
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("nested/" + files[0][1].name, b"test model" * 130_000)
            z.writestr("nested/" + files[1][1].name, config)
        with patch('ttv.voice.ttv_core.bundled_voice_directory',
                   return_value=self.root / "no bundled models"):
            self.assertTrue(bootstrap_voices.reuse_piper_archive(voice, source))
            self.assertTrue(files[0][1].is_file())
            self.assertTrue(files[1][1].is_file())
            self.assertFalse(bootstrap_voices.reuse_piper_archive(voice, source))
        self.assertTrue(archive.is_file())

    def test_unrelated_piper_zip_is_not_extracted(self):
        source = self.root / "voices"
        source.mkdir()
        voice = VOICE_BY_KEY["piper_alba"]
        archive = source / "unrelated.zip"
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("../../unrelated.exe", b"executable bytes")
        self.assertFalse(bootstrap_voices.reuse_piper_archive(voice, source))
        self.assertFalse((source / "unrelated.exe").exists())
        self.assertFalse((self.root / "unrelated.exe").exists())

    def test_imports_valid_existing_kokoro_pt_styles_without_altering_original(self):
        source = self.root / "voices"
        source.mkdir()
        original = source / "bf_custom.pt"
        original.write_bytes(b"existing style data" * 15)
        style_root = self.root / "converted"
        imported = style_root / "bf_custom.npy"

        def simulate_import(path, progress, cancelled):
            self.assertEqual(path, original)
            style_root.mkdir(parents=True, exist_ok=True)
            imported.write_bytes(b"converted test style")
            return imported

        with patch('ttv.voice.bootstrap_voices._print_inventory', return_value={}), \
             patch('ttv.voice.bootstrap_voices.ready', return_value=True), \
             patch('ttv.voice.bootstrap_voices.engine_ready', return_value=True), \
             patch('ttv.voice.bootstrap_voices.verify_existing_engine', return_value=True), \
             patch('ttv.voice.bootstrap_voices.imported_style_root', return_value=style_root), \
             patch('ttv.voice.bootstrap_voices.import_kokoro_pt',
                   side_effect=simulate_import) as converter, \
             patch('ttv.voice.bootstrap_voices.output_report_path',
                   return_value=self.root / "report.json"):
            report = bootstrap_voices.bootstrap(source)
        converter.assert_called_once()
        self.assertTrue(original.exists())
        self.assertEqual(original.read_bytes(), b"existing style data" * 15)
        self.assertEqual(report["kokoro_pt_styles"]["bf_custom"], "imported .npy style")
        self.assertTrue(imported.exists())

    def test_windows_cmd_runs_bootstrap_even_with_existing_python_env(self):
        script = (Path(__file__).resolve().parents[1] / "run_windows.cmd").read_text(
            encoding="utf-8")
        self.assertIn("if not errorlevel 1 goto source_selftest", script)
        self.assertIn(':source_selftest', script)
        self.assertIn("-m ttv.voice.bootstrap_voices", script)
        self.assertIn("TTV_SKIP_VOICE_BOOTSTRAP", script)
        self.assertIn('if defined TTV_VOICE_SOURCE (', script)
        self.assertLess(script.index(":prepare_voices"), script.index(":launch"))
        self.assertLess(script.index(":launch"), script.index('"%TTV_ENV_PY%" main.py'))


if __name__ == "__main__":
    unittest.main()
