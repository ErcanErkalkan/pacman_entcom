from __future__ import annotations

from .ghost_tile_ai import GhostTileAI
from .pathfinding_utils import greedy_first_step, tile_of


class GhostGreedy(GhostTileAI):
    def decide_next_tile(self, maze, pac_pos):
        return greedy_first_step(maze, self.grid(), tile_of(pac_pos, self.tile))
