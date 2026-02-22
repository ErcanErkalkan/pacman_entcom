from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

Cell = Tuple[int, int]


def manhattan(a: Cell, b: Cell) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def bfs_first_step(grid, start: Cell, target: Cell):
    from collections import deque
    t0 = time.perf_counter_ns()
    if start == target:
        return {'next_cell': start, 'expansions': 0, 'path_len': 0, 'decision_time_ms': 0.0}
    q = deque([start])
    prev = {start: None}
    expansions = 0
    while q:
        cur = q.popleft()
        expansions += 1
        for nb in grid.valid_neighbors(cur):
            if nb in prev:
                continue
            prev[nb] = cur
            if nb == target:
                q.clear()
                break
            q.append(nb)
    if target not in prev:
        dt = (time.perf_counter_ns() - t0) / 1e6
        return {'next_cell': start, 'expansions': expansions, 'path_len': 0, 'decision_time_ms': dt}
    cur = target
    path_len = 0
    while prev[cur] is not None and prev[cur] != start:
        cur = prev[cur]
        path_len += 1
    dt = (time.perf_counter_ns() - t0) / 1e6
    return {'next_cell': cur if prev[cur] is not None or cur == target else start,
            'expansions': expansions, 'path_len': path_len + 1, 'decision_time_ms': dt}


def astar_first_step(grid, start: Cell, target: Cell):
    import heapq
    t0 = time.perf_counter_ns()
    if start == target:
        return {'next_cell': start, 'expansions': 0, 'path_len': 0, 'decision_time_ms': 0.0}
    open_heap = [(manhattan(start, target), 0, start)]
    prev = {start: None}
    g = {start: 0}
    seen = set()
    expansions = 0
    while open_heap:
        _, gc, cur = heapq.heappop(open_heap)
        if cur in seen:
            continue
        seen.add(cur)
        expansions += 1
        if cur == target:
            break
        for nb in grid.valid_neighbors(cur):
            ng = gc + 1
            if ng < g.get(nb, 10**9):
                g[nb] = ng
                prev[nb] = cur
                heapq.heappush(open_heap, (ng + manhattan(nb, target), ng, nb))
    if target not in prev:
        dt = (time.perf_counter_ns() - t0) / 1e6
        return {'next_cell': start, 'expansions': expansions, 'path_len': 0, 'decision_time_ms': dt}
    cur = target
    path_len = 0
    while prev[cur] is not None and prev[cur] != start:
        cur = prev[cur]
        path_len += 1
    dt = (time.perf_counter_ns() - t0) / 1e6
    return {'next_cell': cur if prev[cur] is not None or cur == target else start,
            'expansions': expansions, 'path_len': path_len + 1, 'decision_time_ms': dt}


def greedy_first_step(grid, start: Cell, target: Cell):
    t0 = time.perf_counter_ns()
    nbs = list(grid.valid_neighbors(start))
    if not nbs:
        dt = (time.perf_counter_ns() - t0) / 1e6
        return {'next_cell': start, 'expansions': 0, 'path_len': 0, 'decision_time_ms': dt}
    nxt = min(nbs, key=lambda c: manhattan(c, target))
    dt = (time.perf_counter_ns() - t0) / 1e6
    return {'next_cell': nxt, 'expansions': len(nbs), 'path_len': manhattan(nxt, target), 'decision_time_ms': dt}


def random_first_step(grid, start: Cell, target: Cell, rng: random.Random):
    t0 = time.perf_counter_ns()
    nbs = list(grid.valid_neighbors(start))
    if not nbs:
        dt = (time.perf_counter_ns() - t0) / 1e6
        return {'next_cell': start, 'expansions': 0, 'path_len': 0, 'decision_time_ms': dt}
    nxt = rng.choice(nbs)
    dt = (time.perf_counter_ns() - t0) / 1e6
    return {'next_cell': nxt, 'expansions': len(nbs), 'path_len': 0, 'decision_time_ms': dt}


