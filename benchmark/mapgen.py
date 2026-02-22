"""Procedural maze generation for benchmark generalization experiments.

Produces connected 0/1 maps with boundary walls and controllable density. The output is not
intended to mimic original Pac-Man mazes; it provides additional distributions for sensitivity tests.
"""

from __future__ import annotations

import argparse
import random
from pathlib import Path

from .grid_map import GridMap


def _is_connected(lines):
    grid = GridMap.from_lines(lines)
    start = grid.center_open_cell()
    return grid.reachable_fraction_from(start) >= 0.98


def generate_connected_map(width: int = 28, height: int = 31, density: float = 0.22, seed: int = 0,
                           enforce_symmetry: bool = True, max_tries: int = 300) -> GridMap:
    rng = random.Random(seed)
    if width < 7 or height < 7:
        raise ValueError('Map too small')
    for _ in range(max_tries):
        rows = [['1'] * width for _ in range(height)]
        # Open interior first
        for y in range(1, height - 1):
            for x in range(1, width - 1):
                rows[y][x] = '0'
        # Sprinkle walls in interior while preserving central spawn corridors
        for y in range(2, height - 2):
            for x in range(2, width - 2):
                if abs(x - width // 2) <= 1 and abs(y - height // 2) <= 3:
                    continue
                if rng.random() < density:
                    rows[y][x] = '1'
                    if enforce_symmetry:
                        sx = width - 1 - x
                        rows[y][sx] = '1'
        # Carve a few guaranteed corridors to improve connectivity and chase dynamics.
        for y in [height // 2, height // 3, (2 * height) // 3]:
            for x in range(1, width - 1):
                rows[y][x] = '0'
        for x in [width // 2, width // 3, (2 * width) // 3]:
            for y in range(1, height - 1):
                rows[y][x] = '0'
        lines = [''.join(r) for r in rows]
        if _is_connected(lines):
            return GridMap.from_lines(lines)
    # Fallback: sparse open map if constraints fail repeatedly.
    fallback = ['1' * width] + ['1' + '0' * (width - 2) + '1' for _ in range(height - 2)] + ['1' * width]
    return GridMap.from_lines(fallback)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--width', type=int, default=28)
    ap.add_argument('--height', type=int, default=31)
    ap.add_argument('--density', type=float, default=0.22)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--count', type=int, default=1)
    ap.add_argument('--out-dir', default='assets/maps/procedural')
    ap.add_argument('--prefix', default='proc')
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for i in range(args.count):
        seed = args.seed + i
        gm = generate_connected_map(args.width, args.height, args.density, seed)
        out = out_dir / f'{args.prefix}_w{args.width}_h{args.height}_d{args.density:.2f}_s{seed}.txt'
        gm.save_txt(out)
        print(f'Wrote {out}')


if __name__ == '__main__':
    main()
