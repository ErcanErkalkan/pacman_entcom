from __future__ import annotations

from .ghost_tile_ai import GhostTileAI
from .pathfinding_utils import bfs_first_step, tile_of


class GhostBFS(GhostTileAI):
    """BFS-based ghost pursuit strategy (periodic replanning)."""

    def decide_next_tile(self, maze, pac_pos):
        return bfs_first_step(maze, self.grid(), tile_of(pac_pos, self.tile))
