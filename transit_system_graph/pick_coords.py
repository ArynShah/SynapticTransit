import pygame
import sys

pygame.init()

WIDTH, HEIGHT = 1200, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Click to get TTC coordinates")

ttc_map = pygame.image.load("assets/ttc_map.png").convert_alpha()
ttc_map = pygame.transform.scale(ttc_map, (WIDTH, HEIGHT))

font = pygame.font.SysFont(None, 24)

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.MOUSEBUTTONDOWN:
            x, y = event.pos
            print(f"Clicked at: ({x}, {y})")

    screen.blit(ttc_map, (0, 0))
    pygame.display.flip()

