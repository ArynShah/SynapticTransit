"""Anti-aliased area sparklines and line charts for the telemetry panel."""

import pygame
from ui.theme import (
    COL_BORDER,
    COL_CARD_ALT,
    COL_TEXT,
    COL_TEXT_MUTED,
    draw_circle_aa,
    draw_rounded_rect_aa,
    get_fonts,
)


def draw_area_chart(
    surf: pygame.Surface,
    rect: pygame.Rect,
    data,
    color,
    title: str,
    value_fmt: str = "{:.0f}",
    fixed_min=None,
    fixed_max=None,
):
    """Draw a sleek dark-mode area chart with gridlines, live badge, and smooth fill."""
    fonts = get_fonts()
    draw_rounded_rect_aa(surf, COL_CARD_ALT, rect, 10, border_color=COL_BORDER, border_w=1)

    # Header row
    lbl = fonts.small_bold.render(title.upper(), True, COL_TEXT_MUTED)
    surf.blit(lbl, (rect.x + 12, rect.y + 8))

    if len(data) > 0:
        val_txt = value_fmt.format(data[-1])
        val_surf = fonts.small_bold.render(val_txt, True, color)
        surf.blit(val_surf, (rect.right - val_surf.get_width() - 12, rect.y + 8))

    plot_x = rect.x + 12
    plot_y = rect.y + 30
    plot_w = rect.w - 24
    plot_h = rect.h - 42
    if plot_w < 10 or plot_h < 10:
        return

    # Subtle neutral horizontal gridlines
    for frac in (0.0, 0.5, 1.0):
        gy = int(plot_y + plot_h * frac)
        pygame.draw.line(surf, (32, 32, 36), (plot_x, gy), (plot_x + plot_w, gy), 1)

    if len(data) < 2:
        hint = fonts.small.render("Collecting telemetry…", True, COL_TEXT_MUTED)
        surf.blit(hint, (plot_x + plot_w // 2 - hint.get_width() // 2, plot_y + plot_h // 2 - 6))
        return

    min_v = min(data) if fixed_min is None else fixed_min
    max_v = max(data) if fixed_max is None else fixed_max
    if max_v <= min_v:
        max_v = min_v + 1.0
    rng = max_v - min_v

    n = len(data)
    pts = []
    for i, val in enumerate(data):
        px = plot_x + (i / (n - 1)) * plot_w
        norm = max(0.0, min(1.0, (val - min_v) / rng))
        py = plot_y + plot_h - norm * plot_h
        pts.append((px, py))

    # Translucent area fill
    area_surf = pygame.Surface((plot_w + 2, plot_h + 2), pygame.SRCALPHA)
    local_pts = [(p[0] - plot_x + 1, p[1] - plot_y + 1) for p in pts]
    poly = [(local_pts[0][0], plot_h + 1)] + local_pts + [(local_pts[-1][0], plot_h + 1)]
    fill_color = (color[0], color[1], color[2], 42)
    pygame.draw.polygon(area_surf, fill_color, poly)
    surf.blit(area_surf, (plot_x - 1, plot_y - 1))

    # Main anti-aliased line
    pygame.draw.aalines(surf, color, False, pts)
    # Crisp thicker stroke pass
    if len(pts) >= 2:
        pygame.draw.lines(surf, color, False, pts, 2)

    # Live terminal dot with soft ring
    end_x, end_y = int(pts[-1][0]), int(pts[-1][1])
    pygame.draw.circle(surf, (color[0], color[1], color[2], 80), (end_x, end_y), 6)
    pygame.draw.circle(surf, COL_TEXT, (end_x, end_y), 3)

    # Tiny min/max markers
    max_lbl = fonts.tiny.render(value_fmt.format(max_v), True, (82, 96, 118))
    min_lbl = fonts.tiny.render(value_fmt.format(min_v), True, (82, 96, 118))
    surf.blit(max_lbl, (plot_x, plot_y - 1))
    surf.blit(min_lbl, (plot_x, plot_y + plot_h - 11))
