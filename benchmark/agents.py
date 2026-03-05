from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional, Tuple

Cell = Tuple[int, int]


def manhattan(a: Cell, b: Cell) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def bfs_first_step(grid, start: Cell, target: Cell, deadline_ns: Optional[int] = None) -> Dict[str, Any]:
    """
    Returns a dict with:
      next_cell, expansions, path_len, decision_time_ms
    decision_time_ms is the time for this routine (used as attempted time when called as an attempt).
    """
    from collections import deque

    t0 = time.perf_counter_ns()
    if start == target:
        return {"next_cell": start, "expansions": 0, "path_len": 0, "decision_time_ms": 0.0}

    q = deque([start])
    prev = {start: None}
    expansions = 0

    while q:
        cur = q.popleft()
        expansions += 1
        if deadline_ns is not None and (expansions & 63) == 0:
            if time.perf_counter_ns() > deadline_ns:
                dt = (time.perf_counter_ns() - t0) / 1e6
                return {
                    "next_cell": start,
                    "expansions": expansions,
                    "path_len": 0,
                    "decision_time_ms": dt,
                    "timed_out": 1,
                }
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
        return {"next_cell": start, "expansions": expansions, "path_len": 0, "decision_time_ms": dt}

    cur = target
    path_len = 0
    while prev[cur] is not None and prev[cur] != start:
        cur = prev[cur]
        path_len += 1

    dt = (time.perf_counter_ns() - t0) / 1e6
    return {
        "next_cell": cur if (prev[cur] is not None or cur == target) else start,
        "expansions": expansions,
        "path_len": path_len + 1,
        "decision_time_ms": dt,
    }


def astar_first_step(grid, start: Cell, target: Cell, deadline_ns: Optional[int] = None)-> Dict[str, Any]:
    """
    Returns a dict with:
      next_cell, expansions, path_len, decision_time_ms
    decision_time_ms is the time for this routine (used as attempted time when called as an attempt).
    """
    import heapq

    t0 = time.perf_counter_ns()
    if start == target:
        return {"next_cell": start, "expansions": 0, "path_len": 0, "decision_time_ms": 0.0}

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
        if deadline_ns is not None and (expansions & 63) == 0:
            if time.perf_counter_ns() > deadline_ns:
                dt = (time.perf_counter_ns() - t0) / 1e6
                return {
                    "next_cell": start,
                    "expansions": expansions,
                    "path_len": 0,
                    "decision_time_ms": dt,
                    "timed_out": 1,
                }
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
        return {"next_cell": start, "expansions": expansions, "path_len": 0, "decision_time_ms": dt}

    cur = target
    path_len = 0
    while prev[cur] is not None and prev[cur] != start:
        cur = prev[cur]
        path_len += 1

    dt = (time.perf_counter_ns() - t0) / 1e6
    return {
        "next_cell": cur if (prev[cur] is not None or cur == target) else start,
        "expansions": expansions,
        "path_len": path_len + 1,
        "decision_time_ms": dt,
    }


def greedy_first_step(grid, start: Cell, target: Cell) -> Dict[str, Any]:
    """
    Greedy step: choose neighbor minimizing Manhattan distance to target.
    decision_time_ms is the time for greedy selection (returned-action time when used as fallback).
    """
    t0 = time.perf_counter_ns()
    nbs = list(grid.valid_neighbors(start))
    if not nbs:
        dt = (time.perf_counter_ns() - t0) / 1e6
        return {"next_cell": start, "expansions": 0, "path_len": 0, "decision_time_ms": dt}

    nxt = min(nbs, key=lambda c: manhattan(c, target))
    dt = (time.perf_counter_ns() - t0) / 1e6
    return {"next_cell": nxt, "expansions": len(nbs), "path_len": manhattan(nxt, target), "decision_time_ms": dt}


def random_first_step(grid, start: Cell, target: Cell, rng: random.Random) -> Dict[str, Any]:
    t0 = time.perf_counter_ns()
    nbs = list(grid.valid_neighbors(start))
    if not nbs:
        dt = (time.perf_counter_ns() - t0) / 1e6
        return {"next_cell": start, "expansions": 0, "path_len": 0, "decision_time_ms": dt}

    nxt = rng.choice(nbs)
    dt = (time.perf_counter_ns() - t0) / 1e6
    return {"next_cell": nxt, "expansions": len(nbs), "path_len": 0, "decision_time_ms": dt}


