"""Statistical tests for benchmark CSV (requires scipy).

Performs Kruskal-Wallis across groups for a selected metric and optional pairwise
Mann-Whitney U tests with Bonferroni correction.
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('csv_path')
    ap.add_argument('--metric', default='steps_survived')
    ap.add_argument('--group', default='algorithm')
    ap.add_argument('--scenario', default=None)
    ap.add_argument('--where', action='append', default=[], help='Filter rows: key=value (repeatable)')
    args = ap.parse_args()

    with open(args.csv_path, 'r', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))

    if args.scenario is not None:
        rows = [r for r in rows if r.get('scenario') == args.scenario]
    for expr in args.where:
        if '=' not in expr:
            raise SystemExit(f'Invalid --where expression: {expr}')
        k, v = expr.split('=', 1)
        rows = [r for r in rows if str(r.get(k, '')) == v]

    groups = defaultdict(list)
    for r in rows:
        try:
            groups[r[args.group]].append(float(r[args.metric]))
        except (ValueError, KeyError):
            continue
    if len(groups) < 2:
        raise SystemExit('Need at least two groups with numeric values')

    try:
        from scipy import stats
    except Exception:
        raise SystemExit('scipy is required for stat_tests.py')

    keys = sorted(groups.keys())
    samples = [groups[k] for k in keys]
    try:
        H, p = stats.kruskal(*samples)
        print(f'Kruskal-Wallis metric={args.metric} group={args.group}: H={H:.4f}, p={p:.6g}')
    except ValueError as e:
        if 'identical' in str(e).lower():
            print(f'Kruskal-Wallis metric={args.metric} group={args.group}: all values identical across groups (no discriminative variance)')
            H = p = None
        else:
            raise
    print('Groups and n:')
    for k in keys:
        print(f'  - {k}: n={len(groups[k])}')

    print('\nPairwise Mann-Whitney U (Bonferroni corrected):')
    m = len(keys) * (len(keys) - 1) // 2
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = keys[i], keys[j]
            U, p_pair = stats.mannwhitneyu(groups[a], groups[b], alternative='two-sided')
            p_corr = min(1.0, p_pair * m)
            print(f'  {a} vs {b}: U={U:.2f}, p={p_pair:.6g}, p_bonf={p_corr:.6g}')


if __name__ == '__main__':
    main()
