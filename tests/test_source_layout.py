"""Source/frozen resource contracts and real isolated worker entry-point startup."""
import os
from pathlib import Path
import subprocess
import sys
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ttv.core import paths


class SourceLayoutTests(unittest.TestCase):
    def test_resources_ignore_current_directory(self):
        before = Path.cwd()
        with tempfile.TemporaryDirectory() as folder:
            try:
                os.chdir(folder)
                self.assertTrue(paths.asset_path('brand_logo.b64').is_file())
                self.assertTrue((paths.source_root() / 'main.py').is_file())
                self.assertTrue(paths.worker_path('image').is_file())
            finally:
                os.chdir(before)

    def test_frozen_roots_are_not_source_or_user_state(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with patch.object(sys, 'frozen', True, create=True), patch.object(sys, '_MEIPASS', str(root / '_internal'), create=True), patch.object(sys, 'executable', str(root / 'TTV.exe')):
                self.assertEqual(paths.application_root(), root)
                self.assertEqual(paths.asset_path('app.ico'), root / '_internal/assets/app.ico')
                self.assertEqual(paths.worker_path('browser'), root / '_internal/ttv/agents/browser_worker.py')

    def test_training_cli_starts_without_loading_training_dependencies(self):
        result = subprocess.run([sys.executable, str(paths.worker_path('training')), '--help'], capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('request', result.stdout)

    def test_voice_worker_cli_starts_without_inference(self):
        result = subprocess.run([sys.executable, str(paths.worker_path('voice'))], capture_output=True, text=True, timeout=20)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Usage:', result.stderr)
        self.assertNotIn('ModuleNotFoundError', result.stderr)

    def test_browser_protocol_starts_and_handles_invalid_tool_without_network(self):
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run([sys.executable, str(paths.worker_path('browser')), folder, folder], input='{"name":"unknown","arguments":{}}\n', capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('TTV_BROWSER ', result.stdout)

    def test_packaging_uses_canonical_modules_and_package_flags(self):
        from tools.build_portable import project_modules
        modules = {name: (path, package) for name, path, package in project_modules()}
        self.assertTrue(modules['ttv'][1])
        self.assertTrue(modules['ttv.image'][1])
        self.assertFalse(modules['ttv.ui.desktop'][1])
        self.assertIn('ttv.agents.browser_worker', modules)
        self.assertNotIn('image_engine', modules)

    def test_runtime_copy_refuses_reparse_sources(self):
        from tools.build_portable import copy_tree
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)
            with patch.object(Path, 'lstat', return_value=SimpleNamespace(st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)):
                with self.assertRaisesRegex(ValueError, 'reparse'):
                    copy_tree(source, source / 'copy')

    def test_runtime_reuse_requires_real_existing_runtime_before_writing(self):
        from tools.build_portable import stage
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'out'
            with self.assertRaisesRegex(RuntimeError, 'existing compatible'):
                stage(Path(folder) / 'base.exe', out, reuse_runtime=True)
            self.assertFalse(out.exists())

    def test_build_refuses_to_consume_storage_reserve(self):
        from tools.build_portable import stage
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'out'
            (out / '_internal').mkdir(parents=True)
            runtime = out / '_internal/python311.dll'
            runtime.write_bytes(b'unchanged sentinel')
            with patch('tools.build_portable.CArchiveReader', return_value=SimpleNamespace(toc={})), patch('tools.build_portable.shutil.disk_usage', return_value=SimpleNamespace(free=2 * 1024**3 + 100)):
                with self.assertRaisesRegex(RuntimeError, '2 GiB reserve'):
                    stage(Path(folder) / 'base.exe', out, reuse_runtime=True)
            self.assertEqual(runtime.read_bytes(), b'unchanged sentinel')
