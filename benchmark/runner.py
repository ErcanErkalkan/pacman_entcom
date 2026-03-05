from __future__ import annotations

import argparse
import csv
import json
import statistics
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Callable, Any

from .agents import GhostAgent, PACMAN_POLICIES
from .grid_map import GridMap


@dataclass
class RunConfig:
    algorithm: str
    seed: int
    map_path: str
    ghost_count: int = 4
    max_steps: int = 2000
    replan_interval: int = 1
    capture_radius: int = 0  # same tile = capture
    pacman_policy: str = "random"
    adaptive_replan: bool = False
    decision_budget_ms: Optional[float] = None
    pressure_distance: int = 4
    near_miss_distance: int = 2
    ghost_start_spread: int = 4
    randomize_spawns: bool = True
    spawn_min_path_dist: int = 8


def _instantiate_pacman(cfg: RunConfig, pac_start, rng: random.Random):
    cls = PACMAN_POLICIES.get(cfg.pacman_policy.lower())
    if cls is None:
        raise ValueError(
            f"Unknown pacman_policy={cfg.pacman_policy}. Supported: {sorted(PACMAN_POLICIES)}"
        )
    return cls(pos=pac_start, rng=random.Random(rng.randint(0, 10**9)))


def _choose_spawn_positions(
    grid: GridMap, cfg: RunConfig, rng: random.Random
) -> Tuple[Tuple[int, int], list[Tuple[int, int]]]:
    """Choose seed-dependent Pac-Man and ghost spawn positions to reduce deterministic artifacts.

    Preference order:
    1) Pac-Man near center but randomized among top-k closest open cells.
    2) Ghost base sampled from cells with path distance >= spawn_min_path_dist.
    3) Ghosts spread to unique nearby open cells; fallback to random far cells.
    """
    if not cfg.randomize_spawns:
        pac_start = grid.center_open_cell()
        base_ghost_start = grid.upper_center_open_cell(-cfg.ghost_start_spread)
        candidate_offsets = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1), (-2, 0), (2, 0)]
        ghost_starts = []
        for i in range(cfg.ghost_count):
            dx, dy = candidate_offsets[i % len(candidate_offsets)]
            c = (base_ghost_start[0] + dx, base_ghost_start[1] + dy)
            if grid.is_blocked(*c):
                c = base_ghost_start
            ghost_starts.append(c)
        return pac_start, ghost_starts

    open_cells = grid.open_cells()
    cx, cy = grid.width // 2, grid.height // 2
    # Center-biased Pac-Man sampling for comparability but with seed variation
    ranked = sorted(
        open_cells, key=lambda c: ((c[0] - cx) ** 2 + (c[1] - cy) ** 2, c[1], c[0])
    )
    top_k = ranked[: max(10, min(40, len(ranked)))]
    pac_start = rng.choice(top_k)

    # Candidate ghost bases sufficiently far from Pac-Man in path distance
    far_candidates = []
    for c in open_cells:
        if c == pac_start:
            continue
        sp = grid.shortest_path_len(pac_start, c)
        if sp is None:
            continue
        if sp >= max(1, cfg.spawn_min_path_dist):
            far_candidates.append((sp, c))
    if far_candidates:
        # Prefer moderately far, not extreme corners only
        far_candidates.sort(key=lambda t: (t[0], t[1][1], t[1][0]))
        pool = [c for _, c in far_candidates[-max(10, min(50, len(far_candidates))) :]]
        base_ghost_start = rng.choice(pool)
    else:
        # Fallback to a random non-Pac-Man cell
        choices = [c for c in open_cells if c != pac_start]
        base_ghost_start = rng.choice(choices) if choices else pac_start

    candidate_offsets = [
        (0, 0),
        (-1, 0),
        (1, 0),
        (0, -1),
        (0, 1),
        (-2, 0),
        (2, 0),
        (0, -2),
        (0, 2),
        (-1, -1),
        (1, -1),
        (-1, 1),
        (1, 1),
    ]
    ghost_starts = []
    used = {pac_start}
    for i in range(cfg.ghost_count):
        placed = None
        # shuffled local search around base to keep pressure group-like but avoid overlap
        local_offsets = candidate_offsets[:]
        rng.shuffle(local_offsets)
        for dx, dy in local_offsets:
            c = (base_ghost_start[0] + dx, base_ghost_start[1] + dy)
            if grid.is_blocked(*c) or c in used:
                continue
            # avoid immediate capture starts unless impossible
            sp = grid.shortest_path_len(pac_start, c)
            if sp is not None and sp >= 2:
                placed = c
                break
        if placed is None:
            # fallback to any unused far cell
            candidates = [c for c in open_cells if c not in used and c != pac_start]
            if candidates:
                # keep some distance to reduce trivial deterministic captures
                candidates2 = [
                    c
                    for c in candidates
                    if (grid.shortest_path_len(pac_start, c) or 0) >= 2
                ]
                placed = rng.choice(candidates2 or candidates)
            else:
                placed = base_ghost_start
        ghost_starts.append(placed)
        used.add(placed)
    return pac_start, ghost_starts


