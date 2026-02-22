"""Batch experiment driver generating paper-ready datasets (S1-S6)."""

from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

from .runner import RunConfig, run_once, summarize, write_csv
from .mapgen import generate_connected_map


ROOT = Path(__file__).resolve().parents[1]
ASSET_MAPS = [
    ROOT / 'assets' / 'map.txt',
    ROOT / 'assets' / 'maps' / 'map_open_28x31.txt',
    ROOT / 'assets' / 'maps' / 'map_dense_28x31.txt',
]
PROCEDURAL_DIR = ROOT / 'assets' / 'maps' / 'procedural'
DEFAULT_SEEDS = list(range(20))  # final runs can override via CLI
DEFAULT_BUDGETS_MS = [0.001, 0.003, 0.005, 0.01, 0.02, 0.05, 0.10, 0.20]


def ensure_procedural_maps() -> list[Path]:
    PROCEDURAL_DIR.mkdir(parents=True, exist_ok=True)
    specs = [
        ('proc_sparse', 0.12, 11),
        ('proc_mid', 0.20, 17),
        ('proc_dense', 0.28, 23),
    ]
    out = []
    for name, density, seed in specs:
        p = PROCEDURAL_DIR / f'{name}.txt'
        if not p.exists():
            gm = generate_connected_map(28, 31, density=density, seed=seed)
            gm.save_txt(p)
        out.append(p)
    return out


def scenario_rows(seeds=None, max_steps: int = 2000):
    rows = []
    seeds = list(DEFAULT_SEEDS if seeds is None else seeds)
    proc_maps = ensure_procedural_maps()
    all_maps = ASSET_MAPS + proc_maps

    # S1: Algorithm comparison (extended set)
    for algo in ['random', 'greedy', 'bfs', 'astar', 'hybrid', 'adaptive_hybrid']:
        for seed in seeds:
            cfg = RunConfig(algo, seed, str(ASSET_MAPS[0]), ghost_count=4, max_steps=max_steps,
                           replan_interval=2, adaptive_replan=(algo in {'hybrid', 'adaptive_hybrid'}),
                           decision_budget_ms=(0.05 if algo == 'adaptive_hybrid' else None),
                           pacman_policy='hybrid')
            r = run_once(cfg)
            r['scenario'] = 'S1_algo_compare_extended'
            rows.append(r)

    # S2: Map complexity sensitivity (A*, hybrid, adaptive_hybrid)
    for m in all_maps:
        for algo in ['astar', 'hybrid', 'adaptive_hybrid']:
            for seed in seeds:
                cfg = RunConfig(algo, seed + 1000, str(m), ghost_count=4, max_steps=max_steps,
                               replan_interval=2, adaptive_replan=True,
                               decision_budget_ms=(0.05 if algo == 'adaptive_hybrid' else None),
                               pacman_policy='hybrid')
                r = run_once(cfg)
                r['scenario'] = 'S2_map_generalization'
                rows.append(r)

    # S3: Replanning interval sensitivity + adaptive toggle
    for interval in [1, 2, 4, 8]:
        for adaptive in [False, True]:
            for algo in ['bfs', 'astar', 'hybrid']:
                for seed in seeds:
                    cfg = RunConfig(algo, seed + 2000, str(ASSET_MAPS[0]), ghost_count=4, max_steps=max_steps,
                                   replan_interval=interval, adaptive_replan=adaptive,
                                   pacman_policy='hybrid')
                    r = run_once(cfg)
                    r['scenario'] = 'S3_replanning_budget_tradeoff'
                    rows.append(r)

    # S4: Ghost-count sensitivity
    for gcount in [1, 2, 4, 6]:
        for algo in ['greedy', 'astar', 'hybrid', 'adaptive_hybrid']:
            for seed in seeds:
                cfg = RunConfig(algo, seed + 3000, str(ASSET_MAPS[0]), ghost_count=gcount, max_steps=max_steps,
                               replan_interval=2, adaptive_replan=(algo in {'hybrid', 'adaptive_hybrid'}),
                               decision_budget_ms=(0.05 if algo == 'adaptive_hybrid' else None),
                               pacman_policy='hybrid')
                r = run_once(cfg)
                r['scenario'] = 'S4_ghost_count'
                rows.append(r)

    # S5: Pac-Man policy sensitivity (addresses benchmark validity threat)
    for pac_policy in ['random', 'pellet', 'evasive', 'hybrid']:
        for algo in ['astar', 'hybrid', 'adaptive_hybrid']:
            for seed in seeds:
                cfg = RunConfig(algo, seed + 4000, str(ASSET_MAPS[0]), ghost_count=4, max_steps=max_steps,
                               replan_interval=2, adaptive_replan=True,
                               decision_budget_ms=(0.05 if algo == 'adaptive_hybrid' else None),
                               pacman_policy=pac_policy)
                r = run_once(cfg)
                r['scenario'] = 'S5_pacman_policy_sensitivity'
                rows.append(r)

    # S6: Decision budget sensitivity for adaptive hybrid (across two map styles)
    s6_maps = [ASSET_MAPS[0], ASSET_MAPS[2]]  # base + dense to expose fallback effects
    for m in s6_maps:
        for budget in DEFAULT_BUDGETS_MS:
            for seed in seeds:
                cfg = RunConfig('adaptive_hybrid', seed + 5000, str(m), ghost_count=4, max_steps=max_steps,
                               replan_interval=2, adaptive_replan=True, decision_budget_ms=budget,
                               pacman_policy='hybrid', spawn_min_path_dist=10)
                r = run_once(cfg)
                r['scenario'] = 'S6_budget_sensitivity'
                rows.append(r)
    return rows


