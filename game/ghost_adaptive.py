from __future__ import annotations

from .ghost_hybrid import GhostHybrid
from .pathfinding_utils import tile_of, manhattan


class GhostAdaptive(GhostHybrid):
    """Budget-aware / distance-aware wrapper around hybrid ghost.

    Uses the same hybrid path decision but adapts recompute interval based on proximity
    to Pac-Man to better respect frame budget in gameplay.
    """

    def update(self, dt, maze, pac_pos):
        d = manhattan(self.grid(), tile_of(pac_pos, self.tile))
        base = max(0.05, float(self.recompute_interval))
        if d <= 3:
            self.recompute_interval = max(0.05, base * 0.5)
        elif d >= 10:
            self.recompute_interval = min(0.50, base * 1.5)
        else:
            self.recompute_interval = base
        return super().update(dt, maze, pac_pos)