def hybrid_first_step(
    grid,
    start: Cell,
    target: Cell,
    rng: random.Random,
    near_dist: int = 4,
    far_dist: int = 12,
) -> Dict[str, Any]:
    """
    Distance-aware hybrid policy: greedy nearby, A* mid-range, BFS far.
    decision_time_ms corresponds to the chosen sub-policy cost.
    """
    d = manhattan(start, target)
    if d <= near_dist:
        r = greedy_first_step(grid, start, target)
        r["sub_algo"] = "greedy"
        return r
    if d <= far_dist:
        r = astar_first_step(grid, start, target)
        r["sub_algo"] = "astar"
        return r

    r = bfs_first_step(grid, start, target)
    r["sub_algo"] = "bfs"
    return r

def hybrid_first_step_interrupting(
    grid,
    start: Cell,
    target: Cell,
    rng: random.Random,
    deadline_ns: Optional[int],
    near_dist: int = 4,
    far_dist: int = 12,
):
    d = manhattan(start, target)
    if d <= near_dist:
        r = greedy_first_step(grid, start, target)
        r["sub_algo"] = "greedy"
        return r
    if d <= far_dist:
        r = astar_first_step(grid, start, target, deadline_ns=deadline_ns)
        r["sub_algo"] = "astar"
        return r
    r = bfs_first_step(grid, start, target, deadline_ns=deadline_ns)
    r["sub_algo"] = "bfs"
    return r

# -------------------------
# Pac-Man policies
# -------------------------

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

        pellet_set = pellets if pellets is not None else set()
        scored = []
        for nb in nbs:
            immediate = 0 if nb in pellet_set else 1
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
    "random": PacmanRandomAgent,
    "pellet": PacmanPelletSeekingAgent,
    "evasive": PacmanEvasiveAgent,
    "hybrid": PacmanHybridAgent,
}


# -------------------------
# Ghost agent (core)
# -------------------------

TelemetryHook = Callable[[Dict[str, Any]], None]


