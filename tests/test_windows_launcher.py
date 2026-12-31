"""Static regression checks for the one-command Windows CPU source launcher.

These tests do not download packages, run Windows commands, or trigger CI.
The actual launcher must still be exercised on a Windows 10/11 x64 host.
"""
from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class WindowsLauncherTests(unittest.TestCase):
    def test_run_windows_launches_integrated_app_without_full_build(self):
        script = (ROOT / "run_windows.cmd").read_text(encoding="utf-8")
        self.assertIn('"%TTV_ENV_PY%" main.py', script)
        self.assertIn('"%PYTHON_EXE%" -m venv ".venv"', script)
        self.assertIn('-r requirements.txt', script)
        self.assertIn("goto check_runtime", script)
        self.assertNotIn("call build_windows.cmd", script.lower())
        self.assertNotIn("-m PyInstaller", script)
        self.assertNotIn("requirements-full.txt", script)
        self.assertNotIn("chatterbox-tts", script)
        self.assertNotIn("torch==", script)

    def test_python_installation_requires_user_approval(self):
        script = (ROOT / "run_windows.cmd").read_text(encoding="utf-8")
        self.assertIn('choice /C YN /N /M "Install Python 3.11', script)
        self.assertIn("if errorlevel 2 (", script)
        self.assertIn("winget install --id Python.Python.3.11", script)
        self.assertIn("Python 3.11 x64", script)

    def test_one_click_launcher_self_tests_before_large_downloads(self):
        script = (ROOT / "run_windows.cmd").read_text(encoding="utf-8")
        self.assertIn(":source_selftest", script)
        self.assertIn("-m unittest discover -s tests -v", script)
        self.assertIn(".ttv-source-selftest-v4", script)
        self.assertLess(script.index(":source_selftest"), script.index(":prepare_voices"))
        self.assertLess(script.index(":prepare_voices"), script.index(":launch"))
        self.assertIn(":launcher_error", script)
        self.assertIn("pause >nul", script)

    def test_same_application_contains_both_studios(self):
        main = (ROOT / "src/ttv/ui/desktop.py").read_text(encoding="utf-8")
        self.assertIn('tabs.addTab(area, "Voiceover Studio")', main)
        self.assertIn('tabs.addTab(self._build_actor_tab(), "Character Actor Studio")', main)
        self.assertIn('tabs.addTab(self._build_avatar_tab(), "Avatar Studio")', main)
        self.assertIn('elif self.kind == "render_project":', main)
        self.assertIn('elif self.kind == "avatar_render":', main)
        self.assertIn('elif self.kind == "neural_install":', main)
        self.assertIn('"neural512"', main)
        bootstrap = (ROOT / "src/ttv/voice/bootstrap_voices.py").read_text(encoding="utf-8")
        self.assertIn("install_neural_avatar", bootstrap)
        self.assertIn("install_neural=(not args.skip_neural", bootstrap)

    def test_paid_github_actions_remain_disabled(self):
        workflow = (ROOT / ".github" / "workflows" / "windows-build.yml").read_text(
            encoding="utf-8")
        self.assertIn("if: false", workflow)
        self.assertIn("__ttv_actions_DISABLED_no_runner_allowed__", workflow)
        self.assertNotIn("workflow_dispatch:", workflow)


if __name__ == "__main__":
    unittest.main()
