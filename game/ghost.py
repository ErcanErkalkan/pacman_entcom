import pygame, random, math

class Ghost:
    def __init__(self, start_pos, color=(255,0,0), speed=70, tile=16):
        self.tile = tile
        self.pos = pygame.Vector2(start_pos)
        self.dir = pygame.Vector2(1,0)
        self.speed = speed
        self.color = color
        self.timer = 0.0
        self.is_frightened = False
        self.fright_time = 0.0

    def choose_dir(self, maze, target=None):
        # very simple heuristic: pick a random open direction, prefer towards target
        dirs = [pygame.Vector2(1,0), pygame.Vector2(-1,0), pygame.Vector2(0,1), pygame.Vector2(0,-1)]
        valid = []
        for d in dirs:
            nxt = self.pos + d * self.tile * 0.5
            x = int(nxt.x // self.tile)
            y = int(nxt.y // self.tile)
            if not maze.is_blocked(x,y):
                valid.append(d)
        if not valid:
            return self.dir
        if target is not None and not self.is_frightened:
            # choose dir minimizing distance to target
            best = min(valid, key=lambda d: (self.pos + d*10).distance_to(target))
            return best
        return random.choice(valid)

    def frighten(self, duration=6.0):
        self.is_frightened = True
        self.fright_time = duration

    def respawn(self, pos):
        self.pos = pygame.Vector2(pos)
        self.is_frightened = False
        self.fright_time = 0.0

    def update(self, dt, maze, pac_pos):
        self.timer += dt
        if self.is_frightened:
            self.fright_time -= dt
            if self.fright_time <= 0:
                self.is_frightened = False
        # change direction occasionally
        if self.timer > 0.35:
            self.dir = self.choose_dir(maze, pac_pos)
            self.timer = 0.0
        # move
        step = self.dir * self.speed * dt * (0.6 if self.is_frightened else 1.0)
        nxt = self.pos + step
        x = int(nxt.x // self.tile)
        y = int(nxt.y // self.tile)
        if not maze.is_blocked(x,y):
            self.pos = nxt

    def draw(self, surf):
        # body
        r = pygame.Rect(0,0,self.tile,self.tile)
        r.center = (int(self.pos.x), int(self.pos.y))
        pygame.draw.rect(surf, self.color if not self.is_frightened else (0,0,255), r, border_radius=6)
        # eyes
        eye_off = 3
        pygame.draw.circle(surf, (255,255,255), (r.centerx-eye_off, r.centery-3), 2)
        pygame.draw.circle(surf, (255,255,255), (r.centerx+eye_off, r.centery-3), 2)
