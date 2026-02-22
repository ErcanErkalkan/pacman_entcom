import os
import pygame
from .maze import Maze
from .pacman import Pacman
from .ghost_bfs import GhostBFS
from .ghost_greedy import GhostGreedy
from .ghost_random import GhostRandom
from .ghost_astar import GhostAStar
from .ghost_hybrid import GhostHybrid
from .ghost_adaptive import GhostAdaptive


GHOST_ALGOS = {
    'bfs': GhostBFS,
    'greedy': GhostGreedy,
    'random': GhostRandom,
    'astar': GhostAStar,
    'hybrid': GhostHybrid,
    'adaptive': GhostAdaptive,
}


class Level:
    def __init__(self, settings):
        map_txt = os.path.join(os.path.dirname(__file__), '..', 'assets', 'map.txt')
        map_txt = os.path.normpath(map_txt)
        self.settings = settings
        self.maze = Maze(settings, map_txt_path=map_txt if os.path.exists(map_txt) else None)
        self.pacman = Pacman(self.maze.start_pos, speed=90, tile=settings.TILE)

        ghost_algo = os.environ.get('PACMAN_GHOST_ALGO', 'bfs').strip().lower()
        ghost_cls = GHOST_ALGOS.get(ghost_algo, GhostBFS)
        try:
            recompute_interval = float(os.environ.get('PACMAN_GHOST_REPLAN_S', '0.20'))
        except ValueError:
            recompute_interval = 0.20

        colors = [(255,0,0), (0,255,255), (255,184,255), (255,184,82)]
        self.ghosts = [
            ghost_cls(self.maze.ghost_house, color=c, tile=settings.TILE, recompute_interval=recompute_interval, rng_seed=i)
            for i, c in enumerate(colors)
        ]
        self.ghost_algo_name = ghost_algo if ghost_algo in GHOST_ALGOS else 'bfs'
        self.score = 0
        self.lives = 3
        self.captures = 0
        self.font = None
        self.debug_font = None

    def update(self, dt, keys):
        if self.font is None:
            self.font = pygame.font.SysFont(None, 24)
            self.debug_font = pygame.font.SysFont(None, 18)

        self.pacman.handle_input(keys)
        self.pacman.update(dt, self.maze)
        if self.maze.eat_pellet_at(self.pacman.pos):
            self.score += 10

        for g in self.ghosts:
            g.update(dt, self.maze, self.pacman.pos)

        for g in self.ghosts:
            if pygame.Vector2(g.pos).distance_to(self.pacman.pos) < 8:
                self.captures += 1
                self.lives = max(0, self.lives - 1)
                self.pacman.respawn(self.maze.start_pos)
                for gg in self.ghosts:
                    gg.respawn(self.maze.ghost_house)
                break

    def draw(self, surf):
        self.maze.draw(surf)
        self.pacman.draw(surf)
        for g in self.ghosts:
            g.draw(surf)

        hud = self.font.render(
            f'Score: {self.score}  Lives: {self.lives}  GhostAI: {self.ghost_algo_name.upper()}',
            True,
            (255,255,255),
        )
        surf.blit(hud, (8, 8))

        if self.ghosts and self.debug_font:
            d = self.ghosts[0].last_decision
            dbg = self.debug_font.render(
                f"d_ms={d.get('decision_time_ms',0.0):.3f} exp={d.get('expansions',0)} path={d.get('path_len',0)}",
                True,
                (210, 210, 210),
            )
            surf.blit(dbg, (8, 30))