@dataclass
class GhostAgent:
    """
    Important semantics (paper-aligned):
      - decision_time_ms in the returned dict is ALWAYS returned-action selection time (tReturn).
      - attempted_decision_time_ms in the returned dict is attempted planning time (tAttempt).
      - For post-hoc fallback: attempted may exceed the threshold; returned action is greedy.
      - decision_time_ms_full = attempted + returned (when fallback), else = attempted.
    """
    algo: str
    pos: Cell
    rng: random.Random
    replan_interval: int = 1
    adaptive_replan: bool = False
    decision_budget_ms: Optional[float] = None
    near_dist: int = 4
    far_dist: int = 12

    # Optional hook for per-decision telemetry logging (CSV, etc.). If None, no side effects.
    telemetry_hook: Optional[TelemetryHook] = None

    _counter: int = 0
    _next_cell: Optional[Cell] = None

    stats: Dict[str, float] = field(default_factory=lambda: {
        "decision_calls": 0,
        # Backward-compatible: returned-action time total (tReturn sum)
        "decision_time_ms_total": 0.0,
        # New: attempted planning time total (tAttempt sum)
        "decision_time_ms_total_attempted": 0.0,
        # New: full cost = attempted + returned when fallback; attempted otherwise
        "decision_time_ms_total_full": 0.0,
        # Returned expansions/path_len totals (backward-compatible)
        "expansions_total": 0.0,
        "path_len_total": 0.0,
        # Full expansions/path_len totals (attempt + returned when fallback; attempt otherwise)
        "expansions_total_full": 0.0,
        "path_len_total_full": 0.0,
        "moves": 0,
        "adaptive_fallbacks": 0,
        "subalgo_bfs": 0,
        "subalgo_astar": 0,
        "subalgo_greedy": 0,
        "subalgo_random": 0,
        "replans": 0,
    })

    def _base_algo_decide(self, grid, pac_pos: Cell) -> Dict[str, Any]:
        """
        Returns a dict that includes:
          - next_cell
          - expansions, path_len
          - decision_time_ms  (cost of the routine itself)
          - sub_algo          (sub-policy label)
        """
        if self.algo == "random":
            r = random_first_step(grid, self.pos, pac_pos, self.rng)
            r["sub_algo"] = "random"
            return r

        if self.algo == "greedy":
            r = greedy_first_step(grid, self.pos, pac_pos)
            r["sub_algo"] = "greedy"
            return r

        if self.algo == "bfs":
            r = bfs_first_step(grid, self.pos, pac_pos)
            r["sub_algo"] = "bfs"
            return r

        if self.algo == "astar":
            r = astar_first_step(grid, self.pos, pac_pos)
            r["sub_algo"] = "astar"
            return r

        if self.algo == "hybrid":
            return hybrid_first_step(
                grid, self.pos, pac_pos, self.rng,
                near_dist=self.near_dist, far_dist=self.far_dist
            )
            
        if self.algo == "adaptive_hybrid_interrupting":
            t0 = time.perf_counter_ns()

            # No budget provided -> behave like standard hybrid (but still report attempted/returned explicitly)
            if self.decision_budget_ms is None:
                r = hybrid_first_step(
                    grid, self.pos, pac_pos, self.rng,
                    near_dist=self.near_dist, far_dist=self.far_dist
                )
                dt_total = (time.perf_counter_ns() - t0) / 1e6
                r["attempted_sub_algo"] = r.get("sub_algo", "hybrid")
                r["attempted_decision_time_ms"] = float(r.get("decision_time_ms", 0.0))
                r["returned_decision_time_ms"] = float(r.get("decision_time_ms", 0.0))
                r["decision_time_ms"] = dt_total
                r["decision_time_ms_full"] = float(r.get("decision_time_ms", 0.0))
                r["fallback_triggered"] = 0
                return r

            # Hard interrupting cap (cooperative time checks inside BFS/A*)
            deadline = t0 + int(float(self.decision_budget_ms) * 1e6)

            attempt = hybrid_first_step_interrupting(
                grid, self.pos, pac_pos, self.rng,
                deadline_ns=deadline,
                near_dist=self.near_dist,
                far_dist=self.far_dist,
            )

            timed_out = int(attempt.get("timed_out", 0))
            attempted_sub = attempt.get("sub_algo", "hybrid")
            attempted_time = float(attempt.get("decision_time_ms", 0.0))

            if timed_out:
                # If search timed out, immediately return greedy.
                fb = greedy_first_step(grid, self.pos, pac_pos)
                fb["sub_algo"] = "greedy"
                dt_total = (time.perf_counter_ns() - t0) / 1e6

                fb["adaptive_note"] = "interrupting_timeout_fallback"
                fb["fallback_triggered"] = 1

                fb["attempted_sub_algo"] = attempted_sub
                fb["attempted_decision_time_ms"] = attempted_time

                # In interrupting semantics: returned time is total end-to-end selection latency.
                fb["returned_decision_time_ms"] = dt_total
                fb["decision_time_ms"] = dt_total
                fb["decision_time_ms_full"] = dt_total

                fb["attempted_expansions"] = float(attempt.get("expansions", 0.0))
                fb["attempted_path_len"] = float(attempt.get("path_len", 0.0))
                fb["expansions_full"] = float(fb.get("expansions", 0.0)) + fb["attempted_expansions"]
                fb["path_len_full"] = float(fb.get("path_len", 0.0)) + fb["attempted_path_len"]
                return fb

            # Completed within budget
            dt_total = (time.perf_counter_ns() - t0) / 1e6
            attempt["adaptive_note"] = "interrupting_within_budget"
            attempt["fallback_triggered"] = 0
            attempt["attempted_sub_algo"] = attempted_sub
            attempt["attempted_decision_time_ms"] = dt_total
            attempt["returned_decision_time_ms"] = dt_total
            attempt["decision_time_ms"] = dt_total
            attempt["decision_time_ms_full"] = dt_total
            return attempt

        if self.algo == "adaptive_hybrid":
            # Attempt: hybrid decision (tAttempt).
            attempt = hybrid_first_step(
                grid, self.pos, pac_pos, self.rng,
                near_dist=self.near_dist, far_dist=self.far_dist
            )
            attempted_time = float(attempt.get("decision_time_ms", 0.0))
            attempted_sub = str(attempt.get("sub_algo", "hybrid"))

            # Default (no fallback): returned == attempted.
            if self.decision_budget_ms is None or attempted_time <= float(self.decision_budget_ms):
                attempt["attempted_sub_algo"] = attempted_sub
                attempt["attempted_decision_time_ms"] = attempted_time
                attempt["returned_decision_time_ms"] = attempted_time
                attempt["decision_time_ms_full"] = attempted_time  # no extra fallback cost
                attempt["fallback_triggered"] = 0
                return attempt

            # Post-hoc fallback: returned action becomes greedy.
            self.stats["adaptive_fallbacks"] += 1
            fallback = greedy_first_step(grid, self.pos, pac_pos)
            fallback["sub_algo"] = "greedy"
            returned_time = float(fallback.get("decision_time_ms", 0.0))

            # Preserve V3 semantics: decision_time_ms is returned-action time (tReturn).
            fallback["attempted_sub_algo"] = attempted_sub
            fallback["attempted_decision_time_ms"] = attempted_time
            fallback["returned_decision_time_ms"] = returned_time
            fallback["adaptive_note"] = "fallback_budget"
            fallback["fallback_triggered"] = 1

            # Attach attempted search metadata for transparency (attempt + fallback).
            fallback["attempted_expansions"] = float(attempt.get("expansions", 0.0))
            fallback["attempted_path_len"] = float(attempt.get("path_len", 0.0))

            fallback["decision_time_ms_full"] = attempted_time + returned_time
            fallback["expansions_full"] = float(fallback.get("expansions", 0.0)) + fallback["attempted_expansions"]
            fallback["path_len_full"] = float(fallback.get("path_len", 0.0)) + fallback["attempted_path_len"]
            return fallback

        raise ValueError(f"Unknown algo: {self.algo}")

    def _decide(self, grid, pac_pos: Cell) -> Dict[str, Any]:
        result = self._base_algo_decide(grid, pac_pos)

        # Extract attempted/returned times in a uniform manner.
        # For non-budgeted algorithms: attempted == returned == decision_time_ms.
        returned_time = float(result.get("decision_time_ms", 0.0))
        attempted_time = float(result.get("attempted_decision_time_ms", returned_time))
        full_time = float(result.get("decision_time_ms_full", attempted_time))

        returned_exp = float(result.get("expansions", 0.0))
        returned_pl = float(result.get("path_len", 0.0))
        full_exp = float(result.get("expansions_full", returned_exp))
        full_pl = float(result.get("path_len_full", returned_pl))

        # Update counters
        self.stats["decision_calls"] += 1
        self.stats["decision_time_ms_total"] += returned_time               # tReturn sum (paper main tables)
        self.stats["decision_time_ms_total_attempted"] += attempted_time    # tAttempt sum (transparency)
        self.stats["decision_time_ms_total_full"] += full_time              # attempt + fallback if any

        self.stats["expansions_total"] += returned_exp
        self.stats["path_len_total"] += returned_pl
        self.stats["expansions_total_full"] += full_exp
        self.stats["path_len_total_full"] += full_pl

        sub = str(result.get("sub_algo", self.algo)).lower()
        key = f"subalgo_{sub}"
        if key in self.stats:
            self.stats[key] += 1

        self._next_cell = result.get("next_cell", self.pos)

        # Optional per-decision telemetry hook (safe/no-op when None)
        if self.telemetry_hook is not None:
            payload = {
                "algo": self.algo,
                "sub_algo": sub,
                "budget_ms": float(self.decision_budget_ms) if self.decision_budget_ms is not None else None,
                "fallback_triggered": int(result.get("fallback_triggered", 0)),
                "attempted_decision_time_ms": attempted_time,
                "returned_decision_time_ms": returned_time,
                "decision_time_ms_full": full_time,
                "attempted_sub_algo": result.get("attempted_sub_algo", sub),
                "returned_sub_algo": sub,
                "pos": self.pos,
                "pac_pos": pac_pos,
            }
            try:
                self.telemetry_hook(payload)
            except Exception:
                # Hook errors must not break benchmark execution.
                pass

        return result

    def _effective_replan_interval(self, pac_pos: Cell) -> int:
        if not self.adaptive_replan:
            return max(1, self.replan_interval)

        d = manhattan(self.pos, pac_pos)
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
            self.stats["replans"] += 1

        if self._next_cell is not None and not grid.is_blocked(*self._next_cell):
            self.pos = self._next_cell

        self.stats["moves"] += 1
        return self.pos