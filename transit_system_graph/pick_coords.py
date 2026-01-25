import pygame
import sys

# -----------------------------
# PYGAME SETUP (same as yours)
# -----------------------------
pygame.init()

SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 700
MAP_AREA_WIDTH = 800
FPS = 60

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("TTC Coordinate Picker")

clock = pygame.time.Clock()

# -----------------------------
# LOAD + SCALE MAP
# -----------------------------
ttc_map = pygame.image.load("assets/blob ttc.png").convert_alpha()
ttc_map = pygame.transform.smoothscale(
    ttc_map,
    (MAP_AREA_WIDTH, SCREEN_HEIGHT)
)

font = pygame.font.SysFont(None, 22)

clicked_points = []

# -----------------------------
# MAIN LOOP
# -----------------------------
running = True
while running:
    clock.tick(FPS)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.MOUSEBUTTONDOWN:
            x, y = pygame.mouse.get_pos()

            # Only register clicks on the map area
            if x <= MAP_AREA_WIDTH:
                clicked_points.append((x, y))
                print(f"Clicked at: ({x}, {y})")

    # -----------------------------
    # DRAW
    # -----------------------------
    screen.fill((30, 30, 30))
    screen.blit(ttc_map, (0, 0))

    # Draw clicked points
    for i, (x, y) in enumerate(clicked_points):
        pygame.draw.circle(screen, (255, 50, 50), (x, y), 5)
        label = font.render(str((x, y)), True, (255, 255, 255))
        screen.blit(label, (x + 8, y - 8))

    # UI hint
    hint = font.render("Click on stations to get coordinates (see terminal)", True, (255, 255, 255))
    screen.blit(hint, (820, 20))

    pygame.display.flip()

pygame.quit()
sys.exit()