def run_once(
    cfg: RunConfig,
    telemetry_hook_factory: Optional[
        Callable[[int], Callable[[Dict[str, Any]], None]]
    ] = None,
) -> Dict[str, float]:
    rng = random.Random(cfg.seed)
    grid = GridMap.from_txt(cfg.map_path)
    pac_start, ghost_starts = _choose_spawn_positions(grid, cfg, rng)
    pac = _instantiate_pacman(cfg, pac_start, rng)

    ghosts = [
        GhostAgent(
            algo=cfg.algorithm,
            pos=ghost_starts[i],
            rng=random.Random(rng.randint(0, 10**9)),
            replan_interval=max(1, cfg.replan_interval),
            adaptive_replan=cfg.adaptive_replan,
            decision_budget_ms=cfg.decision_budget_ms,
            telemetry_hook=(
                telemetry_hook_factory(i) if telemetry_hook_factory else None
            ),
        )
        for i in range(cfg.ghost_count)
    ]

    pellets = set(grid.pellets)
    score = 0
    pellets_eaten = 0
    t0 = time.perf_counter()
    captured_step = None

    # Entertainment-oriented / playability metrics
    pressure_steps = 0
    near_miss_frames = 0
    min_ghost_dist_sum = 0.0
    path_to_nearest_ghost_sum = 0.0
    path_distance_samples = 0
    fair_escape_opportunities = 0
    no_escape_pressure_steps = 0
    imminent_capture_steps = 0

    for step in range(1, cfg.max_steps + 1):
        ghost_positions_pre = [g.pos for g in ghosts]
        pac.step(grid, ghosts=ghost_positions_pre, pellets=pellets)
        if pac.pos in pellets:
            pellets.remove(pac.pos)
            pellets_eaten += 1
            score += 10

        # Ghost movement + capture checks
        for gh in ghosts:
            gh.step(grid, pac.pos)
            if gh.pos == pac.pos:
                captured_step = step
                break
        if captured_step is not None:
            break

        # Metrics after movement
        ghost_positions = [g.pos for g in ghosts]
        if ghost_positions:
            dists = [
                abs(gx - pac.pos[0]) + abs(gy - pac.pos[1])
                for gx, gy in ghost_positions
            ]
            dmin = min(dists)
            min_ghost_dist_sum += dmin
            if dmin <= cfg.pressure_distance:
                pressure_steps += 1
            if dmin <= cfg.near_miss_distance:
                near_miss_frames += 1
            if dmin <= 1:
                imminent_capture_steps += 1
            # A path-distance sample is more gameplay-meaningful than Manhattan in dense maps.
            nearest_g = min(
                ghost_positions,
                key=lambda g: abs(g[0] - pac.pos[0]) + abs(g[1] - pac.pos[1]),
            )
            sp = grid.shortest_path_len(pac.pos, nearest_g)
            if sp is not None:
                path_to_nearest_ghost_sum += sp
                path_distance_samples += 1

            # Fairness proxy: number of neighboring escape options not immediately occupied by ghosts.
            pac_nbs = list(grid.valid_neighbors(pac.pos))
            safe_nbs = [c for c in pac_nbs if c not in ghost_positions]
            fair_escape_opportunities += len(safe_nbs)
            if dmin <= cfg.pressure_distance and not safe_nbs:
                no_escape_pressure_steps += 1

    wall_seconds = time.perf_counter() - t0
    steps_survived = captured_step if captured_step is not None else cfg.max_steps
    captured = 1 if captured_step is not None else 0

    decision_calls = sum(g.stats["decision_calls"] for g in ghosts)
    total_decision_ms = sum(g.stats["decision_time_ms_total"] for g in ghosts)
    total_expansions = sum(g.stats["expansions_total"] for g in ghosts)
    total_path_len = sum(g.stats["path_len_total"] for g in ghosts)
    total_moves = sum(g.stats["moves"] for g in ghosts)
    total_replans = sum(g.stats.get("replans", 0) for g in ghosts)
    adaptive_fallbacks = sum(g.stats.get("adaptive_fallbacks", 0) for g in ghosts)
    subalgo_counts = {
        "bfs": sum(g.stats.get("subalgo_bfs", 0) for g in ghosts),
        "astar": sum(g.stats.get("subalgo_astar", 0) for g in ghosts),
        "greedy": sum(g.stats.get("subalgo_greedy", 0) for g in ghosts),
        "random": sum(g.stats.get("subalgo_random", 0) for g in ghosts),
    }

    observed_steps = max(1, steps_survived)
    censored = 0 if captured else 1
    pressure_ratio = pressure_steps / observed_steps
    near_miss_ratio = near_miss_frames / observed_steps
    mean_min_ghost_dist = min_ghost_dist_sum / observed_steps
    mean_path_to_nearest_ghost = (
        (path_to_nearest_ghost_sum / path_distance_samples)
        if path_distance_samples
        else 0.0
    )
    mean_escape_options = fair_escape_opportunities / observed_steps
    no_escape_pressure_ratio = (
        (no_escape_pressure_steps / max(1, pressure_steps)) if pressure_steps else 0.0
    )
    # Chase Pressure Index (CPI): combines how often ghosts are near and how close they get.
    cpi = (
        pressure_ratio
        * (1.0 + (1.0 / max(1.0, mean_min_ghost_dist)))
        * (1.0 + near_miss_ratio)
    )
    # Playability-Threat Balance (PTB): higher is better balance (survival+agency) under pressure.
    ptb = (
        (steps_survived / cfg.max_steps)
        * (1.0 + mean_escape_options / 2.0)
        / (1.0 + cpi)
    )

    return {
        "algorithm": cfg.algorithm,
        "seed": cfg.seed,
        "map_name": Path(cfg.map_path).name,
        "ghost_count": cfg.ghost_count,
        "max_steps": cfg.max_steps,
        "replan_interval": cfg.replan_interval,
        "adaptive_replan": int(cfg.adaptive_replan),
        "decision_budget_ms": (
            cfg.decision_budget_ms if cfg.decision_budget_ms is not None else ""
        ),
        "pacman_policy": cfg.pacman_policy,
        "randomize_spawns": int(cfg.randomize_spawns),
        "spawn_min_path_dist": cfg.spawn_min_path_dist,
        "captured": captured,
        "censored": censored,
        "steps_survived": steps_survived,
        "survival_ratio": steps_survived / cfg.max_steps,
        "score": score,
        "pellets_eaten": pellets_eaten,
        "sim_wall_time_s": wall_seconds,
        "decision_calls": decision_calls,
        "ghost_decision_time_ms_mean": (
            (total_decision_ms / decision_calls) if decision_calls else 0.0
        ),
        "ghost_expansions_mean": (
            (total_expansions / decision_calls) if decision_calls else 0.0
        ),
        "ghost_path_len_mean": (
            (total_path_len / decision_calls) if decision_calls else 0.0
        ),
        "ghost_moves_total": total_moves,
        "ghost_replans_total": total_replans,
        "adaptive_fallbacks_total": adaptive_fallbacks,
        "subalgo_bfs_ratio": (
            (subalgo_counts["bfs"] / decision_calls) if decision_calls else 0.0
        ),
        "subalgo_astar_ratio": (
            (subalgo_counts["astar"] / decision_calls) if decision_calls else 0.0
        ),
        "subalgo_greedy_ratio": (
            (subalgo_counts["greedy"] / decision_calls) if decision_calls else 0.0
        ),
        "subalgo_random_ratio": (
            (subalgo_counts["random"] / decision_calls) if decision_calls else 0.0
        ),
        "pressure_steps": pressure_steps,
        "pressure_ratio": pressure_ratio,
        "near_miss_frames": near_miss_frames,
        "near_miss_events": near_miss_frames,  # backward-compatible alias
        "near_miss_ratio": near_miss_ratio,
        "imminent_capture_steps": imminent_capture_steps,
        "mean_min_ghost_dist": mean_min_ghost_dist,
        "mean_path_to_nearest_ghost": mean_path_to_nearest_ghost,
        "mean_escape_options": mean_escape_options,
        "no_escape_pressure_ratio": no_escape_pressure_ratio,
        "chase_pressure_index": cpi,
        "playability_threat_balance": ptb,
    }


