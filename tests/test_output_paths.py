"""Output routing tests: outputs land beside the app and folders self-create."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ttv.core.output_paths as output_paths


class OutputPathTests(unittest.TestCase):
    def test_folders_are_named_for_their_kind(self):
        self.assertEqual(output_paths.FOLDERS["image"], "IMAGE_OUT")
        self.assertEqual(output_paths.FOLDERS["video"], "VIDEO_OUT")
        self.assertEqual(output_paths.FOLDERS["voice"], "VOICE_OUT")

    def test_default_root_is_the_application_folder_not_a_hardcoded_home_path(self):
        root = output_paths.output_root()
        self.assertEqual(root, output_paths.application_root() / "OUTPUTS")
        self.assertNotIn(str(Path.home() / "Desktop"), str(root))

    def test_configured_root_wins(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(output_paths.output_root(temp), Path(temp))

    def test_environment_root_is_honoured(self):
        with tempfile.TemporaryDirectory() as temp:
            previous = os.environ.get("TTV_OUTPUT_ROOT")
            os.environ["TTV_OUTPUT_ROOT"] = temp
            try:
                self.assertEqual(output_paths.output_root(), Path(temp))
            finally:
                if previous is None:
                    os.environ.pop("TTV_OUTPUT_ROOT", None)
                else:
                    os.environ["TTV_OUTPUT_ROOT"] = previous

    def test_missing_folders_are_created(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "IMAGE_OUT"
            self.assertFalse(target.exists())
            created = output_paths.output_dir("image", temp)
            self.assertTrue(created.is_dir())
            self.assertEqual(created, target)

    def test_ensure_all_creates_the_three_output_folders(self):
        with tempfile.TemporaryDirectory() as temp:
            made = output_paths.ensure_all(temp)
            self.assertEqual(set(made), set(output_paths.FOLDERS))
            for folder in made.values():
                self.assertTrue(folder.is_dir())

    def test_default_target_sits_inside_the_right_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            target = output_paths.default_target("video", "clip.mp4", temp)
            self.assertEqual(target.parent.name, "VIDEO_OUT")
            self.assertEqual(target.name, "clip.mp4")
            self.assertTrue(target.parent.is_dir())

    def test_a_read_only_program_folder_falls_back_to_the_user_folder(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as temp:
            fallback = Path(temp) / "fallback"
            with mock.patch.object(output_paths, "writable", side_effect=[False, True]),                  mock.patch.object(output_paths, "fallback_root", return_value=fallback):
                folder = output_paths.output_dir("image")
            # writable() is mocked here, so the path is what is under test, not
            # whether a directory was physically created by the mock.
            self.assertEqual(folder, fallback / "IMAGE_OUT")

    def test_both_folders_unwritable_is_reported_not_silent(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as temp:
            with mock.patch.object(output_paths, "writable", return_value=False):
                with self.assertRaises(OSError):
                    output_paths.output_dir("voice", temp)

    def test_unknown_kind_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                output_paths.output_dir("spreadsheets", temp)


if __name__ == "__main__":
    unittest.main()
