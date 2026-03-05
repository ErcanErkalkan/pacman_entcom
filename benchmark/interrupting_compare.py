from __future__ import annotations

import argparse
from pathlib import Path
import csv
from statistics import median

from .runner import RunConfig, run_once

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

BUDGETS_MS = [0.005, 0.01, 0.05, 0.10]  # compact comparison set

def parse_seed_range(spec: str) -> list[int]:
    spec = spec.strip()
    if "-" in spec and "," not in spec:
        a, b = spec.split("-", 1)
        return list(range(int(a), int(b) + 1))
    return [int(x.strip()) for x in spec.split(",") if x.strip()]

def p95(values: list[float]) -> float:
    if not values:
        return 0.0
    v = sorted(values)
    idx = int(round(0.95 * (len(v) - 1)))
    return float(v[idx])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prefix", default="entcom_final_v3")
    ap.add_argument("--seed-range", default="0-29")
    ap.add_argument("--max-steps", type=int, default=2000)
    args = ap.parse_args()

    RESULTS.mkdir(exist_ok=True)
    seeds = parse_seed_range(args.seed_range)

    # Compare on base map only (keeps table readable)
    map_name = "map.txt"
    map_path = str(ROOT / "assets" / "map.txt")

    # collect per-decision attempted/returned for both policies
    data = {}  # (policy, budget) -> {"attempted":[], "returned":[]}

    def make_factory(policy: str, budget: float):
        def factory(ghost_id: int):
            def hook(payload: dict):
                attempted = float(payload.get("attempted_decision_time_ms", payload.get("decision_time_ms", 0.0)))
                returned = float(payload.get("returned_decision_time_ms", payload.get("decision_time_ms", 0.0)))
                key = (policy, budget)
                g = data.setdefault(key, {"attempted": [], "returned": []})
                g["attempted"].append(attempted)
                g["returned"].append(returned)
            return hook
        return factory

    for b in BUDGETS_MS:
        for s in seeds:
            # post-hoc guard
            cfg1 = RunConfig(
                algorithm="adaptive_hybrid",
                seed=s + 9000,
                map_path=map_path,
                ghost_count=4,
                max_steps=args.max_steps,
                replan_interval=2,
                adaptive_replan=True,
                decision_budget_ms=b,
                pacman_policy="hybrid",
                randomize_spawns=True,
                spawn_min_path_dist=8,
            )
            run_once(cfg1, telemetry_hook_factory=make_factory("posthoc_guard", b))

            # interrupting (must exist in agents.py)
            cfg2 = RunConfig(
                algorithm="adaptive_hybrid_interrupting",
                seed=s + 9100,
                map_path=map_path,
                ghost_count=4,
                max_steps=args.max_steps,
                replan_interval=2,
                adaptive_replan=True,
                decision_budget_ms=b,
                pacman_policy="hybrid",
                randomize_spawns=True,
                spawn_min_path_dist=8,
            )
            run_once(cfg2, telemetry_hook_factory=make_factory("interrupting", b))

    out_tex = RESULTS / f"{args.prefix}_interrupting_vs_posthoc_table.tex"
    with out_tex.open("w", encoding="utf-8") as f:
        f.write("\\begin{tabular}{lrrrr}\n")
        f.write("\\toprule\n")
        f.write("Policy & Budget (ms) & $\\tAttempt$ p95 & $\\tReturn$ p95 & Fallback p95? \\\\\n")
        f.write("\\midrule\n")
        for policy in ["posthoc_guard", "interrupting"]:
            for b in BUDGETS_MS:
                g = data.get((policy, b), {"attempted": [], "returned": []})
                f.write(f"{policy} & {b} & {p95(g['attempted']):.4f} & {p95(g['returned']):.4f} & - \\\\\n")
        f.write("\\bottomrule\n")
        f.write("\\end{tabular}\n")

    print(f"Wrote: {out_tex}")

if __name__ == "__main__":
    main()