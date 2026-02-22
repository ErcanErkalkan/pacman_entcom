import pygame
from .map_loader import load_map_from_txt

class Maze:
    def __init__(self, settings, map_txt_path=None):
        self.tile = settings.TILE
        self.walls = set()
        self.pellets = set()
        self.width = 28
        self.height = 31
        self.start_pos = pygame.Vector2(14*self.tile, 23*self.tile)
        self.ghost_house = pygame.Vector2(14*self.tile, 14*self.tile)

        if map_txt_path:
            lines, w, h = load_map_from_txt(map_txt_path)
            self.width, self.height = w, h
            # populate from 0/1 map: 1 = wall, 0 = pellet open
            for y, row in enumerate(lines):
                for x, ch in enumerate(row):
                    if ch == '1':
                        self.walls.add((x,y))
                    elif ch == '0':
                        self.pellets.add((x,y))
            # derive default positions: first open cell near center
            cx, cy = w//2, h//2
            # find nearest open tile to center for pacman
            best = None
            bestd = 1e9
            for (x,y) in list(self.pellets):
                d = (x-cx)**2 + (y-cy)**2
                if d < bestd:
                    bestd = d
                    best = (x,y)
            if best:
                self.start_pos = pygame.Vector2((best[0]+0.5)*self.tile, (best[1]+0.5)*self.tile)
            # ghost house: nearest open tile above center
            gh = None
            bestd = 1e9
            for (x,y) in list(self.pellets):
                d = (x-cx)**2 + (y-(cy-4))**2
                if d < bestd:
                    bestd = d
                    gh = (x,y)
            if gh:
                self.ghost_house = pygame.Vector2((gh[0]+0.5)*self.tile, (gh[1]+0.5)*self.tile)
        else:
            # fallback: simple rectangle
            for x in range(self.width):
                self.walls.add((x,0))
                self.walls.add((x,self.height-1))
            for y in range(self.height):
                self.walls.add((0,y))
                self.walls.add((self.width-1,y))
            for y in range(1,self.height-1):
                for x in range(1,self.width-1):
                    self.pellets.add((x,y))

    def is_blocked(self, x, y):
        return (x,y) in self.walls or x < 0 or y < 0 or x >= self.width or y >= self.height

    def eat_pellet_at(self, pos):
        x = int(pos.x // self.tile)
        y = int(pos.y // self.tile)
        if (x,y) in self.pellets:
            self.pellets.remove((x,y))
            return True
        return False

    def draw(self, surf):
        # draw walls
        for (x,y) in self.walls:
            r = pygame.Rect(x*self.tile, y*self.tile, self.tile, self.tile)
            pygame.draw.rect(surf, (33,33,255), r, border_radius=2)
        # draw pellets
        for (x,y) in self.pellets:
            cx, cy = x*self.tile + self.tile/2, y*self.tile + self.tile/2
            pygame.draw.circle(surf, (255,255,0), (int(cx), int(cy)), 2)
