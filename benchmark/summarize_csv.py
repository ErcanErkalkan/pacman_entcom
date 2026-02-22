from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('csv_path')
    ap.add_argument('--group-by', default='algorithm')
    args = ap.parse_args()

    rows = []
    with open(args.csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)

    groups = defaultdict(list)
    for r in rows:
        groups[r[args.group_by]].append(r)

    out = {}
    metrics = ['steps_survived', 'score', 'pellets_eaten', 'ghost_decision_time_ms_mean', 'ghost_expansions_mean']
    for k, rs in groups.items():
        out[k] = {'n': len(rs)}
        for m in metrics:
            vals = [float(x[m]) for x in rs if x.get(m) not in (None, '')]
            if not vals:
                continue
            out[k][m + '_mean'] = statistics.fmean(vals)
            out[k][m + '_std'] = statistics.stdev(vals) if len(vals) > 1 else 0.0

    out_path = Path(args.csv_path).with_suffix('.summary.json')
    out_path.write_text(json.dumps(out, indent=2), encoding='utf-8')
    print(json.dumps(out, indent=2))
    print(f'Wrote {out_path}')


if __name__ == '__main__':
    main()
