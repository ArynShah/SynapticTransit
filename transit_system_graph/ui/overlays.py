"""Modern modal overlays for AI Strategy Insights and Daily Operations Report."""

import pygame
from ui.theme import (
    COL_ACCENT,
    COL_AI,
    COL_BAD,
    COL_BORDER,
    COL_BORDER_LIGHT,
    COL_CARD,
    COL_CARD_ALT,
    COL_GOOD,
    COL_OVERLAY_BG,
    COL_PANEL,
    COL_TEXT,
    COL_TEXT_DIM,
    COL_TEXT_MUTED,
    COL_WARN,
    draw_rounded_rect_aa,
    get_fonts,
)


def _draw_backdrop(screen: pygame.Surface) -> None:
    w, h = screen.get_size()
    ov = pygame.Surface((w, h), pygame.SRCALPHA)
    ov.fill(COL_OVERLAY_BG)
    screen.blit(ov, (0, 0))


def analytics_modal_rect(screen: pygame.Surface) -> pygame.Rect:
    w, h = screen.get_size()
    mw = min(880, max(620, w - 160))
    mh = min(580, max(420, h - 140))
    return pygame.Rect((w - mw) // 2, (h - mh) // 2, mw, mh)


def report_modal_rect(screen: pygame.Surface) -> pygame.Rect:
    w, h = screen.get_size()
    mw = min(640, max(460, w - 200))
    mh = min(380, max(280, h - 220))
    return pygame.Rect((w - mw) // 2, (h - mh) // 2, mw, mh)


def draw_analytics_overlay(screen: pygame.Surface, sim):
    fonts = get_fonts()
    _draw_backdrop(screen)
    modal = analytics_modal_rect(screen)
    draw_rounded_rect_aa(screen, COL_PANEL, modal, 14, border_color=COL_BORDER_LIGHT, border_w=1)

    # Header
    screen.blit(fonts.title.render("AI Strategy Insights", True, COL_TEXT), (modal.x + 28, modal.y + 22))
    sub = f"{sim.agent.name}  ·  {sim.network.name}  ·  ε = {sim.agent.epsilon:.3f}"
    screen.blit(fonts.ui.render(sub, True, COL_TEXT_DIM), (modal.x + 28, modal.y + 52))

    # Left column KPI cards
    col1_x = modal.x + 28
    col1_y = modal.y + 92
    col1_w = 220

    # Score card
    c1 = pygame.Rect(col1_x, col1_y, col1_w, 118)
    pygame.draw.rect(screen, COL_CARD, c1, border_radius=10)
    pygame.draw.rect(screen, COL_BORDER, c1, 1, border_radius=10)
    screen.blit(fonts.tiny.render("COMPOSITE SCORE", True, COL_AI), (c1.x + 16, c1.y + 14))
    score = sim.current_reward
    scol = COL_GOOD if score > 72 else (COL_WARN if score > 45 else COL_BAD)
    ss = fonts.huge.render(f"{int(round(score))}", True, scol)
    screen.blit(ss, (c1.x + 16, c1.y + 42))
    screen.blit(fonts.ui.render("/ 100", True, COL_TEXT_MUTED), (c1.x + 22 + ss.get_width(), c1.y + 62))

    # Breakdown card
    c2 = pygame.Rect(col1_x, col1_y + 134, col1_w, 175)
    pygame.draw.rect(screen, COL_CARD, c2, border_radius=10)
    pygame.draw.rect(screen, COL_BORDER, c2, 1, border_radius=10)
    screen.blit(fonts.tiny.render("REWARD COMPONENTS", True, COL_TEXT_MUTED), (c2.x + 16, c2.y + 14))

    rows_meta = [
        ("Satisfaction", f"{sim.avg_satisfaction:.1f}%", COL_GOOD),
        ("Cost Efficiency", f"{sim.cost_score:.1f} / 100", COL_WARN),
        ("Peak Load", f"{sim.peak_congestion * 100:.0f}%", COL_BAD if sim.peak_congestion > 1.0 else COL_ACCENT),
        ("Goal Weight", f"{sim.ai_balance:.2f} Sat", COL_AI),
    ]
    ry = c2.y + 44
    for label, val, col in rows_meta:
        screen.blit(fonts.small.render(label, True, COL_TEXT_DIM), (c2.x + 16, ry))
        vs = fonts.small_bold.render(val, True, col)
        screen.blit(vs, (c2.right - vs.get_width() - 16, ry))
        ry += 30

    # Right column strategy table
    col2_x = col1_x + col1_w + 22
    col2_w = modal.right - 28 - col2_x
    table_rect = pygame.Rect(col2_x, col1_y, col2_w, modal.bottom - 58 - col1_y)
    pygame.draw.rect(screen, COL_CARD_ALT, table_rect, border_radius=10)
    pygame.draw.rect(screen, COL_BORDER, table_rect, 1, border_radius=10)

    headers = ["PERIOD", "LINE", "OWN LOAD", "XFER LOAD", "BEST ACTION"]
    col_x = [
        table_rect.x + 16,
        table_rect.x + 132,
        table_rect.x + 206,
        table_rect.x + 298,
        table_rect.x + 392,
    ]
    for hx, text in zip(col_x, headers):
        if hx < table_rect.right - 40:
            screen.blit(fonts.tiny.render(text, True, COL_TEXT_MUTED), (hx, table_rect.y + 14))
    pygame.draw.line(screen, COL_BORDER, (table_rect.x + 10, table_rect.y + 36), (table_rect.right - 10, table_rect.y + 36))

    rows = sim.agent.get_strategy_rows(sim.network.line_order)
    if not rows:
        hint = fonts.ui.render("Enable AI and let it run to populate learned policy entries.", True, COL_TEXT_MUTED)
        screen.blit(hint, (table_rect.centerx - hint.get_width() // 2, table_rect.centery - 8))
    else:
        ry = table_rect.y + 46
        for period, lid, own_b, xfer_b, act_label in rows:
            if ry > table_rect.bottom - 26:
                break
            own_col = COL_BAD if own_b == "HIGH" else (COL_WARN if own_b == "MED" else COL_GOOD)
            xf_col = COL_BAD if xfer_b == "HIGH" else (COL_WARN if xfer_b == "MED" else COL_GOOD)
            act_col = COL_GOOD if "Add" in act_label else (COL_BAD if "Remove" in act_label else COL_TEXT_DIM)

            screen.blit(fonts.small.render(period, True, COL_TEXT), (col_x[0], ry))
            screen.blit(fonts.small_bold.render(lid, True, COL_ACCENT), (col_x[1], ry))
            screen.blit(fonts.small_bold.render(own_b, True, own_col), (col_x[2], ry))
            screen.blit(fonts.small_bold.render(xfer_b, True, xf_col), (col_x[3], ry))
            if col_x[4] < table_rect.right - 40:
                screen.blit(fonts.small_bold.render(act_label, True, act_col), (col_x[4], ry))
            ry += 26

    hint = fonts.small.render("Press ESC / SPACE or click outside to close", True, COL_TEXT_MUTED)
    screen.blit(hint, (modal.right - hint.get_width() - 28, modal.bottom - 36))


def draw_report_overlay(screen: pygame.Surface, sim):
    fonts = get_fonts()
    _draw_backdrop(screen)
    modal = report_modal_rect(screen)
    pygame.draw.rect(screen, COL_PANEL, modal, border_radius=14)
    pygame.draw.rect(screen, COL_ACCENT, modal, 1, border_radius=14)

    screen.blit(fonts.title.render("Daily Operations Report", True, COL_TEXT), (modal.x + 26, modal.y + 22))
    status = "Generating report…" if sim.reporter.is_loading else f"{sim.network.name}  ·  Day {sim.day}"
    screen.blit(fonts.ui.render(status, True, COL_TEXT_DIM), (modal.x + 26, modal.y + 52))

    body_rect = pygame.Rect(modal.x + 26, modal.y + 88, modal.w - 52, modal.h - 148)
    pygame.draw.rect(screen, COL_CARD_ALT, body_rect, border_radius=10)
    pygame.draw.rect(screen, COL_BORDER, body_rect, 1, border_radius=10)

    # Word wrap
    text = sim.reporter.last_report
    words = text.split(" ")
    lines = []
    cur = ""
    max_w = body_rect.w - 32
    for w in words:
        test = (cur + " " + w).strip()
        if fonts.ui.size(test)[0] <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)

    ly = body_rect.y + 18
    for line in lines:
        if ly > body_rect.bottom - 24:
            break
        screen.blit(fonts.ui.render(line, True, COL_TEXT), (body_rect.x + 16, ly))
        ly += 24

    hint = fonts.small.render("Press ESC / SPACE or click outside to close", True, COL_TEXT_MUTED)
    screen.blit(hint, (modal.right - hint.get_width() - 26, modal.bottom - 36))