def hybrid_first_step(grid, start: Cell, target: Cell, rng: random.Random, near_dist: int = 4, far_dist: int = 12):
    """Distance-aware hybrid policy: greedy nearby, A* mid-range, BFS far.

    This is a lightweight novelty add-on suitable for comparative evaluation.
    """
    d = manhattan(start, target)
    if d <= near_dist:
        r = greedy_first_step(grid, start, target)
        r['sub_algo'] = 'greedy'
        return r
    if d <= far_dist:
        r = astar_first_step(grid, start, target)
        r['sub_algo'] = 'astar'
        return r
    # far away: BFS gives stable behavior and is a meaningful comparison point here
    r = bfs_first_step(grid, start, target)
    r['sub_algo'] = 'bfs'
    return r


@dataclass
class PacmanAgentBase:
    pos: Cell
    rng: random.Random
    last_pos: Optional[Cell] = None

    def step(self, grid, ghosts: Optional[list[Cell]] = None, pellets: Optional[set[Cell]] = None):
        return self.pos

    def _neighbors_without_backtrack(self, grid):
        nbs = list(grid.valid_neighbors(self.pos))
        if not nbs:
            return nbs
        if self.last_pos is not None and len(nbs) > 1:
            nbs2 = [c for c in nbs if c != self.last_pos]
            if nbs2:
                nbs = nbs2
        return nbs

    def _move_to(self, nxt: Cell):
        self.last_pos = self.pos
        self.pos = nxt
        return self.pos


@dataclass
class PacmanRandomAgent(PacmanAgentBase):
    def step(self, grid, ghosts: Optional[list[Cell]] = None, pellets: Optional[set[Cell]] = None):
        nbs = self._neighbors_without_backtrack(grid)
        if not nbs:
            return self.pos
        return self._move_to(self.rng.choice(nbs))


@dataclass
class PacmanPelletSeekingAgent(PacmanAgentBase):
    """Greedy-to-pellet with tie-break randomization for repeatable but nontrivial behavior."""
    def step(self, grid, ghosts: Optional[list[Cell]] = None, pellets: Optional[set[Cell]] = None):
        nbs = self._neighbors_without_backtrack(grid)
        if not nbs:
            return self.pos
        if not pellets:
            return self._move_to(self.rng.choice(nbs))
        # Prefer immediate pellet collection, otherwise reduce distance to nearest pellet among a sample.
        pellet_set = pellets if pellets is not None else set()
        scored = []
        for nb in nbs:
            immediate = 0 if nb in pellet_set else 1
            # local proxy: Manhattan to closest pellet among a bounded sample to keep runtime low
            closest = min((manhattan(nb, p) for p in pellet_set), default=0)
            scored.append((immediate, closest, self.rng.random(), nb))
        _, _, _, best = min(scored)
        return self._move_to(best)


@dataclass
class PacmanEvasiveAgent(PacmanAgentBase):
    """Maximizes distance from nearest ghost; pellet is secondary objective."""
    def step(self, grid, ghosts: Optional[list[Cell]] = None, pellets: Optional[set[Cell]] = None):
        nbs = self._neighbors_without_backtrack(grid)
        if not nbs:
            return self.pos
        ghosts = ghosts or []
        if not ghosts:
            return self._move_to(self.rng.choice(nbs))
        scored = []
        for nb in nbs:
            nearest_ghost = min((manhattan(nb, g) for g in ghosts), default=999)
            pellet_bonus = 1 if pellets and nb in pellets else 0
            scored.append((-nearest_ghost, -pellet_bonus, self.rng.random(), nb))
        # Since we're minimizing tuple, use inverse signs to maximize ghost distance and pellet bonus.
        _, _, _, best = min(scored)
        return self._move_to(best)


@dataclass
class PacmanHybridAgent(PacmanAgentBase):
    danger_distance: int = 4

    def step(self, grid, ghosts: Optional[list[Cell]] = None, pellets: Optional[set[Cell]] = None):
        ghosts = ghosts or []
        if ghosts:
            dmin = min(manhattan(self.pos, g) for g in ghosts)
            if dmin <= self.danger_distance:
                evasive = PacmanEvasiveAgent(self.pos, self.rng, self.last_pos)
                out = evasive.step(grid, ghosts=ghosts, pellets=pellets)
                self.pos, self.last_pos = evasive.pos, evasive.last_pos
                return out
        seeker = PacmanPelletSeekingAgent(self.pos, self.rng, self.last_pos)
        out = seeker.step(grid, ghosts=ghosts, pellets=pellets)
        self.pos, self.last_pos = seeker.pos, seeker.last_pos
        return out


