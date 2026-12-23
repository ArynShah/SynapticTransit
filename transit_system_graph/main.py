"""SynapticTransit — Modern Multi-System Transit Optimization Simulator."""

import os
import sys
import pygame

# Ensure local package imports work regardless of working directory
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from config import APP_TITLE, FPS
from core.network import discover_systems, load_network
from core.simulation import TransitSim
from agents.q_learning import FactoredQLearningAgent
from agents.dqn import HAS_TORCH, PyTorchDQNAgent
from render.map_renderer import MapRenderer
from ui.theme import (
    COL_ACCENT,
    COL_AI,
    COL_BAD,
    COL_BG,
    COL_BORDER,
    COL_CONTROL,
    COL_CONTROL_HOVER,
    COL_GOOD,
    COL_HUD_BG,
    COL_TEXT,
    COL_TEXT_DIM,
    get_fonts,
)
from ui.widgets import Button, Dropdown, SegmentedControl, Slider, ToggleSwitch
from ui.panel import draw_ai_tab, draw_dashboard_tab, draw_panel_header, draw_settings_tab
from ui.overlays import (
    analytics_modal_rect,
    draw_analytics_overlay,
    draw_report_overlay,
    report_modal_rect,
)


def main():
    pygame.init()
    info = pygame.display.Info()
    win_w = max(1120, min(1680, int(info.current_w * 0.9)))
    win_h = max(720, min(1050, int(info.current_h * 0.88)))
    screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
    pygame.display.set_caption(APP_TITLE)
    clock = pygame.time.Clock()
    fonts = get_fonts()

    # Discover transit systems from data/systems/*.json
    systems = discover_systems()
    if not systems:
        raise RuntimeError("No transit system JSON files found in data/systems/")

    network = load_network(systems[0]["path"])

    # Agents (PyTorch DQN is live when torch is installed)
    q_agent = FactoredQLearningAgent()
    dqn_agent = PyTorchDQNAgent() if HAS_TORCH else None
    using_dqn = False

    sim = TransitSim(network, q_agent)
    map_renderer = MapRenderer(network)

    current_tab = 0
    ui_scroll_y = 0
    max_ui_scroll = 0
    show_analytics = False
    show_report = False
    log_card_rect = pygame.Rect(0, 0, 0, 0)

    # --- UI Widgets ---
    def set_tab(idx: int):
        nonlocal current_tab, ui_scroll_y
        current_tab = idx
        ui_scroll_y = 0

    tab_control = SegmentedControl((0, 0, 300, 34), ["Dashboard", "AI Agent", "Settings"], 0, set_tab)

    def toggle_ai():
        sim.ai_enabled = not sim.ai_enabled
        btn_ai_toggle.text = "Disable AI" if sim.ai_enabled else "Enable AI"
        btn_ai_toggle.bg = (58, 22, 24) if sim.ai_enabled else (250, 250, 250)
        btn_ai_toggle.hover_bg = (78, 28, 32) if sim.ai_enabled else (224, 224, 228)
        btn_ai_toggle.fg = COL_TEXT if sim.ai_enabled else (12, 12, 14)
        btn_ai_toggle.border = COL_BAD if sim.ai_enabled else COL_TEXT

    btn_ai_toggle = Button(
        (0, 0, 140, 34),
        "Enable AI",
        toggle_ai,
        bg=(250, 250, 250),
        hover_bg=(224, 224, 228),
        fg=(12, 12, 14),
        border=COL_TEXT,
    )

    def switch_backend():
        nonlocal using_dqn
        if not HAS_TORCH or dqn_agent is None:
            return
        using_dqn = not using_dqn
        sim.set_agent(dqn_agent if using_dqn else q_agent)
        btn_agent_backend.text = "Model: DQN" if using_dqn else "Model: Q-Learn"
        btn_agent_backend.border = COL_AI if using_dqn else (63, 63, 70)

    btn_agent_backend = Button(
        (0, 0, 140, 34),
        "Model: Q-Learn",
        switch_backend,
        bg=COL_CONTROL,
        hover_bg=COL_CONTROL_HOVER,
        border=(63, 63, 70),
    )
    btn_agent_backend.enabled = HAS_TORCH

    def open_analytics():
        nonlocal show_analytics
        show_analytics = True

    def open_report():
        nonlocal show_report
        show_report = True

    btn_analytics = Button((0, 0, 140, 36), "Strategy Insights", open_analytics)
    btn_report = Button((0, 0, 140, 36), "Daily Report", open_report)

    slider_balance = Slider(
        0.0,
        1.0,
        sim.ai_balance,
        "Optimization Goal",
        is_int=False,
        accent=COL_AI,
        left_hint="Cost Focus (0.0)",
        right_hint="Satisfaction (1.0)",
    )
    slider_spawn = Slider(10, 180, sim.base_spawn_rate, "Passenger Volume", is_int=True, suffix="/10m")
    slider_speed = Slider(0.5, 5.0, sim.time_speed, "Time Scale", is_int=False, suffix="×")
    slider_cap = Slider(60, 350, sim.vehicle_capacity, "Train Capacity", is_int=True, suffix=" pax")

    toggle_trains = ToggleSwitch(0, 0, "Show Animated Trains", True, lambda v: setattr(map_renderer, "show_trains", v))
    toggle_labels = ToggleSwitch(0, 0, "Show Station Labels", False, lambda v: setattr(map_renderer, "show_labels", v))
    toggle_pause = ToggleSwitch(0, 0, "Pause Simulation", False, lambda v: setattr(sim, "paused", v))

    btn_reset_view = Button((0, 0, 120, 36), "Reset Map View", map_renderer.reset_view)

    def reset_ai():
        sim.agent.reset()
        sim.action_log.append(f"SYS: Reset {sim.agent.short_name} policy")

    btn_reset_ai = Button((0, 0, 120, 36), "Reset AI Model", reset_ai, bg=(66, 30, 36), hover_bg=(90, 40, 48), border=COL_BAD)

    # Floating map HUD controls
    def switch_system(idx: int):
        new_net = load_network(systems[idx]["path"])
        sim.switch_network(new_net)
        map_renderer.set_network(new_net)
        slider_spawn.val = float(new_net.base_spawn_rate)
        slider_cap.val = float(new_net.default_capacity)

    system_dropdown = Dropdown((16, 16, 200, 34), systems, 0, switch_system)

    def set_view_mode(idx: int):
        map_renderer.view_mode = idx

    view_seg = SegmentedControl((228, 16, 210, 34), ["Heatmap", "Lines", "Minimal"], 0, set_view_mode)

    def toggle_play_btn():
        sim.paused = not sim.paused
        toggle_pause.value = sim.paused
        btn_play_hud.text = "▶ Play" if sim.paused else "⏸ Pause"

    btn_play_hud = Button((450, 16, 82, 34), "⏸ Pause", toggle_play_btn, bg=COL_CONTROL, hover_bg=COL_CONTROL_HOVER)

    widgets = {
        "btn_ai_toggle": btn_ai_toggle,
        "btn_agent_backend": btn_agent_backend,
        "btn_analytics": btn_analytics,
        "btn_report": btn_report,
        "slider_balance": slider_balance,
        "sliders": [slider_spawn, slider_speed, slider_cap],
        "toggles": [toggle_trains, toggle_labels, toggle_pause],
        "btn_reset_view": btn_reset_view,
        "btn_reset_ai": btn_reset_ai,
    }

    running = True
    while running:
        dt = min(0.05, clock.tick(FPS) / 1000.0)
        win_w, win_h = screen.get_size()
        panel_w = max(350, min(420, int(win_w * 0.28)))
        map_rect = pygame.Rect(0, 0, win_w - panel_w, win_h)
        panel_rect = pygame.Rect(map_rect.right, 0, panel_w, win_h)
        content_rect = pygame.Rect(panel_rect.x, 130, panel_rect.w, win_h - 130)

        map_renderer.update_viewport(map_rect)
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE:
                screen = pygame.display.set_mode((max(960, event.w), max(640, event.h)), pygame.RESIZABLE)
            elif show_analytics:
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_ESCAPE):
                    show_analytics = False
                elif event.type == pygame.MOUSEBUTTONDOWN and not analytics_modal_rect(screen).collidepoint(event.pos):
                    show_analytics = False
            elif show_report:
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_ESCAPE):
                    show_report = False
                elif event.type == pygame.MOUSEBUTTONDOWN and not report_modal_rect(screen).collidepoint(event.pos):
                    show_report = False
            else:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    toggle_play_btn()
                    continue

                # Map HUD widgets take priority over map pan/zoom
                consumed = False
                if system_dropdown.handle_event(event):
                    consumed = True
                elif view_seg.handle_event(event):
                    consumed = True
                elif btn_play_hud.handle_event(event):
                    consumed = True

                # Panel scrolling & widgets
                if not consumed:
                    if event.type == pygame.MOUSEWHEEL and panel_rect.collidepoint(mouse_pos):
                        if current_tab == 1 and log_card_rect.collidepoint(mouse_pos):
                            sim.log_scroll += event.y * 18
                            max_log = max(0, len(sim.action_log) * 18 - 100)
                            sim.log_scroll = max(0, min(max_log, sim.log_scroll))
                        else:
                            ui_scroll_y -= event.y * 28
                            ui_scroll_y = max(0, min(max_ui_scroll, ui_scroll_y))
                        consumed = True

                if not consumed:
                    if tab_control.handle_event(event):
                        consumed = True

                if not consumed:
                    if current_tab == 1:
                        for w_obj in (btn_ai_toggle, btn_agent_backend, btn_analytics, btn_report, slider_balance):
                            if w_obj.handle_event(event, ui_scroll_y):
                                consumed = True
                    elif current_tab == 2:
                        for s in widgets["sliders"]:
                            if s.handle_event(event, ui_scroll_y):
                                consumed = True
                        for t in widgets["toggles"]:
                            if t.handle_event(event, ui_scroll_y):
                                consumed = True
                        if btn_reset_view.handle_event(event, ui_scroll_y) or btn_reset_ai.handle_event(event, ui_scroll_y):
                            consumed = True

                if not consumed:
                    map_renderer.handle_event(event)

        # Sync parameters to sim
        sim.base_spawn_rate = int(round(slider_spawn.val))
        sim.time_speed = float(slider_speed.val)
        sim.vehicle_capacity = int(round(slider_cap.val))
        sim.ai_balance = float(slider_balance.val)
        btn_play_hud.text = "▶ Play" if sim.paused else "⏸ Pause"

        if not show_analytics and not show_report:
            sim.step(dt)

        # --- Render ---
        screen.fill(COL_BG)
        map_renderer.draw(screen, sim, dt, mouse_pos)

        # Floating bottom-left zoom hint / legend pill
        legend_surf = pygame.Surface((336, 30), pygame.SRCALPHA)
        pygame.draw.rect(legend_surf, COL_HUD_BG, (0, 0, 336, 30), border_radius=8)
        pygame.draw.rect(legend_surf, COL_BORDER, (0, 0, 336, 30), 1, border_radius=8)
        legend_surf.blit(fonts.tiny.render("FLOW", True, COL_GOOD), (12, 9))
        legend_surf.blit(fonts.tiny.render("· BUSY", True, (245, 158, 11)), (50, 9))
        legend_surf.blit(fonts.tiny.render("· CONGESTED", True, COL_BAD), (94, 9))
        zoom_txt = f"Zoom {int(map_renderer.zoom * 100)}% · Drag/Scroll"
        legend_surf.blit(fonts.tiny.render(zoom_txt, True, COL_TEXT_DIM), (186, 9))
        screen.blit(legend_surf, (16, win_h - 46))

        # Floating top-left HUD controls
        view_seg.draw(screen)
        btn_play_hud.draw(screen)
        system_dropdown.draw(screen)

        # Right telemetry panel
        draw_panel_header(screen, panel_rect, sim, tab_control)

        old_clip = screen.get_clip()
        screen.set_clip(content_rect)
        if current_tab == 0:
            content_h = draw_dashboard_tab(screen, content_rect, sim, ui_scroll_y)
        elif current_tab == 1:
            content_h, log_card_rect = draw_ai_tab(screen, content_rect, sim, widgets, ui_scroll_y)
        else:
            content_h = draw_settings_tab(screen, content_rect, sim, widgets, ui_scroll_y)
        screen.set_clip(old_clip)

        max_ui_scroll = max(0, content_h - content_rect.h + 16)
        ui_scroll_y = min(ui_scroll_y, max_ui_scroll)

        # Modals
        if show_analytics:
            draw_analytics_overlay(screen, sim)
        elif show_report:
            draw_report_overlay(screen, sim)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