def build_parser():
    ap = argparse.ArgumentParser(description='Run full paper benchmark scenarios S1-S6')
    ap.add_argument('--seed-range', default='0-19', help='Seed range a-b (inclusive) or comma list')
    ap.add_argument('--max-steps', type=int, default=2000)
    ap.add_argument('--out-prefix', default='paper_benchmarks')
    return ap


def _parse_seed_spec(spec: str):
    spec = spec.strip()
    if '-' in spec and ',' not in spec:
        a, b = spec.split('-', 1)
        return list(range(int(a), int(b) + 1))
    return [int(x.strip()) for x in spec.split(',') if x.strip()]


def main():
    ap = build_parser()
    args = ap.parse_args()
    seeds = _parse_seed_spec(args.seed_range)
    t0 = time.perf_counter()

    out_dir = ROOT / 'results'
    out_dir.mkdir(exist_ok=True)
    rows = scenario_rows(seeds=seeds, max_steps=args.max_steps)
    runs_csv = out_dir / f'{args.out_prefix}_runs.csv'
    summ_csv = out_dir / f'{args.out_prefix}_summary.csv'
    summ_json = out_dir / f'{args.out_prefix}_summary.json'
    write_csv(rows, runs_csv)

    grouped = {}
    for r in rows:
        key = (
            r['scenario'], r['algorithm'], r['map_name'], r.get('pacman_policy', ''), r['replan_interval'],
            r.get('adaptive_replan', 0), r['ghost_count'], r.get('decision_budget_ms', '')
        )
        grouped.setdefault(key, []).append(r)

    summary_rows = []
    for key, rs in grouped.items():
        scen, algo, map_name, pacpol, repl, adaptive, gc, budget = key
        s = summarize(rs)[algo]
        summary_rows.append({
            'scenario': scen,
            'algorithm': algo,
            'map_name': map_name,
            'pacman_policy': pacpol,
            'replan_interval': repl,
            'adaptive_replan': adaptive,
            'ghost_count': gc,
            'decision_budget_ms': budget,
            **s,
        })
    if summary_rows:
        with summ_csv.open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
            writer.writeheader()
            writer.writerows(summary_rows)
    summ_json.write_text(json.dumps(summary_rows, indent=2), encoding='utf-8')

    dt = time.perf_counter() - t0
    manifest = {
        'seed_range': args.seed_range,
        'seed_count': len(seeds),
        'max_steps': args.max_steps,
        'runs_csv': str(runs_csv),
        'summary_csv': str(summ_csv),
        'summary_json': str(summ_json),
        'n_runs': len(rows),
        'n_summary_rows': len(summary_rows),
        'wall_time_s': dt,
    }
    (out_dir / f'{args.out_prefix}_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(f"Generated {len(rows)} runs and {len(summary_rows)} summary rows in {out_dir} (wall={dt:.1f}s)")
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
