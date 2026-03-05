"""One-command final benchmark pipeline for the Entertainment Computing paper.

Runs S1-S6 batch experiments, generates figures, and executes a small set of
statistical tests (if scipy is installed). Outputs are written under results/.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'results'


def run_cmd(cmd: list[str], label: str):
    print(f'\n=== {label} ===')
    print('> ' + ' '.join(cmd))
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=str(ROOT))
    dt = time.perf_counter() - t0
    print(f'[{label}] exit={proc.returncode} wall={dt:.1f}s')
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)
    return dt


def main():
    ap = argparse.ArgumentParser(description='Final one-command benchmark pipeline (S1-S6 + stats + figures)')
    ap.add_argument('--seed-range', default='0-29', help='Inclusive range or comma list, e.g., 0-29')
    ap.add_argument('--max-steps', type=int, default=2000)
    ap.add_argument('--prefix', default='entcom_final')
    ap.add_argument('--with-timing-extras', action='store_true')
    args = ap.parse_args()

    RESULTS.mkdir(exist_ok=True)
    t0 = time.perf_counter()

    runs_csv = RESULTS / f'{args.prefix}_runs.csv'
    summary_csv = RESULTS / f'{args.prefix}_summary.csv'
    summary_json = RESULTS / f'{args.prefix}_summary.json'
    figs_dir = RESULTS / f'{args.prefix}_figures'
    manifest = RESULTS / f'{args.prefix}_pipeline_manifest.json'

    timings = {}
    timings['batch'] = run_cmd(
        [sys.executable, '-m', 'benchmark.batch_benchmarks', '--seed-range', args.seed_range, '--max-steps', str(args.max_steps), '--out-prefix', args.prefix],
        'Batch S1-S6'
    )

    # Figures from run-level CSV
    timings['figures'] = run_cmd(
        [sys.executable, '-m', 'benchmark.plot_results', str(runs_csv), '--out-dir', str(figs_dir)],
        'Figures'
    )

    # Stats (best-effort; continue even if scipy missing)
    stats_jobs = [
        ('S1_steps', [sys.executable, '-m', 'benchmark.stat_tests', str(runs_csv), '--metric', 'steps_survived', '--group', 'algorithm', '--scenario', 'S1_algo_compare_extended']),
        ('S1_cpi', [sys.executable, '-m', 'benchmark.stat_tests', str(runs_csv), '--metric', 'chase_pressure_index', '--group', 'algorithm', '--scenario', 'S1_algo_compare_extended']),
        ('S6_fallbacks', [sys.executable, '-m', 'benchmark.stat_tests', str(runs_csv), '--metric', 'adaptive_fallbacks_total', '--group', 'decision_budget_ms', '--scenario', 'S6_budget_sensitivity']),
        ('S6_ptb_dense', [sys.executable, '-m', 'benchmark.stat_tests', str(runs_csv), '--metric', 'playability_threat_balance', '--group', 'decision_budget_ms', '--scenario', 'S6_budget_sensitivity', '--where', 'map_name=map_dense_28x31.txt']),
    ]
    if args.with_timing_extras:
        timings['timing_audit'] = run_cmd(
            [sys.executable, '-m', 'benchmark.timing_audit', '--prefix', args.prefix],
            'Timing audit'
        )
        timings['attempt_return'] = run_cmd(
            [sys.executable, '-m', 'benchmark.timing_attempt_return', '--prefix', args.prefix,
            '--seed-range', args.seed_range, '--max-steps', str(args.max_steps)],
            'Attempted vs returned timing (S1+S6)'
        )
        timings['interrupting_compare'] = run_cmd(
            [sys.executable, '-m', 'benchmark.interrupting_compare', '--prefix', args.prefix,
            '--seed-range', args.seed_range, '--max-steps', str(args.max_steps)],
            'Interrupting vs posthoc compare'
        )
    stats_log = RESULTS / f'{args.prefix}_stats_log.txt'
    with stats_log.open('w', encoding='utf-8') as logf:
        for name, cmd in stats_jobs:
            print(f'\n=== Stats: {name} ===')
            logf.write(f'\n=== Stats: {name} ===\n')
            logf.write('> ' + ' '.join(cmd) + '\n')
            t_job = time.perf_counter()
            proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
            dt = time.perf_counter() - t_job
            timings[f'stats_{name}'] = dt
            if proc.stdout:
                print(proc.stdout)
                logf.write(proc.stdout)
            if proc.stderr:
                print(proc.stderr)
                logf.write(proc.stderr)
            if proc.returncode != 0:
                msg = f'[WARN] stats job {name} failed (exit={proc.returncode}); continuing.\n'
                print(msg)
                logf.write(msg)

    total_dt = time.perf_counter() - t0
    payload = {
        'prefix': args.prefix,
        'seed_range': args.seed_range,
        'max_steps': args.max_steps,
        'runs_csv': str(runs_csv),
        'summary_csv': str(summary_csv),
        'summary_json': str(summary_json),
        'figures_dir': str(figs_dir),
        'stats_log': str(stats_log),
        'timings_s': timings,
        'total_wall_time_s': total_dt,
    }
    manifest.write_text(json.dumps(payload, indent=2), encoding='utf-8')
    print('\n=== Final pipeline complete ===')
    print(json.dumps(payload, indent=2))


if __name__ == '__main__':
    main()
