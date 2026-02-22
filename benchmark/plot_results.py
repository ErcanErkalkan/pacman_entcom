"""Generate publication-friendly figures from benchmark CSV summaries."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt


def read_rows(path: str):
    with open(path, 'r', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def to_float(x, default=0.0):
    try:
        return float(x)
    except Exception:
        return default


def bar_chart(rows, metric, scenario, out_png):
    rs = [r for r in rows if r.get('scenario') == scenario]
    groups = defaultdict(list)
    for r in rs:
        groups[r['algorithm']].append(to_float(r.get(metric)))
    algos = sorted(groups)
    means = [sum(groups[a]) / len(groups[a]) if groups[a] else 0 for a in algos]

    plt.figure(figsize=(9, 5))
    plt.bar(algos, means)
    plt.ylabel(metric)
    plt.title(f'{metric} by algorithm ({scenario})')
    plt.xticks(rotation=20)
    plt.tight_layout()
    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_png, dpi=200)
    plt.close()
    print(f'Wrote {out_png}')


def line_budget(rows, metric, scenario, out_png):
    rs = [r for r in rows if r.get('scenario') == scenario]
    pts = []
    for r in rs:
        b = r.get('decision_budget_ms', '')
        if b == '':
            continue
        pts.append((to_float(b), to_float(r.get(metric))))
    if not pts:
        print('No points for budget plot')
        return
    by_b = defaultdict(list)
    for b, y in pts:
        by_b[b].append(y)
    xs = sorted(by_b)
    ys = [sum(by_b[x]) / len(by_b[x]) for x in xs]

    plt.figure(figsize=(8, 5))
    plt.plot(xs, ys, marker='o')
    plt.xlabel('Decision budget (ms)')
    plt.ylabel(metric)
    plt.title(f'{metric} vs decision budget ({scenario})')
    plt.tight_layout()
    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_png, dpi=200)
    plt.close()
    print(f'Wrote {out_png}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('csv_path')
    ap.add_argument('--out-dir', default='results/figures')
    args = ap.parse_args()
    rows = read_rows(args.csv_path)
    out_dir = Path(args.out_dir)
    bar_chart(rows, 'steps_survived', 'S1_algo_compare_extended', out_dir / 's1_steps_survived_bar.png')
    bar_chart(rows, 'chase_pressure_index', 'S1_algo_compare_extended', out_dir / 's1_cpi_bar.png')
    bar_chart(rows, 'playability_threat_balance', 'S1_algo_compare_extended', out_dir / 's1_ptb_bar.png')
    line_budget(rows, 'playability_threat_balance', 'S6_budget_sensitivity', out_dir / 's6_budget_ptb.png')


if __name__ == '__main__':
    main()
