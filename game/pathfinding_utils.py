"""Pathfinding helpers and instrumentation for ghost agents.

Utilities are shared by Random/Greedy/BFS/A* ghost implementations and by the
benchmark scripts. The helpers return a decision report dict to support logging
(e.g., node expansions and timing in headless benchmarks or real-time gameplay).
"""

from __future__ import annotations

import collections
import heapq
import time
from typing import Dict, Iterable, List, Optional, Tuple

Grid = Tuple[int, int]

DIRS_4: Tuple[Grid, ...] = ((1, 0), (-1, 0), (0, 1), (0, -1))


def tile_of(vec, tile: int) -> Grid:
    return (int(vec.x // tile), int(vec.y // tile))


def center_of(cell: Grid, tile: int):
    x, y = cell
    return ((x + 0.5) * tile, (y + 0.5) * tile)


def manhattan(a: Grid, b: Grid) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def valid_neighbors(maze, cell: Grid) -> List[Grid]:
    x, y = cell
    out: List[Grid] = []
    for dx, dy in DIRS_4:
        nx, ny = x + dx, y + dy
        if not maze.is_blocked(nx, ny):
            out.append((nx, ny))
    return out


def reconstruct_first_step(prev: Dict[Grid, Optional[Grid]], start: Grid, target: Grid) -> Grid:
    if target not in prev:
        return start
    cur = target
    while prev[cur] is not None and prev[cur] != start:
        cur = prev[cur]
    return cur


def bfs_first_step(maze, start: Grid, target: Grid):
    t0 = time.perf_counter_ns()
    if start == target:
        return {
            'next_cell': start,
            'reachable': True,
            'expansions': 0,
            'path_len': 0,
            'decision_time_ms': (time.perf_counter_ns() - t0) / 1e6,
            'algorithm': 'bfs',
        }
    q = collections.deque([start])
    prev: Dict[Grid, Optional[Grid]] = {start: None}
    expansions = 0
    found = False
    while q:
        cx, cy = q.popleft()
        expansions += 1
        for dx, dy in DIRS_4:
            nx, ny = cx + dx, cy + dy
            nxt = (nx, ny)
            if nxt in prev or maze.is_blocked(nx, ny):
                continue
            prev[nxt] = (cx, cy)
            if nxt == target:
                found = True
                q.clear()
                break
            q.append(nxt)
    next_cell = reconstruct_first_step(prev, start, target)
    path_len = 0
    if target in prev:
        cur = target
        while cur != start and prev[cur] is not None:
            path_len += 1
            cur = prev[cur]
    dt_ms = (time.perf_counter_ns() - t0) / 1e6
    return {
        'next_cell': next_cell,
        'reachable': found or (start == target) or (target in prev),
        'expansions': expansions,
        'path_len': path_len,
        'decision_time_ms': dt_ms,
        'algorithm': 'bfs',
    }


def astar_first_step(maze, start: Grid, target: Grid):
    t0 = time.perf_counter_ns()
    if start == target:
        return {
            'next_cell': start,
            'reachable': True,
            'expansions': 0,
            'path_len': 0,
            'decision_time_ms': (time.perf_counter_ns() - t0) / 1e6,
            'algorithm': 'astar',
        }
    open_heap = []
    heapq.heappush(open_heap, (manhattan(start, target), 0, start))
    prev: Dict[Grid, Optional[Grid]] = {start: None}
    gscore = {start: 0}
    closed = set()
    expansions = 0
    while open_heap:
        _, _, cur = heapq.heappop(open_heap)
        if cur in closed:
            continue
        closed.add(cur)
        expansions += 1
        if cur == target:
            break
        for nb in valid_neighbors(maze, cur):
            if nb in closed:
                continue
            tentative = gscore[cur] + 1
            if tentative < gscore.get(nb, 10**9):
                gscore[nb] = tentative
                prev[nb] = cur
                f = tentative + manhattan(nb, target)
                heapq.heappush(open_heap, (f, tentative, nb))
    next_cell = reconstruct_first_step(prev, start, target)
    path_len = 0
    if target in prev:
        cur = target
        while cur != start and prev[cur] is not None:
            path_len += 1
            cur = prev[cur]
    dt_ms = (time.perf_counter_ns() - t0) / 1e6
    return {
        'next_cell': next_cell,
        'reachable': target in prev,
        'expansions': expansions,
        'path_len': path_len,
        'decision_time_ms': dt_ms,
        'algorithm': 'astar',
    }


def greedy_first_step(maze, start: Grid, target: Grid):
    t0 = time.perf_counter_ns()
    nbs = valid_neighbors(maze, start)
    if not nbs:
        next_cell = start
    else:
        next_cell = min(nbs, key=lambda c: manhattan(c, target))
    dt_ms = (time.perf_counter_ns() - t0) / 1e6
    return {
        'next_cell': next_cell,
        'reachable': True,
        'expansions': len(nbs),
        'path_len': manhattan(next_cell, target) if next_cell != start else 0,
        'decision_time_ms': dt_ms,
        'algorithm': 'greedy',
    }

def hybrid_first_step(maze, start: Grid, target: Grid, near_dist: int = 4, far_dist: int = 12):
    """Distance-aware hybrid strategy: greedy near, A* mid-range, BFS far."""
    d = manhattan(start, target)
    if d <= near_dist:
        out = greedy_first_step(maze, start, target)
        out['algorithm'] = 'hybrid(greedy)'
        return out
    if d <= far_dist:
        out = astar_first_step(maze, start, target)
        out['algorithm'] = 'hybrid(astar)'
        return out
    out = bfs_first_step(maze, start, target)
    out['algorithm'] = 'hybrid(bfs)'
    return out

