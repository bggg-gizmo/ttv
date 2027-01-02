"""Set relative, per-Windows-user storage before importing application modules."""
from __future__ import annotations
import hashlib
import os
from pathlib import Path
import sys
import tempfile


def configure():
    if not getattr(sys, "frozen", False):
        return
    application = Path(sys.executable).resolve().parent
    if not (application / "engines").is_dir():
        return
    identity = os.environ.get("USERDOMAIN", "") + "\\" + os.environ.get("USERNAME", "user") + "@" + os.environ.get("COMPUTERNAME", "pc")
    profile = hashlib.sha256(identity.encode()).hexdigest()[:16]
    root = Path(os.environ.get("TTV_DATA_ROOT") or application.parent / "data" / profile)
    temporary = root / "temp"
    temporary.mkdir(parents=True, exist_ok=True)
    if os.environ.get('APPDATA'):
        os.environ.setdefault('TTV_HOST_APPDATA',os.environ['APPDATA'])
    os.environ["APPDATA"] = str(root / "settings")
    os.environ["LOCALAPPDATA"] = str(root / "local")
    os.environ["TEMP"] = os.environ["TMP"] = str(temporary)
    os.environ["TTV_ENGINE_ROOT"] = str(application / "engines")
    tempfile.tempdir = str(temporary)
