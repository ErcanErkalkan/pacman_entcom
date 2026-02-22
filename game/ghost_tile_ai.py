from __future__ import annotations

import pygame
import random
from typing import Optional

from .pathfinding_utils import tile_of, center_of


class GhostTileAI:
    """Reusable tile-based ghost with periodic decision updates.

    Subclasses override ``decide_next_tile`` and return a dict containing at least
    ``next_cell``. The dict may also include timing / node-expansion metrics used in
    experiments. The gameplay path remains unchanged for the user but can now be
    configured with different pursuit strategies.
    """

    def __init__(self, start_pos, color=(255, 0, 0), speed=70, tile=16, recompute_interval=0.2, rng_seed: Optional[int]=None):
        self.tile = tile
        self.pos = pygame.Vector2(start_pos)
        self.color = color
        self.speed = speed
        self.recompute_interval = recompute_interval
        self.timer = 0.0
        self.last_decision = {
            'algorithm': self.__class__.__name__.lower(),
            'decision_time_ms': 0.0,
            'expansions': 0,
            'path_len': 0,
            'next_cell': self.grid(),
        }
        self.rng = random.Random(rng_seed)

    def grid(self):
        return tile_of(self.pos, self.tile)

    def respawn(self, pos):
        self.pos = pygame.Vector2(pos)
        self.timer = 0.0

    def decide_next_tile(self, maze, pac_pos):
        return {'next_cell': self.grid()}

    def _move_towards_cell(self, dt, cell):
        target_px = pygame.Vector2(*center_of(cell, self.tile))
        direction = target_px - self.pos
        if direction.length_squared() == 0:
            return
        if direction.length_squared() > 0:
            direction = direction.normalize()
        step = direction * self.speed * dt
        # Avoid overshooting tile center on very large dt
        if step.length() >= (target_px - self.pos).length():
            self.pos = target_px
        else:
            self.pos += step

    def update(self, dt, maze, pac_pos):
        self.timer += dt
        if self.timer >= self.recompute_interval:
            self.last_decision = self.decide_next_tile(maze, pac_pos) or {'next_cell': self.grid()}
            self.timer = 0.0
        next_cell = self.last_decision.get('next_cell', self.grid())
        if next_cell != self.grid():
            self._move_towards_cell(dt, next_cell)

    def draw(self, surf):
        r = pygame.Rect(0, 0, self.tile, self.tile)
        r.center = (int(self.pos.x), int(self.pos.y))
        pygame.draw.rect(surf, self.color, r, border_radius=6)
        pygame.draw.circle(surf, (255, 255, 255), (r.centerx - 3, r.centery - 3), 2)
        pygame.draw.circle(surf, (255, 255, 255), (r.centerx + 3, r.centery - 3), 2)