def summarize(
    rows: List[Dict[str, float]], group_by: str = "algorithm"
) -> Dict[str, Dict[str, float]]:
    by_key: Dict[str, List[Dict[str, float]]] = {}
    for r in rows:
        by_key.setdefault(str(r[group_by]), []).append(r)

    numeric_keys = [
        "captured",
        "censored",
        "steps_survived",
        "survival_ratio",
        "score",
        "pellets_eaten",
        "sim_wall_time_s",
        "ghost_decision_time_ms_mean",
        "ghost_expansions_mean",
        "ghost_path_len_mean",
        "pressure_ratio",
        "near_miss_frames",
        "near_miss_ratio",
        "mean_min_ghost_dist",
        "mean_escape_options",
        "no_escape_pressure_ratio",
        "chase_pressure_index",
        "playability_threat_balance",
        "adaptive_fallbacks_total",
    ]

    out: Dict[str, Dict[str, float]] = {}
    for k, rs in by_key.items():

        def vals(name):
            v = []
            for x in rs:
                try:
                    v.append(float(x[name]))
                except Exception:
                    pass
            return v

        def mean(name):
            v = vals(name)
            return statistics.fmean(v) if v else 0.0

        def std(name):
            v = vals(name)
            return statistics.stdev(v) if len(v) > 1 else 0.0

        def med(name):
            v = vals(name)
            return statistics.median(v) if v else 0.0

        row = {"n": len(rs)}
        for name in numeric_keys:
            row[f"{name}_mean"] = mean(name)
        for name in [
            "steps_survived",
            "score",
            "chase_pressure_index",
            "playability_threat_balance",
        ]:
            row[f"{name}_std"] = std(name)
        for name in [
            "steps_survived",
            "score",
            "survival_ratio",
            "chase_pressure_index",
            "playability_threat_balance",
        ]:
            row[f"{name}_median"] = med(name)
        row["capture_rate"] = row.get("captured_mean", 0.0)
        row["censored_fraction"] = row.get("censored_mean", 0.0)
        out[k] = row
    return out


