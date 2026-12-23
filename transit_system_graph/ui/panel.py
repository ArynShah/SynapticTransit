"""Right-side telemetry panel housing Dashboard, AI Agent, and Settings tabs."""

import pygame

from render.charts import draw_area_chart
from ui.theme import (
    COL_ACCENT,
    COL_AI,
    COL_BAD,
    COL_BORDER,
    COL_CARD,
    COL_CARD_ALT,
    COL_GOOD,
    COL_PANEL,
    COL_TEXT,
    COL_TEXT_DIM,
    COL_TEXT_MUTED,
    COL_WARN,
    congestion_color,
    draw_circle_aa,
    draw_rounded_rect_aa,
    get_fonts,
)


def _format_time(decimal_hours: float) -> str:
    total_mins = int(decimal_hours * 60) % 1440
    h = total_mins // 60
    m = total_mins % 60
    period = "PM" if h >= 12 else "AM"
    dh = h % 12 or 12
    return f"{dh:02d}:{m:02d} {period}"


def _draw_kpi_card(surf: pygame.Surface, rect: pygame.Rect, label: str, value: str, color, sub: str = ""):
    fonts = get_fonts()
    draw_rounded_rect_aa(surf, COL_CARD, rect, 10, border_color=COL_BORDER, border_w=1)
    surf.blit(fonts.tiny.render(label.upper(), True, COL_TEXT_MUTED), (rect.x + 12, rect.y + 10))
    surf.blit(fonts.kpi.render(value, True, color), (rect.x + 12, rect.y + 28))
    if sub:
        surf.blit(fonts.tiny.render(sub, True, COL_TEXT_DIM), (rect.x + 12, rect.bottom - 18))


