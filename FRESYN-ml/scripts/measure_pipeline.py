"""Measure wall time and peak memory of one ``run_pipeline`` call (ML-09, QĐ-04, QĐ-09).

Two tables: the 50-series sample (4,850 rows), and a store-size table of about
73,000 rows built by cloning the sample's series under new product codes, the size
used for the backend-ML integration acceptance. Clones repeat real patterns, so the
timing is realistic but forecast quality on that table means nothing.
Run ``scripts/explore_freshretailnet.py`` first.

Usage: ``python scripts/measure_pipeline.py [--copies 15] [--repeat 1]``
Each table runs in a fresh process so peak memory is per table.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time


def peak_memory_mb() -> float:
    """Peak resident memory of this process, native allocations included (LightGBM)."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (name, ctypes.c_size_t)
                for name in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                             "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")
            ]

        counters = Counters()
        counters.cb = ctypes.sizeof(Counters)
        current = ctypes.windll.kernel32.GetCurrentProcess
        current.restype = wintypes.HANDLE  # 64-bit handle, not the default 32-bit int
        info = ctypes.windll.psapi.GetProcessMemoryInfo
        info.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        if not info(current(), ctypes.byref(counters), counters.cb):
            raise OSError("GetProcessMemoryInfo failed")
        return counters.PeakWorkingSetSize / 2**20
    import resource

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / 2**20 if sys.platform == "darwin" else peak / 2**10


def measure_one(copies: int, repeat: int) -> dict:
    import pandas as pd
    from run_baseline_backtest import load_sample

    from fresyn_ml.data import to_working_tables
    from fresyn_ml.pipeline import run_pipeline

    frame = load_sample()
    if copies > 1:
        frame = pd.concat(
            [frame.assign(product_code=frame["product_code"] + f":c{copy}") for copy in range(copies)], ignore_index=True
        )
    start = time.perf_counter()
    daily, hourly = to_working_tables(frame)
    prepared = time.perf_counter() - start
    steps, runs = {}, []
    for _ in range(repeat):
        marks = []
        start = time.perf_counter()
        result = run_pipeline(daily, hourly, progress=lambda step: marks.append((step, time.perf_counter())))
        runs.append(time.perf_counter() - start)
        for (step, t0), (_, t1) in zip(marks, marks[1:] + [("end", start + runs[-1])]):
            steps[step] = round(t1 - t0, 2)
    fits = result.metadata["model_b"]["fits"] if result.metadata["model_b"] else {}
    return {
        "csv_rows": len(frame),
        "products": int(daily["product_code"].nunique()),
        "prepare_seconds": round(prepared, 2),
        "pipeline_seconds": [round(r, 2) for r in runs],
        "step_seconds_last_run": steps,
        "peak_memory_mb": round(peak_memory_mb(), 1),
        "statuses": result.products["result_status"].value_counts().to_dict(),
        "fits": fits,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--copies", type=int, default=15, help="clones of the sample for the store-size table")
    parser.add_argument("--repeat", type=int, default=1, help="pipeline runs per table")
    parser.add_argument("--one", type=int, help=argparse.SUPPRESS)  # internal: measure one table in this process
    args = parser.parse_args()
    if args.one is not None:
        print(json.dumps(measure_one(args.one, args.repeat), default=str))
        return
    for copies in (1, args.copies):
        output = subprocess.run(
            [sys.executable, __file__, "--one", str(copies), "--repeat", str(args.repeat)],
            check=True, capture_output=True, text=True,
        ).stdout
        print(json.dumps(json.loads(output.strip().splitlines()[-1]), indent=2))


if __name__ == "__main__":
    main()
