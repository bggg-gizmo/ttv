"""First-run setup and uninstaller behaviour, without touching a real install.

Everything here points the modules at temporary directories, so a test run can
never delete or invent anything in the user's real %LOCALAPPDATA% or %APPDATA%.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ttv.core.first_run as first_run
import ttv.core.uninstall as uninstall


class FirstRunTests(unittest.TestCase):
    def test_every_component_states_a_download_size_and_detail(self):
        for component in first_run.COMPONENTS:
            self.assertGreater(component.download_gib, 0)
            self.assertTrue(component.detail.strip())
            self.assertTrue(component.label.strip())

    def test_built_in_voices_are_never_a_download(self):
        keys = {component.key for component in first_run.COMPONENTS}
        self.assertNotIn("kokoro", keys)
        self.assertNotIn("piper", keys)
        self.assertIn("Kokoro and Piper", first_run.BUILT_IN)

    def test_summary_reports_the_component_count_and_states_the_download(self):
        total = len(first_run.COMPONENTS)
        with mock.patch.object(first_run.Component, "installed", return_value=False):
            text = first_run.summary_text()
        self.assertIn(f"0 of {total}", text)
        self.assertIn("missing", text)
        self.assertIn("GiB of downloads", text)

    def test_summary_when_everything_is_present_offers_no_download(self):
        total = len(first_run.COMPONENTS)
        with mock.patch.object(first_run.Component, "installed", return_value=True):
            text = first_run.summary_text()
        self.assertIn(f"{total} of {total}", text)
        self.assertNotIn("missing", text)
        self.assertNotIn("GiB of downloads", text)

    def test_a_missing_pro_addon_never_triggers_the_setup_dialog(self):
        def installed(component):
            return component.tier != "pro"

        with tempfile.TemporaryDirectory() as temp:
            settings = Path(temp) / "settings.json"
            with mock.patch.object(first_run, "settings_path", return_value=settings),                  mock.patch.object(first_run.Component, "installed",
                                   autospec=True, side_effect=installed):
                self.assertFalse(first_run.needs_setup(),
                                 "a missing pro add-on must not nag on every launch")

    def test_a_missing_core_engine_does_trigger_the_setup_dialog(self):
        with tempfile.TemporaryDirectory() as temp:
            settings = Path(temp) / "settings.json"
            with mock.patch.object(first_run, "settings_path", return_value=settings),                  mock.patch.object(first_run.Component, "installed", return_value=False):
                self.assertTrue(first_run.needs_setup())

    def test_lite_tier_excludes_pro_addons(self):
        with mock.patch.object(first_run.Component, "installed", return_value=False):
            lite = {component.key for component in first_run.missing(tier="lite")}
            pro = {component.key for component in first_run.missing(tier="pro")}
        self.assertIn("lcm", lite)
        self.assertIn("depth", lite)
        self.assertNotIn("triposr", lite)
        self.assertIn("triposr", pro)

    def test_lite_addons_fit_the_stated_budget(self):
        lite = [c for c in first_run.COMPONENTS if c.tier == "lite"]
        total = sum(component.download_gib for component in lite)
        self.assertLess(total, 1.5, f"lite add-ons are {total:.2f} GiB")

    def test_components_with_a_url_state_an_exact_byte_size(self):
        for component in first_run.COMPONENTS:
            if component.url:
                self.assertGreater(component.size_bytes, 0, component.key)
                self.assertTrue(component.target)

    def test_install_missing_does_nothing_when_nothing_is_missing(self):
        with mock.patch.object(first_run.Component, "installed", return_value=True):
            report = first_run.install_missing()
        self.assertEqual(report, {"installed": [], "skipped": [], "failed": []})

    def test_cancellation_is_honoured_before_any_install(self):
        with mock.patch.object(first_run.Component, "installed", return_value=False):
            with self.assertRaises(InterruptedError):
                first_run.install_missing(cancelled=lambda: True)

    def test_a_failed_component_is_reported_and_does_not_stop_the_rest(self):
        calls = []

        def fake_install(key, progress, cancelled):
            calls.append(key)
            if key == "chatterbox":
                raise RuntimeError("download failed")

        with mock.patch.object(first_run.Component, "installed", return_value=False), \
             mock.patch('ttv.core.optional_engines.install_engine', fake_install), \
             mock.patch('ttv.image.image_engine.install_image_engine'), \
             mock.patch('ttv.media.neural_avatar.install_neural_avatar'), \
             mock.patch.object(first_run, "_download"), \
             mock.patch.object(first_run, "mark_complete"):
            report = first_run.install_missing()
        self.assertTrue(calls)
        self.assertEqual(len(report["failed"]), 1)
        self.assertIn("Chatterbox", report["failed"][0][0])
        self.assertGreaterEqual(len(report["installed"]), 1)

    def test_needs_setup_is_false_once_the_flag_is_written(self):
        with tempfile.TemporaryDirectory() as temp:
            settings = Path(temp) / "settings.json"
            with mock.patch.object(first_run, "settings_path", return_value=settings), \
                 mock.patch.object(first_run.Component, "installed", return_value=False):
                self.assertTrue(first_run.needs_setup())
                first_run.mark_complete()
                self.assertTrue(settings.is_file())
                self.assertTrue(json.loads(settings.read_text(encoding="utf-8"))["setup_complete"])
                self.assertFalse(first_run.needs_setup())


class UninstallTests(unittest.TestCase):
    def test_categories_cover_engines_and_never_the_program_folder(self):
        keys = [category.key for category in uninstall.categories()]
        self.assertIn("engines", keys)
        self.assertIn("settings", keys)
        for category in uninstall.categories():
            self.assertNotIn("Desktop", str(category.path))

    def test_sizes_are_measured_from_disk(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "engines"
            root.mkdir()
            (root / "blob.bin").write_bytes(b"x" * 2048)
            category = uninstall.Category("engines", "Engines", "", root)
            self.assertEqual(category.size_bytes(), 2048)

    def test_remove_deletes_only_the_chosen_categories(self):
        with tempfile.TemporaryDirectory() as temp:
            keep = Path(temp) / "voicecards"
            drop = Path(temp) / "engines"
            for folder in (keep, drop):
                folder.mkdir()
                (folder / "f.bin").write_bytes(b"x" * 128)
            report = uninstall.remove([uninstall.Category("engines", "Engines", "", drop)])
            self.assertFalse(drop.exists())
            self.assertTrue(keep.exists())
            self.assertEqual(report["bytes"], 128)
            self.assertEqual(report["failed"], [])

    def test_human_sizes_read_sensibly(self):
        self.assertEqual(uninstall.human(3 * 1024 ** 2), "3.0 MiB")
        self.assertTrue(uninstall.human(5 * 1024 ** 3).endswith("GiB"))
        self.assertTrue(uninstall.human(1536).endswith("KiB"))

    def test_a_missing_path_is_harmless(self):
        with tempfile.TemporaryDirectory() as temp:
            category = uninstall.Category("x", "X", "", Path(temp) / "nope")
            self.assertEqual(category.size_bytes(), 0)
            self.assertEqual(uninstall.remove([category])["failed"], [])


class ThemeTests(unittest.TestCase):
    def test_palette_values_match_the_stylesheet_tokens(self):
        import ttv.ui.theme as theme
        self.assertEqual(theme.DARK["window"], "#100D17")
        self.assertEqual(theme.DARK["window_text"], "#F1ECFA")
        self.assertEqual(theme.DARK["highlight"], "#6E39B5")
        self.assertEqual(theme.DARK["link"], "#B782FF")

    def test_console_colours_are_provided_without_a_terminal(self):
        import ttv.ui.theme as theme
        colours = theme.console_colours()
        self.assertIn("accent", colours)
        self.assertTrue(colours["reset"].startswith("\033["))


if __name__ == "__main__":
    unittest.main()
