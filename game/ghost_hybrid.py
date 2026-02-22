from __future__ import annotations

from .ghost_tile_ai import GhostTileAI
from .pathfinding_utils import hybrid_first_step, tile_of


class GhostHybrid(GhostTileAI):
    """Distance-aware hybrid ghost: greedy near, A* mid-range, BFS far."""

    def decide_next_tile(self, maze, pac_pos):
        return hybrid_first_step(maze, self.grid(), tile_of(pac_pos, self.tile))