PACMAN_POLICIES = {
    'random': PacmanRandomAgent,
    'pellet': PacmanPelletSeekingAgent,
    'evasive': PacmanEvasiveAgent,
    'hybrid': PacmanHybridAgent,
}


@dataclass
class GhostAgent:
    algo: str
    pos: Cell
    rng: random.Random
    replan_interval: int = 1
    adaptive_replan: bool = False
    decision_budget_ms: Optional[float] = None
    near_dist: int = 4
    far_dist: int = 12
    _counter: int = 0
    _next_cell: Optional[Cell] = None
    stats: Dict[str, float] = field(default_factory=lambda: {
        'decision_calls': 0,
        'decision_time_ms_total': 0.0,
        'expansions_total': 0.0,
        'path_len_total': 0.0,
        'moves': 0,
        'adaptive_fallbacks': 0,
        'subalgo_bfs': 0,
        'subalgo_astar': 0,
        'subalgo_greedy': 0,
        'subalgo_random': 0,
        'replans': 0,
    })

    def _base_algo_decide(self, grid, pac_pos: Cell):
        if self.algo == 'random':
            r = random_first_step(grid, self.pos, pac_pos, self.rng)
            r['sub_algo'] = 'random'
            return r
        if self.algo == 'greedy':
            r = greedy_first_step(grid, self.pos, pac_pos)
            r['sub_algo'] = 'greedy'
            return r
        if self.algo == 'bfs':
            r = bfs_first_step(grid, self.pos, pac_pos)
            r['sub_algo'] = 'bfs'
            return r
        if self.algo == 'astar':
            r = astar_first_step(grid, self.pos, pac_pos)
            r['sub_algo'] = 'astar'
            return r
        if self.algo == 'hybrid':
            return hybrid_first_step(grid, self.pos, pac_pos, self.rng, near_dist=self.near_dist, far_dist=self.far_dist)
        if self.algo == 'adaptive_hybrid':
            # Start with hybrid, then if over budget downgrade A*/BFS to greedy for this step.
            r = hybrid_first_step(grid, self.pos, pac_pos, self.rng, near_dist=self.near_dist, far_dist=self.far_dist)
            if self.decision_budget_ms is not None and r.get('decision_time_ms', 0.0) > self.decision_budget_ms:
                self.stats['adaptive_fallbacks'] += 1
                r2 = greedy_first_step(grid, self.pos, pac_pos)
                r2['sub_algo'] = 'greedy'
                r2['adaptive_note'] = 'fallback_budget'
                return r2
            return r
        raise ValueError(f'Unknown algo: {self.algo}')

    def _decide(self, grid, pac_pos: Cell):
        result = self._base_algo_decide(grid, pac_pos)
        self.stats['decision_calls'] += 1
        self.stats['decision_time_ms_total'] += float(result.get('decision_time_ms', 0.0))
        self.stats['expansions_total'] += float(result.get('expansions', 0.0))
        self.stats['path_len_total'] += float(result.get('path_len', 0.0))
        sub = str(result.get('sub_algo', self.algo)).lower()
        key = f'subalgo_{sub}'
        if key in self.stats:
            self.stats[key] += 1
        self._next_cell = result.get('next_cell', self.pos)
        return result

    def _effective_replan_interval(self, pac_pos: Cell) -> int:
        if not self.adaptive_replan:
            return max(1, self.replan_interval)
        d = manhattan(self.pos, pac_pos)
        # Closer targets -> replan more often; farther targets -> less often.
        if d <= self.near_dist:
            return 1
        if d <= self.far_dist:
            return max(1, self.replan_interval)
        return max(1, self.replan_interval * 2)

    def step(self, grid, pac_pos: Cell):
        self._counter += 1
        eff_interval = self._effective_replan_interval(pac_pos)
        if self._next_cell is None or self._counter >= eff_interval:
            self._decide(grid, pac_pos)
            self._counter = 0
            self.stats['replans'] += 1
        if self._next_cell is not None and not grid.is_blocked(*self._next_cell):
            self.pos = self._next_cell
        self.stats['moves'] += 1
        return self.pos