def draw_panel_header(surf: pygame.Surface, panel_rect: pygame.Rect, sim, tab_control):
    fonts = get_fonts()
    pygame.draw.rect(surf, COL_PANEL, panel_rect)
    pygame.draw.line(surf, COL_BORDER, (panel_rect.x, panel_rect.y), (panel_rect.x, panel_rect.bottom), 1)

    lx = panel_rect.x + 20
    # Brand title
    surf.blit(fonts.title.render("SynapticTransit", True, COL_TEXT), (lx, 18))
    badge_x = lx + fonts.title.size("SynapticTransit")[0] + 10
    draw_rounded_rect_aa(surf, (32, 32, 36), (badge_x, 22, 46, 20), 5, border_color=COL_BORDER, border_w=1)
    surf.blit(fonts.tiny.render("LAB", True, COL_TEXT_DIM), (badge_x + 12, 26))

    # Time + Traffic mode pill row
    mult, mode = sim.get_demand_profile()
    time_txt = f"{_format_time(sim.time)}  ·  Day {sim.day}"
    surf.blit(fonts.ui.render(time_txt, True, COL_TEXT_DIM), (lx, 50))

    mode_col = COL_BAD if mode == "OUTBOUND" else (COL_WARN if mode == "INBOUND" else (COL_ACCENT if mode == "MIXED" else COL_GOOD))
    pill_w = fonts.tiny.size(mode)[0] + 16
    pill_rect = pygame.Rect(panel_rect.right - 20 - pill_w, 48, pill_w, 20)
    draw_rounded_rect_aa(surf, (24, 24, 27), pill_rect, 10, border_color=mode_col, border_w=1)
    ms = fonts.tiny.render(mode, True, mode_col)
    surf.blit(ms, (pill_rect.centerx - ms.get_width() // 2, pill_rect.centery - ms.get_height() // 2))

    # Segmented tab control
    tab_control.rect = pygame.Rect(lx, 84, panel_rect.w - 40, 34)
    tab_control.draw(surf)


def draw_dashboard_tab(surf: pygame.Surface, area: pygame.Rect, sim, scroll_y: int) -> int:
    fonts = get_fonts()
    lx = area.x + 20
    w = area.w - 40
    y = area.y + 12 - scroll_y

    # 2x2 KPI strip
    gap = 10
    cw = (w - gap) // 2
    ch = 78
    sat_col = COL_GOOD if sim.avg_satisfaction > 72 else (COL_WARN if sim.avg_satisfaction > 45 else COL_BAD)
    _draw_kpi_card(
        surf,
        pygame.Rect(lx, y, cw, ch),
        "Satisfaction",
        f"{sim.avg_satisfaction:.1f}%",
        sat_col,
        f"Peak Load {int(sim.peak_congestion * 100)}%",
    )
    _draw_kpi_card(
        surf,
        pygame.Rect(lx + cw + gap, y, cw, ch),
        "Operating Cost",
        f"{sim.network.currency}{int(sim.current_op_cost):,}",
        COL_WARN,
        "per simulated hour",
    )
    y += ch + gap
    _draw_kpi_card(
        surf,
        pygame.Rect(lx, y, cw, ch),
        "Fare Revenue",
        f"{sim.network.currency}{int(sim.total_revenue):,}",
        COL_ACCENT,
        f"{sim.network.currency}{sim.network.ticket_price:.2f} / rider",
    )
    _draw_kpi_card(
        surf,
        pygame.Rect(lx + cw + gap, y, cw, ch),
        "Riders Served",
        f"{sim.passengers_served:,}",
        COL_TEXT,
        f"{len(sim.network.stations)} stations",
    )
    y += ch + 18

    # Area charts
    chart_h = 112
    draw_area_chart(
        surf,
        pygame.Rect(lx, y, w, chart_h),
        list(sim.satisfaction_history),
        COL_GOOD,
        "Customer Satisfaction",
        "{:.0f}%",
        fixed_min=0,
        fixed_max=100,
    )
    y += chart_h + 12
    draw_area_chart(
        surf,
        pygame.Rect(lx, y, w, chart_h),
        list(sim.cost_history),
        COL_WARN,
        "Operating Cost / Hr",
        f"{sim.network.currency}{{:.0f}}",
    )
    y += chart_h + 12
    draw_area_chart(
        surf,
        pygame.Rect(lx, y, w, chart_h),
        list(sim.congestion_history),
        COL_BAD,
        "Peak Congestion Ratio",
        "{:.0f}%",
        fixed_min=0,
    )
    y += chart_h + 18

    # Per-line live health card
    lines = sim.network.line_order
    card_h = 34 + len(lines) * 32
    lcard = pygame.Rect(lx, y, w, card_h)
    pygame.draw.rect(surf, COL_CARD, lcard, border_radius=10)
    pygame.draw.rect(surf, COL_BORDER, lcard, 1, border_radius=10)
    surf.blit(fonts.tiny.render("CORRIDOR HEALTH", True, COL_TEXT_MUTED), (lcard.x + 12, lcard.y + 10))
    ry = lcard.y + 30
    for lid in lines:
        spec = sim.network.lines[lid]
        m = sim.line_metrics.get(lid, {"ratio": 0.0, "avg_vehicles": 2.0})
        ratio = m["ratio"]
        rcol = congestion_color(ratio)

        # Color badge
        bw = max(24, fonts.tiny.size(spec.short)[0] + 10)
        pygame.draw.rect(surf, spec.color, (lcard.x + 12, ry + 1, bw, 16), border_radius=4)
        tc = (15, 20, 30) if sum(spec.color) > 420 else COL_TEXT
        ts = fonts.tiny.render(spec.short, True, tc)
        surf.blit(ts, (lcard.x + 12 + (bw - ts.get_width()) // 2, ry + 2))

        # Mini bar
        bar_x = lcard.x + 12 + bw + 10
        bar_w = max(40, w - (bar_x - lcard.x) - 82)
        pygame.draw.rect(surf, (35, 44, 62), (bar_x, ry + 6, bar_w, 6), border_radius=3)
        fw = int(min(1.0, ratio) * bar_w)
        if fw > 0:
            pygame.draw.rect(surf, rcol, (bar_x, ry + 6, fw, 6), border_radius=3)

        info_s = fonts.tiny.render(f"{int(ratio * 100)}% · {m['avg_vehicles']:.1f}x", True, COL_TEXT_DIM)
        surf.blit(info_s, (lcard.right - info_s.get_width() - 12, ry + 2))
        ry += 32

    y += card_h + 24
    return (y + scroll_y) - area.y


def draw_ai_tab(surf: pygame.Surface, area: pygame.Rect, sim, widgets: dict, scroll_y: int):
    fonts = get_fonts()
    lx = area.x + 20
    w = area.w - 40
    y = area.y + 12 - scroll_y

    # Status + backend card
    status_card = pygame.Rect(lx, y, w, 92)
    pygame.draw.rect(surf, COL_CARD, status_card, border_radius=10)
    pygame.draw.rect(surf, COL_BORDER, status_card, 1, border_radius=10)

    is_on = sim.ai_enabled
    dot_col = COL_GOOD if is_on else COL_TEXT_MUTED
    pygame.draw.circle(surf, dot_col, (status_card.x + 18, status_card.y + 22), 5)
    state_txt = "ONLINE" if is_on else "OFFLINE"
    surf.blit(fonts.small_bold.render(f"AI AGENT  ·  {state_txt}", True, dot_col), (status_card.x + 30, status_card.y + 14))
    eps_s = fonts.tiny.render(f"ε = {sim.agent.epsilon:.3f}", True, COL_AI)
    surf.blit(eps_s, (status_card.right - eps_s.get_width() - 14, status_card.y + 15))

    # Action toggle + backend switch buttons
    btn_w = (w - 34) // 2
    widgets["btn_ai_toggle"].rect = pygame.Rect(status_card.x + 12, area.y + (status_card.y + 42 - (area.y - scroll_y)), btn_w, 34)
    widgets["btn_ai_toggle"].draw(surf, scroll_y)

    widgets["btn_agent_backend"].rect = pygame.Rect(status_card.x + 22 + btn_w, area.y + (status_card.y + 42 - (area.y - scroll_y)), btn_w, 34)
    widgets["btn_agent_backend"].draw(surf, scroll_y)
    y += 104

    # Optimization Balance Slider Card
    bal_card = pygame.Rect(lx, y, w, 86)
    pygame.draw.rect(surf, COL_CARD, bal_card, border_radius=10)
    pygame.draw.rect(surf, COL_BORDER, bal_card, 1, border_radius=10)
    s_bal = widgets["slider_balance"]
    s_bal.rect = pygame.Rect(bal_card.x + 16, area.y + (bal_card.y + 42 - (area.y - scroll_y)), w - 32, 6)
    s_bal.draw(surf, scroll_y)
    y += 98

    # Reward Sparkline
    rew_h = 114
    draw_area_chart(
        surf,
        pygame.Rect(lx, y, w, rew_h),
        list(sim.reward_history),
        COL_AI,
        "Composite Reward Score",
        "{:.1f}",
        fixed_min=0,
        fixed_max=100,
    )
    y += rew_h + 12

    # Action log card
    log_h = 148
    log_card = pygame.Rect(lx, y, w, log_h)
    pygame.draw.rect(surf, COL_CARD_ALT, log_card, border_radius=10)
    pygame.draw.rect(surf, COL_BORDER, log_card, 1, border_radius=10)
    surf.blit(fonts.tiny.render("AGENT ACTION LOG", True, COL_ACCENT), (log_card.x + 12, log_card.y + 10))

    log_clip = pygame.Rect(log_card.x + 8, log_card.y + 28, log_card.w - 16, log_card.h - 36)
    old_clip = surf.get_clip()
    surf.set_clip(log_clip.clip(old_clip))
    entries = list(sim.action_log)
    if not entries:
        surf.blit(fonts.mono.render("No actions yet — enable AI.", True, COL_TEXT_MUTED), (log_clip.x + 4, log_clip.y + 6))
    else:
        line_h = 18
        bottom_y = log_clip.bottom - 2
        for i, entry in enumerate(reversed(entries)):
            ey = bottom_y - (i + 1) * line_h + sim.log_scroll
            if ey < log_clip.y - line_h or ey > log_clip.bottom:
                continue
            ecol = COL_GOOD if "ADD" in entry else (COL_BAD if "REM" in entry else COL_TEXT_DIM)
            surf.blit(fonts.mono.render(entry, True, ecol), (log_clip.x + 4, ey))
    surf.set_clip(old_clip)
    y += log_h + 12

    # Modal trigger buttons
    widgets["btn_analytics"].rect = pygame.Rect(lx, area.y + (y - (area.y - scroll_y)), btn_w + 5, 36)
    widgets["btn_analytics"].draw(surf, scroll_y)
    widgets["btn_report"].rect = pygame.Rect(lx + btn_w + 15, area.y + (y - (area.y - scroll_y)), btn_w + 5, 36)
    widgets["btn_report"].draw(surf, scroll_y)
    y += 54

    return (y + scroll_y) - area.y, log_card


def draw_settings_tab(surf: pygame.Surface, area: pygame.Rect, sim, widgets: dict, scroll_y: int) -> int:
    fonts = get_fonts()
    lx = area.x + 20
    w = area.w - 40
    y = area.y + 12 - scroll_y

    # Sliders card
    sliders = widgets["sliders"]
    sc_h = 26 + len(sliders) * 66
    scard = pygame.Rect(lx, y, w, sc_h)
    pygame.draw.rect(surf, COL_CARD, scard, border_radius=10)
    pygame.draw.rect(surf, COL_BORDER, scard, 1, border_radius=10)
    surf.blit(fonts.tiny.render("SIMULATION PARAMETERS", True, COL_TEXT_MUTED), (scard.x + 14, scard.y + 10))
    sy = scard.y + 46
    for s in sliders:
        s.rect = pygame.Rect(scard.x + 16, area.y + (sy - (area.y - scroll_y)), w - 32, 6)
        s.draw(surf, scroll_y)
        sy += 66
    y += sc_h + 14

    # Display toggles card
    toggles = widgets["toggles"]
    tc_h = 34 + len(toggles) * 38
    tcard = pygame.Rect(lx, y, w, tc_h)
    pygame.draw.rect(surf, COL_CARD, tcard, border_radius=10)
    pygame.draw.rect(surf, COL_BORDER, tcard, 1, border_radius=10)
    surf.blit(fonts.tiny.render("MAP & DISPLAY", True, COL_TEXT_MUTED), (tcard.x + 14, tcard.y + 10))
    ty = tcard.y + 34
    for t in toggles:
        t.pos = (tcard.x + 16, area.y + (ty - (area.y - scroll_y)))
        t.draw(surf, w - 32, scroll_y)
        ty += 38
    y += tc_h + 14

    # Action buttons
    btn_w = (w - 10) // 2
    widgets["btn_reset_view"].rect = pygame.Rect(lx, area.y + (y - (area.y - scroll_y)), btn_w, 36)
    widgets["btn_reset_view"].draw(surf, scroll_y)
    widgets["btn_reset_ai"].rect = pygame.Rect(lx + btn_w + 10, area.y + (y - (area.y - scroll_y)), btn_w, 36)
    widgets["btn_reset_ai"].draw(surf, scroll_y)
    y += 56

    surf.blit(fonts.tiny.render("Shortcuts: SPACE = Pause · R = Reset View · Drag/Scroll = Pan/Zoom", True, COL_TEXT_MUTED), (lx, y))
    y += 28
    return (y + scroll_y) - area.y
