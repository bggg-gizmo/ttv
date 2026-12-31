"""Unit tests that prevent fallback to network installers in frozen mode."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ttv.core.optional_engines import (
    _worker_command, _engine_environment, engine_ready, install_engine,
    offline_bundle_root, pt_style_environment,
)


class FrozenOfflineTests(unittest.TestCase):
    def test_frozen_engine_uses_embedded_files_without_any_download(self):
        with tempfile.TemporaryDirectory() as temp:
            bundle = Path(temp) / "offline"
            nano = bundle / "nano"
            for name in ("t3_nano_v1.safetensors", "s3gen_meanflow.safetensors",
                         "ve.safetensors", "vocab.json"):
                p = nano / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"fixture")
            for name in ("openvoice_models/converter/checkpoint.pth",
                         "openvoice_models/converter/config.json",
                         "openvoice_code/openvoice/api.py"):
                p = bundle / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"fixture")
            with patch.object(sys, "frozen", True, create=True), patch.object(
                sys, "_MEIPASS", temp, create=True
            ):
                self.assertTrue(engine_ready("chatterbox"))
                self.assertTrue(engine_ready("openvoice"))
                self.assertTrue(engine_ready("ptstyle"))
                self.assertEqual(pt_style_environment()[0], Path(sys.executable))
                command = _worker_command("chatterbox", "generate", Path("request.json"))
                self.assertEqual(command[0], sys.executable)
                self.assertEqual(command[1], "--ttv-worker")
                env = _engine_environment("chatterbox")
                self.assertEqual(env["HF_HUB_OFFLINE"], "1")
                self.assertEqual(env["TRANSFORMERS_OFFLINE"], "1")
                # A frozen executable may never install engines post-build.
                updates = []
                install_engine("chatterbox", lambda p, s: updates.append(s), lambda: False)
                self.assertTrue(updates)

    def test_frozen_missing_assets_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(sys, "frozen", True, create=True), patch.object(
                sys, "_MEIPASS", temp, create=True
            ):
                for kind in ("chatterbox", "openvoice", "ptstyle"):
                    self.assertFalse(engine_ready(kind))
                    with self.assertRaises(RuntimeError):
                        install_engine(kind, lambda *_: None, lambda: False)


if __name__ == "__main__":
    unittest.main()
