"""Benchmark image generation on this machine and write down the numbers.

Speed claims are worthless without a baseline, and "it feels faster" cannot be
compared across two people's laptops. This runs the real worker, times it, and
records the machine it ran on, so a low-spec user can tell whether a setting will
help them before spending an hour.

    python tools/bench_image.py --size 512 --steps 8 --repeat 2

It writes the worker's own request JSON for every run, so any surprising result
can be reproduced exactly afterwards.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def engine_python() -> Path:
    home = Path(os.environ.get("LOCALAPPDATA") or "")
    candidate = home / "BGGremlinGroup" / "TTV" / "engines" / "image-studio" / "venv" / "Scripts" / "python.exe"
    if candidate.is_file():
        return candidate
    return Path(sys.executable)


def model_dir() -> Path:
    home = Path(os.environ.get("LOCALAPPDATA") or "")
    return home / "BGGremlinGroup" / "TTV" / "engines" / "image-studio" / "model"


def machine() -> dict:
    return {
        "cpu": platform.processor() or platform.machine(),
        "logical_cores": os.cpu_count(),
        "ram_gib": round(_ram() / (1024 ** 3), 1),
        "platform": platform.platform(),
        "python": sys.version.split()[0],
    }


def _ram() -> int:
    try:
        import ctypes

        class _Memory(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong),
                        ("total", ctypes.c_ulonglong), ("avail", ctypes.c_ulonglong),
                        ("total_page", ctypes.c_ulonglong), ("avail_page", ctypes.c_ulonglong),
                        ("total_virtual", ctypes.c_ulonglong), ("avail_virtual", ctypes.c_ulonglong),
                        ("avail_extended", ctypes.c_ulonglong)]

        memory = _Memory()
        memory.length = ctypes.sizeof(_Memory)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
            return memory.total
    except Exception:
        pass
    return 0


def run_once(size: int, steps: int, prompt: str, workdir: Path, tag: str, scheduler: str) -> dict:
    output = workdir / f"bench-{tag}.png"
    request = {
        "source": None, "output": str(output).replace("\\", "/"),
        "prompt": prompt, "negative": "", "strength": 0.7, "steps": steps,
        "guidance": 7, "seed": 1234, "max_edge": size, "width": None, "height": None,
        "scheduler": scheduler, "photo": True,
        "model_dir": str(model_dir()).replace("\\", "/"), "lora": None, "lora_scale": 1.0,
    }
    request_path = workdir / f"bench-{tag}.json"
    request_path.write_text(json.dumps(request, indent=2), encoding="utf-8")
    environment = dict(os.environ)
    environment.update({"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
                        "CUDA_VISIBLE_DEVICES": "-1"})
    started = time.perf_counter()
    process = subprocess.run([str(engine_python()), "-u", str(ROOT/"src/ttv/image/image_worker.py"), "generate", str(request_path)],
                             cwd=str(ROOT), env=environment, capture_output=True, text=True)
    elapsed = time.perf_counter() - started
    ok = process.returncode == 0 and output.is_file()
    return {"ok": ok, "seconds": round(elapsed, 1), "size": size, "steps": steps,
            "scheduler": scheduler, "bytes": output.stat().st_size if output.is_file() else 0,
            "error": "" if ok else (process.stderr or process.stdout)[-400:]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Time local image generation")
    parser.add_argument("--size", type=int, default=512)
    parser.add_argument("--steps", type=int, default=8)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--scheduler", default="dpmpp2m", choices=["dpmpp2m", "euler_a", "euler"])
    parser.add_argument("--prompt", default="a lighthouse on a cliff at dusk, crashing waves, ultraviolet sky")
    parser.add_argument("--workdir", default="")
    arguments = parser.parse_args(argv)

    workdir = Path(arguments.workdir) if arguments.workdir else Path(os.environ.get("TEMP") or ".") / "ttv-bench"
    workdir.mkdir(parents=True, exist_ok=True)
    for stale in workdir.glob("bench-*"):
        stale.unlink()

    results = []
    for index in range(arguments.repeat):
        tag = f"{arguments.size}-{arguments.steps}-{arguments.scheduler}-{index}"
        result = run_once(arguments.size, arguments.steps, arguments.prompt, workdir, tag,
                          arguments.scheduler)
        results.append(result)
        state = "ok" if result["ok"] else "FAILED"
        print(f"{state}  {result['seconds']:>7.1f}s  {arguments.size}px {arguments.steps} steps "
              f"{arguments.scheduler}  {result['bytes']} bytes")
        if not result["ok"]:
            print("        " + result["error"].replace("\n", " ")[:300])

    good = [result["seconds"] for result in results if result["ok"]]
    record = {"when": datetime.now().isoformat(timespec="seconds"), "machine": machine(),
              "results": results}
    if good:
        record["median_seconds"] = round(statistics.median(good), 1)
        record["seconds_per_step"] = round(statistics.median(good) / arguments.steps, 2)
        print(f"\nmedian {record['median_seconds']}s  "
              f"({record['seconds_per_step']}s per step)")
    (workdir / "benchmark.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"written: {workdir / 'benchmark.json'}")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
