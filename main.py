import os
import random
import pygame
from game.settings import Settings
from game.level import Level


def run():
    seed = os.environ.get('PACMAN_SEED')
    if seed is not None:
        try:
            random.seed(int(seed))
        except ValueError:
            random.seed(seed)

    pygame.init()
    settings = Settings()
    screen = pygame.display.set_mode((settings.WIDTH, settings.HEIGHT))
    pygame.display.set_caption('Pac-Man (Python Port) - Research Build')
    clock = pygame.time.Clock()

    level = Level(settings)
    running = True
    while running:
        dt = clock.tick(settings.FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        keys = pygame.key.get_pressed()
        level.update(dt, keys)
        screen.fill((0, 0, 0))
        level.draw(screen)
        pygame.display.flip()

    pygame.quit()


if __name__ == '__main__':
    run()
