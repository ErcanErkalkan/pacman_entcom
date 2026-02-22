import pygame, math

DIRS = {
    pygame.K_LEFT:  (-1, 0),
    pygame.K_RIGHT: (1, 0),
    pygame.K_UP:    (0, -1),
    pygame.K_DOWN:  (0, 1),
}

class Pacman:
    def __init__(self, start_pos, speed=80, tile=16):
        self.tile = tile
        self.pos = pygame.Vector2(start_pos)
        self.dir = pygame.Vector2(0,0)
        self.next_dir = pygame.Vector2(0,0)
        self.speed = speed
        self.mouth = 0.0

    def handle_input(self, keys):
        for key, d in DIRS.items():
            if keys[key]:
                self.next_dir = pygame.Vector2(d)

    def can_move(self, maze, dirv):
        next_pos = self.pos + dirv * self.tile * 0.5
        x = int(next_pos.x // self.tile)
        y = int(next_pos.y // self.tile)
        return not maze.is_blocked(x,y)

    def update(self, dt, maze):
        # Apply direction change if possible
        if self.next_dir.length_squared() and self.can_move(maze, self.next_dir):
            self.dir = self.next_dir
        # Move if path clear
        step = self.dir * self.speed * dt
        if step.length_squared():
            nxt = self.pos + step
            x = int(nxt.x // self.tile)
            y = int(nxt.y // self.tile)
            if not maze.is_blocked(x,y):
                self.pos = nxt
        # screen wrap horizontally
        if self.pos.x < 0: self.pos.x = (maze.width*self.tile-1)
        if self.pos.x > maze.width*self.tile: self.pos.x = 0
        # mouth animation
        self.mouth += dt * 6

    def respawn(self, pos):
        self.pos = pygame.Vector2(pos)
        self.dir.update(0,0)
        self.next_dir.update(0,0)

    def draw(self, surf):
        angle = (math.sin(self.mouth) * 0.25 + 0.25) * math.pi
        facing = 0
        if self.dir.x < 0: facing = math.pi
        elif self.dir.x > 0: facing = 0
        elif self.dir.y < 0: facing = -math.pi/2
        elif self.dir.y > 0: facing = math.pi/2

        pygame.draw.circle(surf, (255,255,0), (int(self.pos.x), int(self.pos.y)), self.tile//2)
        # draw mouth as a triangle 'cut'
        p1 = (int(self.pos.x), int(self.pos.y))
        p2 = (int(self.pos.x + math.cos(facing+angle)*self.tile), int(self.pos.y + math.sin(facing+angle)*self.tile))
        p3 = (int(self.pos.x + math.cos(facing-angle)*self.tile), int(self.pos.y + math.sin(facing-angle)*self.tile))
        pygame.draw.polygon(surf, (0,0,0), [p1,p2,p3])
