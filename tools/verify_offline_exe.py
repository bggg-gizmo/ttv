"""Launch the *actual Windows EXE* and require successful offline inference.

Unlike source-only unit tests, this catches missing PyInstaller hidden imports,
model files and runtime DLLs. Nothing is uploaded or sent to GitHub.
"""
from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import json
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "dist" / "BGGremlin-TTV.exe"
RESULT = ROOT / "build" / "full-offline-exe-result.json"

def main() -> int:
    if os.name != "nt":
        print("ERROR: A Windows EXE must be verified on Windows.", file=sys.stderr)
        return 1
    if not EXE.is_file():
        print(f"ERROR: Missing built executable: {EXE}", file=sys.stderr)
        return 1
    if RESULT.is_file():
        RESULT.unlink()
    RESULT.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update({
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "CUDA_VISIBLE_DEVICES": "-1",
    })
    print("Testing packaged EXE itself with network model access disabled...", flush=True)
    try:
        result = subprocess.run(
            [str(EXE), "--ttv-self-test", str(RESULT)], env=env,
            check=False, timeout=3600,
        )
    except subprocess.TimeoutExpired:
        print("ERROR: Frozen EXE did not finish offline tests within one hour", file=sys.stderr)
        return 1
    if not RESULT.is_file():
        print("ERROR: EXE did not create an offline test report; possible startup/import failure",
              file=sys.stderr)
        return 1
    report = json.loads(RESULT.read_text(encoding="utf-8"))
    print(json.dumps(report, indent=2), flush=True)
    if result.returncode != 0 or report.get("result") != "passed":
        print("ERROR: The packaged EXE is NOT fully working offline.", file=sys.stderr)
        return 1
    print(f"SUCCESS: {EXE} is verified self-contained with no model downloads", flush=True)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
