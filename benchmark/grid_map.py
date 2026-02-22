from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Set, Tuple, Optional
from collections import deque

Cell = Tuple[int, int]


@dataclass
class GridMap:
    width: int
    height: int
    walls: Set[Cell]
    pellets: Set[Cell]

    @classmethod
    def from_txt(cls, path: str | Path) -> 'GridMap':
        path = Path(path)
        lines: List[str] = []
        with path.open('r', encoding='utf-8', errors='ignore') as f:
            for raw in f:
                s = raw.strip()
                if s and set(s) <= {'0', '1'}:
                    lines.append(s)
        if not lines:
            raise ValueError(f'No valid 0/1 map rows found in {path}')
        return cls.from_lines(lines)

    @classmethod
    def from_lines(cls, lines: List[str]) -> 'GridMap':
        if not lines:
            raise ValueError('Empty map')
        w = len(lines[0])
        if any(len(r) != w for r in lines):
            raise ValueError('Inconsistent row widths')
        walls: Set[Cell] = set()
        pellets: Set[Cell] = set()
        for y, row in enumerate(lines):
            for x, ch in enumerate(row):
                if ch == '1':
                    walls.add((x, y))
                else:
                    pellets.add((x, y))
        if not pellets:
            raise ValueError('Map has no open cells')
        return cls(width=w, height=len(lines), walls=walls, pellets=pellets)

    def to_lines(self) -> List[str]:
        out: List[str] = []
        for y in range(self.height):
            row = []
            for x in range(self.width):
                row.append('1' if (x, y) in self.walls else '0')
            out.append(''.join(row))
        return out

    def save_txt(self, path: str | Path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('\n'.join(self.to_lines()) + '\n', encoding='utf-8')

    def is_blocked(self, x: int, y: int) -> bool:
        return x < 0 or y < 0 or x >= self.width or y >= self.height or (x, y) in self.walls

    def valid_neighbors(self, cell: Cell):
        x, y = cell
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if not self.is_blocked(nx, ny):
                yield (nx, ny)

    def open_cells(self) -> List[Cell]:
        return list(self.pellets)

    def center_open_cell(self) -> Cell:
        cx, cy = self.width // 2, self.height // 2
        return min(self.pellets, key=lambda c: (c[0] - cx) ** 2 + (c[1] - cy) ** 2)

    def upper_center_open_cell(self, dy: int = -4) -> Cell:
        cx, cy = self.width // 2, self.height // 2 + dy
        return min(self.pellets, key=lambda c: (c[0] - cx) ** 2 + (c[1] - cy) ** 2)

    def shortest_path_len(self, start: Cell, target: Cell) -> Optional[int]:
        if start == target:
            return 0
        if start in self.walls or target in self.walls:
            return None
        q = deque([(start, 0)])
        seen = {start}
        while q:
            cur, d = q.popleft()
            for nb in self.valid_neighbors(cur):
                if nb in seen:
                    continue
                if nb == target:
                    return d + 1
                seen.add(nb)
                q.append((nb, d + 1))
        return None

    def reachable_fraction_from(self, start: Cell) -> float:
        if start in self.walls:
            return 0.0
        q = deque([start])
        seen = {start}
        while q:
            cur = q.popleft()
            for nb in self.valid_neighbors(cur):
                if nb not in seen:
                    seen.add(nb)
                    q.append(nb)
        return len(seen) / max(1, len(self.pellets))