def write_csv(rows: List[Dict[str, float]], path: Path):
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Headless benchmark runner for Pac-Man ghost pursuit strategies"
    )
    p.add_argument(
        "--map", dest="map_path", required=True, help="Path to 0/1 grid map txt"
    )
    p.add_argument(
        "--algorithms",
        default="random,greedy,bfs,astar,hybrid,adaptive_hybrid",
        help="Comma-separated ghost algorithms",
    )
    p.add_argument(
        "--seeds", default="0-29", help="Range a-b or comma list (e.g., 0-29 or 1,2,3)"
    )
    p.add_argument("--ghost-count", type=int, default=4)
    p.add_argument("--max-steps", type=int, default=2000)
    p.add_argument(
        "--replan-interval",
        type=int,
        default=1,
        help="Ghost replanning every N simulation steps",
    )
    p.add_argument(
        "--adaptive-replan",
        action="store_true",
        help="Distance-aware dynamic replanning interval",
    )
    p.add_argument(
        "--decision-budget-ms",
        type=float,
        default=None,
        help="Budget for adaptive_hybrid fallback to greedy",
    )
    p.add_argument(
        "--pacman-policy", default="hybrid", choices=sorted(PACMAN_POLICIES.keys())
    )
    p.add_argument(
        "--fixed-spawns",
        action="store_true",
        help="Disable seed-dependent randomized spawns (legacy deterministic starts)",
    )
    p.add_argument(
        "--spawn-min-dist",
        type=int,
        default=8,
        help="Minimum Pac-Man↔ghost base path distance for randomized spawns",
    )
    p.add_argument("--out-csv", default="results/benchmark_runs.csv")
    p.add_argument("--out-json", default="results/benchmark_summary.json")
    return p


def parse_seed_spec(spec: str):
    spec = spec.strip()
    if "-" in spec and "," not in spec:
        a, b = spec.split("-", 1)
        return list(range(int(a), int(b) + 1))
    return [int(x.strip()) for x in spec.split(",") if x.strip()]


def main():
    p = build_parser()
    args = p.parse_args()
    algos = [a.strip().lower() for a in args.algorithms.split(",") if a.strip()]
    seeds = parse_seed_spec(args.seeds)

    rows: List[Dict[str, float]] = []
    for algo in algos:
        for seed in seeds:
            cfg = RunConfig(
                algorithm=algo,
                seed=seed,
                map_path=args.map_path,
                ghost_count=args.ghost_count,
                max_steps=args.max_steps,
                replan_interval=args.replan_interval,
                adaptive_replan=bool(args.adaptive_replan),
                decision_budget_ms=args.decision_budget_ms,
                pacman_policy=args.pacman_policy,
                randomize_spawns=(not bool(args.fixed_spawns)),
                spawn_min_path_dist=args.spawn_min_dist,
            )
            rows.append(run_once(cfg))

    csv_path = Path(args.out_csv)
    json_path = Path(args.out_json)
    write_csv(rows, csv_path)
    summary = summarize(rows)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"Wrote {len(rows)} runs -> {csv_path}")
    print(json.dumps(summary, indent=2))
    print(f"Wrote summary -> {json_path}")


if __name__ == "__main__":
    main()
