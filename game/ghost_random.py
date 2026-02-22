from __future__ import annotations

from .ghost_tile_ai import GhostTileAI
from .pathfinding_utils import valid_neighbors


class GhostRandom(GhostTileAI):
    def decide_next_tile(self, maze, pac_pos):
        cur = self.grid()
        nbs = valid_neighbors(maze, cur)
        if not nbs:
            return {'next_cell': cur, 'algorithm': 'random', 'expansions': 0, 'path_len': 0, 'decision_time_ms': 0.0}
        nxt = self.rng.choice(nbs)
        return {'next_cell': nxt, 'algorithm': 'random', 'expansions': len(nbs), 'path_len': 0, 'decision_time_ms': 0.0}
