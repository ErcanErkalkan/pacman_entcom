from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import median

from .runner import RunConfig, run_once

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

BUDGETS_MS = [0.001, 0.003, 0.005, 0.01, 0.02, 0.05, 0.10, 0.20]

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
    # nearest-rank style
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

    out_csv = RESULTS / f"{args.prefix}_attempted_vs_returned_timing.csv"
    out_tex = RESULTS / f"{args.prefix}_attempted_vs_returned_timing_table.tex"

    # Collect times grouped by (scenario, map_name, budget_label)
    groups: dict[tuple[str, str, str], dict[str, list[float]]] = {}

    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "scenario", "map_name", "seed", "ghost_id", "call_idx",
                "decision_budget_ms",
                "attempted_ms", "returned_ms", "fallback_triggered"
            ],
        )
        writer.writeheader()

        def make_factory(scenario: str, map_name: str, seed: int, budget_ms: float | None):
            def factory(ghost_id: int):
                call_idx = 0
                def hook(payload: dict):
                    nonlocal call_idx
                    call_idx += 1
                    attempted = float(payload.get("attempted_decision_time_ms", payload.get("decision_time_ms", 0.0)))
                    returned = float(payload.get("returned_decision_time_ms", payload.get("decision_time_ms", 0.0)))
                    fb = int(payload.get("fallback_triggered", 0))
                    bud = "" if budget_ms is None else str(budget_ms)

                    writer.writerow({
                        "scenario": scenario,
                        "map_name": map_name,
                        "seed": seed,
                        "ghost_id": ghost_id,
                        "call_idx": call_idx,
                        "decision_budget_ms": bud,
                        "attempted_ms": attempted,
                        "returned_ms": returned,
                        "fallback_triggered": fb,
                    })

                    key = (scenario, map_name, bud)
                    g = groups.setdefault(key, {"attempted": [], "returned": []})
                    g["attempted"].append(attempted)
                    g["returned"].append(returned)
                return hook
            return factory

        # --- S1: adaptive_hybrid only (budget=0.05) ---
        s1_map = str(ROOT / "assets" / "map.txt")
        for s in seeds:
            cfg = RunConfig(
                algorithm="adaptive_hybrid",
                seed=s,
                map_path=s1_map,
                ghost_count=4,
                max_steps=args.max_steps,
                replan_interval=2,
                adaptive_replan=True,
                decision_budget_ms=0.05,
                pacman_policy="hybrid",
                randomize_spawns=True,
                spawn_min_path_dist=8,
            )
            run_once(cfg, telemetry_hook_factory=make_factory("S1_algo_compare_extended", "map.txt", s, 0.05))

        # --- S6: adaptive_hybrid budgets across base+dense (seed offset 5000) ---
        s6_maps = [
            ("map.txt", str(ROOT / "assets" / "map.txt")),
            ("map_dense_28x31.txt", str(ROOT / "assets" / "maps" / "map_dense_28x31.txt")),
        ]
        for map_name, map_path in s6_maps:
            for b in BUDGETS_MS:
                for s in seeds:
                    seed2 = s + 5000
                    cfg = RunConfig(
                        algorithm="adaptive_hybrid",
                        seed=seed2,
                        map_path=map_path,
                        ghost_count=4,
                        max_steps=args.max_steps,
                        replan_interval=2,
                        adaptive_replan=True,
                        decision_budget_ms=b,
                        pacman_policy="hybrid",
                        randomize_spawns=True,
                        spawn_min_path_dist=10,
                    )
                    run_once(cfg, telemetry_hook_factory=make_factory("S6_budget_sensitivity", map_name, seed2, b))

    # --- Write LaTeX table snippet ---
    # Compact table: scenario, map, budget, attempted median/p95, returned median/p95, n_calls
    rows = []
    for (scenario, map_name, bud), g in sorted(groups.items()):
        a = g["attempted"]; r = g["returned"]
        rows.append((scenario, map_name, bud, median(a), p95(a), median(r), p95(r), len(a)))

    with out_tex.open("w", encoding="utf-8") as f:
        f.write("\\begin{tabular}{llrrrrr}\n")
        f.write("\\toprule\n")
        f.write("Scenario & Map & Budget (ms) & $\\tAttempt$ med & $\\tAttempt$ p95 & $\\tReturn$ med & $\\tReturn$ p95 \\\\\n")
        f.write("\\midrule\n")
        for scen, m, bud, am, ap, rm, rp, n in rows:
            scen_short = "S1" if "S1_" in scen else "S6"
            bud_show = bud if bud else "-"
            f.write(f"{scen_short} & \\texttt{{{m}}} & {bud_show} & {am:.4f} & {ap:.4f} & {rm:.4f} & {rp:.4f} \\\\\n")
        f.write("\\bottomrule\n")
        f.write("\\end{tabular}\n")

    print(f"Wrote: {out_csv}")
    print(f"Wrote: {out_tex}")

if __name__ == "__main__":
    main()