"""Public source and PyInstaller entry point for BG Gremlin Group TTV."""
from pathlib import Path
import sys

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

if __name__ == "__main__":
    from multiprocessing import freeze_support
    freeze_support()
    from ttv.ui.desktop import entrypoint
    entrypoint()
