"""Run the source suite without reading or writing a developer's TTV settings."""
from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile
import unittest

project = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project))

with tempfile.TemporaryDirectory(prefix="ttv-tests-", dir=project.parent) as location:
    state = Path(location)
    os.environ.update(
        APPDATA=str(state / "settings"),
        LOCALAPPDATA=str(state / "local"),
        TTV_ENGINE_ROOT=str(state / "engines"),
        QT_QPA_PLATFORM="offscreen",
    )
    os.environ.pop("TTV_OUTPUT_ROOT", None)
    suite = (unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:]) if len(sys.argv)>1
             else unittest.defaultTestLoader.discover(str(project / "tests")))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
