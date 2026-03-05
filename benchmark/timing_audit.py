from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

def measure_overhead_ns(n: int = 20000) -> int:
    # Two immediate calls: approximates call overhead + minimal scheduling gap
    samples = []
    for _ in range(n):
        t0 = time.perf_counter_ns()
        t1 = time.perf_counter_ns()
        samples.append(t1 - t0)
    return int(median(samples))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prefix", default="entcom_final_v3")
    args = ap.parse_args()

    RESULTS.mkdir(exist_ok=True)

    info = time.get_clock_info("perf_counter")
    # info.resolution is in seconds
    resolution_ns = int(round(info.resolution * 1e9))
    overhead_ns = measure_overhead_ns()

    audit = {
        "timer": "time.perf_counter_ns",
        "resolution_s": info.resolution,
        "resolution_ns": resolution_ns,
        "overhead_ns_median": overhead_ns,
        "monotonic": bool(info.monotonic),
        "adjustable": bool(info.adjustable),
        "implementation": getattr(info, "implementation", ""),
    }

    out_json = RESULTS / f"{args.prefix}_timing_audit.json"
    out_json.write_text(json.dumps(audit, indent=2), encoding="utf-8")

    # LaTeX snippet used by SafeInput in manuscript
    out_tex = RESULTS / f"{args.prefix}_timing_audit_values.tex"
    out_tex.write_text(
        "\\renewcommand{\\TimerResolutionNsValue}{" + str(resolution_ns) + "}\n"
        "\\renewcommand{\\TimerOverheadNsValue}{" + str(overhead_ns) + "}\n",
        encoding="utf-8"
    )

    print(f"Wrote: {out_json}")
    print(f"Wrote: {out_tex}")

if __name__ == "__main__":
    main()