"""Pure vector schematic transit map renderer with pan/zoom, animated trains, and tooltips."""

import math
from typing import Dict, List, Optional, Tuple
import pygame

from core.network import Edge, Point, TransitNetwork
from ui.theme import (
    COL_ACCENT,
    COL_BAD,
    COL_BG,
    COL_BORDER_LIGHT,
    COL_GOOD,
    COL_GRID_DOT,
    COL_TEXT,
    COL_TEXT_DIM,
    COL_TEXT_MUTED,
    COL_TOOLTIP_BG,
    COL_WARN,
    congestion_color,
    draw_circle_aa,
    draw_ring_aa,
    draw_rounded_rect_aa,
    get_fonts,
)


def _bezier_points(p1: Point, p2: Point, control: Point, steps: int = 18) -> List[Point]:
    pts: List[Point] = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt * mt * p1[0] + 2.0 * mt * t * control[0] + t * t * p2[0]
        y = mt * mt * p1[1] + 2.0 * mt * t * control[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def _point_on_polyline(pts: List[Point], t: float) -> Tuple[Point, Point]:
    """Return interpolated (position, tangent_unit_vec) along polyline at t in [0, 1]."""
    if len(pts) == 1:
        return pts[0], (1.0, 0.0)
    t = max(0.0, min(1.0, t))
    seg_lens = []
    total = 0.0
    for i in range(len(pts) - 1):
        d = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        seg_lens.append(d)
        total += d
    if total <= 1e-6:
        return pts[0], (1.0, 0.0)
    target = t * total
    accum = 0.0
    for i, d in enumerate(seg_lens):
        if accum + d >= target or i == len(seg_lens) - 1:
            local_t = (target - accum) / d if d > 1e-6 else 0.0
            x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * local_t
            y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * local_t
            tx = (pts[i + 1][0] - pts[i][0]) / d if d > 1e-6 else 1.0
            ty = (pts[i + 1][1] - pts[i][1]) / d if d > 1e-6 else 0.0
            return (x, y), (tx, ty)
        accum += d
    return pts[-1], (1.0, 0.0)


def _dist_to_segment(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    c1 = wx * vx + wy * vy
    if c1 <= 0:
        return math.hypot(px - ax, py - ay)
    c2 = vx * vx + vy * vy
    if c2 <= c1:
        return math.hypot(px - bx, py - by)
    b = c1 / c2
    return math.hypot(px - (ax + b * vx), py - (ay + b * vy))


class MapRenderer:
    """Interactive vector schematic renderer for any TransitNetwork."""

    def __init__(self, network: TransitNetwork):
        self.network = network
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self._dragging = False
        self._drag_last = (0, 0)
        self._base_scale = 1.0
        self._view_cx = 0.0
        self._view_cy = 0.0
        self._viewport = pygame.Rect(0, 0, 800, 700)
        self._anim_phase = 0.0
        self._curve_cache: Dict[Edge, Point] = {}
        self.show_trains = True
        self.show_labels = False
        self.view_mode = 0  # 0 = Heatmap, 1 = Lines, 2 = Minimal
        self.set_network(network)

    def set_network(self, network: TransitNetwork):
        self.network = network
        self._curve_cache = network.all_curve_controls
        self.reset_view()

    def reset_view(self):
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0

    def update_viewport(self, rect: pygame.Rect):
        self._viewport = rect
        min_x, min_y, max_x, max_y = self.network.bounds
        pad = 60.0
        vw = max(100.0, (max_x - min_x) + pad * 2)
        vh = max(100.0, (max_y - min_y) + pad * 2)
        self._base_scale = min(rect.w / vw, rect.h / vh)
        self._view_cx = (min_x + max_x) / 2.0
        self._view_cy = (min_y + max_y) / 2.0

    def world_to_screen(self, x: float, y: float) -> Point:
        s = self._base_scale * self.zoom
        sx = (x - self._view_cx) * s + self._viewport.centerx + self.pan_x
        sy = (y - self._view_cy) * s + self._viewport.centery + self.pan_y
        return (sx, sy)

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle pan & zoom inside map viewport. Returns True if event consumed."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._viewport.collidepoint(event.pos):
                self._dragging = True
                self._drag_last = event.pos
                return True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self._dragging:
                self._dragging = False
                return True
        elif event.type == pygame.MOUSEMOTION and self._dragging:
            dx = event.pos[0] - self._drag_last[0]
            dy = event.pos[1] - self._drag_last[1]
            self.pan_x += dx
            self.pan_y += dy
            self._drag_last = event.pos
            return True
        elif event.type == pygame.MOUSEWHEEL and self._viewport.collidepoint(pygame.mouse.get_pos()):
            mx, my = pygame.mouse.get_pos()
            old_zoom = self.zoom
            factor = 1.12 if event.y > 0 else (1.0 / 1.12)
            self.zoom = max(0.55, min(3.8, self.zoom * factor))
            ratio = self.zoom / old_zoom
            # Zoom around cursor
            self.pan_x = (self.pan_x + self._viewport.centerx - mx) * ratio - (self._viewport.centerx - mx)
            self.pan_y = (self.pan_y + self._viewport.centery - my) * ratio - (self._viewport.centery - my)
            return True
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_r:
            self.reset_view()
            return True
        return False

    def _edge_polyline_screen(self, edge: Edge) -> List[Point]:
        u, v = edge
        p1 = self.world_to_screen(*self.network.pos[u])
        p2 = self.world_to_screen(*self.network.pos[v])
        if edge in self._curve_cache:
            ctrl = self.world_to_screen(*self._curve_cache[edge])
            return _bezier_points(p1, p2, ctrl, steps=18)
        return [p1, p2]

    def _draw_dot_grid(self, surface: pygame.Surface):
        spacing = max(24, int(36 * min(1.5, max(0.8, self.zoom))))
        ox = int(self.pan_x) % spacing
        oy = int(self.pan_y) % spacing
        for x in range(self._viewport.x + ox, self._viewport.right, spacing):
            for y in range(self._viewport.y + oy, self._viewport.bottom, spacing):
                surface.set_at((x, y), COL_GRID_DOT)
                surface.set_at((x + 1, y), COL_GRID_DOT)

    def draw(self, surface: pygame.Surface, sim, dt: float, mouse_pos: Tuple[int, int]):
        if not sim.paused:
            self._anim_phase += dt * (0.45 + 0.12 * sim.time_speed)

        old_clip = surface.get_clip()
        surface.set_clip(self._viewport)

        # Canvas background & subtle blueprint grid
        surface.fill(COL_BG, self._viewport)
        self._draw_dot_grid(surface)

        net = self.network
        pulse = 0.5 + 0.5 * math.sin(self._anim_phase * 5.0)

        # Hover detection (stations take priority over edges)
        hovered_station: Optional[str] = None
        min_st_dist = 13.0 * max(0.85, min(1.3, self.zoom))
        for s in net.stations:
            sp = self.world_to_screen(*net.pos[s])
            d = math.hypot(mouse_pos[0] - sp[0], mouse_pos[1] - sp[1])
            if d < min_st_dist:
                min_st_dist = d
                hovered_station = s

        hovered_edge: Optional[Edge] = None
        edge_polylines: Dict[Edge, List[Point]] = {}
        for edge in net.edges:
            edge_polylines[edge] = self._edge_polyline_screen(edge)

        if hovered_station is None and self._viewport.collidepoint(mouse_pos):
            best_ed = 10.0
            for edge, pts in edge_polylines.items():
                for i in range(len(pts) - 1):
                    d = _dist_to_segment(
                        mouse_pos[0], mouse_pos[1], pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]
                    )
                    if d < best_ed:
                        best_ed = d
                        hovered_edge = edge

        # Optional glow layer for heatmap congestion halos
        glow_surf = None
        if self.view_mode == 0:
            glow_surf = pygame.Surface((self._viewport.w, self._viewport.h), pygame.SRCALPHA)

        base_w = max(3, int(round(5.5 * self.zoom)))

        # 1. Draw subtle dark track casing first for crisp contrast
        for edge, pts in edge_polylines.items():
            veh = max(1, sim.vehicles[edge])
            width = base_w + (veh if self.view_mode == 0 else 0)
            pygame.draw.lines(surface, (4, 4, 5), False, pts, width + 4)

        # 2. Draw tracks
        for edge, pts in edge_polylines.items():
            load = sim.passenger_load[edge]
            veh = max(1, sim.vehicles[edge])
            cap = veh * max(1, sim.vehicle_capacity)
            ratio = load / cap

            line_ids = net.edge_to_lines.get(edge, [])
            line_col = net.lines[line_ids[0]].color if line_ids else COL_ACCENT

            if self.view_mode == 0:
                col = congestion_color(ratio)
                width = base_w + min(7, int(veh * 0.9 * max(0.75, self.zoom)))
                if glow_surf is not None and ratio > 0.7:
                    alpha = int(min(115, (ratio - 0.55) * 95) * (0.75 + 0.25 * pulse))
                    local_pts = [(p[0] - self._viewport.x, p[1] - self._viewport.y) for p in pts]
                    pygame.draw.lines(glow_surf, (col[0], col[1], col[2], alpha), False, local_pts, width + 10)
            elif self.view_mode == 1:
                col = line_col
                width = base_w + 1
            else:
                col = (72, 72, 80)
                width = max(2, base_w - 2)

            if hovered_edge == edge:
                col = (min(255, col[0] + 45), min(255, col[1] + 45), min(255, col[2] + 45))
                width += 2
            elif hovered_station is not None and hovered_station not in edge:
                col = (col[0] // 2 + 12, col[1] // 2 + 12, col[2] // 2 + 14)

            pygame.draw.lines(surface, col, False, pts, width)
            # Round anti-aliased end caps
            if len(pts) >= 2:
                draw_circle_aa(surface, col, pts[0], max(1, width // 2))
                draw_circle_aa(surface, col, pts[-1], max(1, width // 2))

        if glow_surf is not None:
            surface.blit(glow_surf, self._viewport.topleft)

        # 3. Draw animated trains gliding along tracks
        if self.show_trains and self.view_mode != 2:
            for edge_idx, edge in enumerate(net.edges):
                pts = edge_polylines[edge]
                veh = max(1, sim.vehicles[edge])
                n_dots = 1 if veh <= 2 else (2 if veh <= 5 else 3)
                line_ids = net.edge_to_lines.get(edge, [])
                badge_col = net.lines[line_ids[0]].color if line_ids else COL_TEXT
                for k in range(n_dots):
                    t = (self._anim_phase * 0.65 + (edge_idx * 0.17) + (k / n_dots)) % 1.0
                    pos_s, _ = _point_on_polyline(pts, t)
                    r = max(2, int(2.8 * min(1.3, max(0.85, self.zoom))))
                    draw_circle_aa(surface, COL_TEXT, pos_s, r)
                    draw_circle_aa(surface, badge_col, pos_s, max(1, r - 1))

        # 4. Draw stations & interchanges
        fonts = get_fonts()
        terminal_stations = set()
        for line in net.lines.values():
            if line.stations:
                terminal_stations.add(line.stations[0])
                terminal_stations.add(line.stations[-1])

        for s in net.stations:
            sx, sy = self.world_to_screen(*net.pos[s])
            pt = (sx, sy)
            is_interchange = s in net.interchanges
            is_terminal = s in terminal_stations
            is_hovered = s == hovered_station

            if is_hovered:
                r_outer = 9
                draw_ring_aa(surface, COL_ACCENT, pt, r_outer + 3, 2)
                draw_circle_aa(surface, COL_TEXT, pt, r_outer)
                draw_circle_aa(surface, COL_BG, pt, r_outer - 3)
            elif is_interchange:
                r_outer = max(6, int(7 * min(1.3, max(0.85, self.zoom))))
                draw_circle_aa(surface, COL_TEXT, pt, r_outer)
                draw_circle_aa(surface, COL_BG, pt, max(3, r_outer - 3))
            elif is_terminal:
                lids = net.station_to_lines.get(s, [])
                lcol = net.lines[lids[0]].color if lids else COL_ACCENT
                short = net.lines[lids[0]].short if lids else "?"
                r_t = max(9, int(10 * min(1.3, max(0.85, self.zoom))))
                draw_circle_aa(surface, lcol, pt, r_t)
                draw_ring_aa(surface, COL_BG, pt, r_t, 2)
                txt_col = (12, 12, 14) if sum(lcol) > 420 else COL_TEXT
                t_surf = fonts.tiny.render(short, True, txt_col)
                surface.blit(t_surf, (int(pt[0]) - t_surf.get_width() // 2, int(pt[1]) - t_surf.get_height() // 2))
            else:
                r = max(3, int(3.8 * min(1.3, max(0.85, self.zoom))))
                draw_circle_aa(surface, COL_TEXT, pt, r)
                draw_circle_aa(surface, COL_BG, pt, max(1, r - 2))

            # Optional station labels (always show key labels when toggled or zoomed in)
            show_this_label = (self.show_labels and (is_interchange or is_terminal or self.zoom >= 1.2)) or (
                self.zoom >= 1.75
            )
            if show_this_label and not is_hovered:
                lbl_col = COL_TEXT if (is_interchange or is_terminal) else COL_TEXT_DIM
                lbl = fonts.tiny.render(s, True, lbl_col)
                surface.blit(lbl, (pt[0] + 10, pt[1] - lbl.get_height() // 2))

        # 5. Draw hover tooltip
        if hovered_station is not None:
            self._draw_station_tooltip(surface, sim, hovered_station)
        elif hovered_edge is not None:
            self._draw_edge_tooltip(surface, sim, hovered_edge, mouse_pos)

        surface.set_clip(old_clip)

    def _draw_station_tooltip(self, surface: pygame.Surface, sim, station: str):
        fonts = get_fonts()
        net = self.network
        sx, sy = self.world_to_screen(*net.pos[station])
        lids = net.station_to_lines.get(station, [])
        zone = net.zones.get(station, "suburb").title()

        # Sum adjacent segment loads
        adj_edges = [e for e in net.edges if station in e]
        adj_load = sum(sim.passenger_load[e] for e in adj_edges)
        adj_cap = sum(max(1, sim.vehicles[e]) * sim.vehicle_capacity for e in adj_edges)
        ratio = adj_load / adj_cap if adj_cap > 0 else 0.0

        w = 210
        h = 84
        tx = int(sx + 18)
        ty = int(sy - h // 2)
        if tx + w > self._viewport.right - 12:
            tx = int(sx - w - 18)
        ty = max(self._viewport.y + 12, min(self._viewport.bottom - h - 12, ty))

        card = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(card, COL_TOOLTIP_BG, (0, 0, w, h), border_radius=8)
        pygame.draw.rect(card, COL_BORDER_LIGHT, (0, 0, w, h), 1, border_radius=8)

        card.blit(fonts.bold.render(station, True, COL_TEXT), (12, 9))
        # Line badges
        bx = 12
        for lid in lids:
            line = net.lines[lid]
            bw = max(20, fonts.tiny.size(line.short)[0] + 10)
            pygame.draw.rect(card, line.color, (bx, 31, bw, 16), border_radius=4)
            txt_col = (15, 20, 30) if sum(line.color) > 420 else COL_TEXT
            ts = fonts.tiny.render(line.short, True, txt_col)
            card.blit(ts, (bx + (bw - ts.get_width()) // 2, 32))
            bx += bw + 5
        card.blit(fonts.tiny.render(f"· {zone}", True, COL_TEXT_MUTED), (bx + 2, 33))

        # Mini load bar
        rcol = congestion_color(ratio)
        card.blit(fonts.tiny.render(f"Corridor Load: {int(ratio * 100)}%", True, rcol), (12, 54))
        pygame.draw.rect(card, (35, 44, 62), (12, 70, w - 24, 5), border_radius=3)
        fill = int(min(1.0, ratio) * (w - 24))
        if fill > 0:
            pygame.draw.rect(card, rcol, (12, 70, fill, 5), border_radius=3)

        surface.blit(card, (tx, ty))

    def _draw_edge_tooltip(self, surface: pygame.Surface, sim, edge: Edge, mouse_pos: Tuple[int, int]):
        fonts = get_fonts()
        load = int(sim.passenger_load[edge])
        veh = max(1, sim.vehicles[edge])
        cap = int(veh * sim.vehicle_capacity)
        ratio = load / cap if cap > 0 else 0.0
        rcol = congestion_color(ratio)

        title = f"{edge[0]} — {edge[1]}"
        title_w = fonts.small_bold.size(title)[0]
        w = max(210, title_w + 24)
        h = 68
        tx = mouse_pos[0] + 16
        ty = mouse_pos[1] - h - 8
        if tx + w > self._viewport.right - 12:
            tx = mouse_pos[0] - w - 16
        if ty < self._viewport.y + 12:
            ty = mouse_pos[1] + 16

        card = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(card, COL_TOOLTIP_BG, (0, 0, w, h), border_radius=8)
        pygame.draw.rect(card, COL_BORDER_LIGHT, (0, 0, w, h), 1, border_radius=8)
        card.blit(fonts.small_bold.render(title, True, COL_TEXT), (12, 9))
        card.blit(
            fonts.tiny.render(f"Load {load}/{cap} ({int(ratio * 100)}%)  ·  {veh} trains", True, rcol),
            (12, 30),
        )
        pygame.draw.rect(card, (35, 44, 62), (12, 50, w - 24, 5), border_radius=3)
        fill = int(min(1.0, ratio) * (w - 24))
        if fill > 0:
            pygame.draw.rect(card, rcol, (12, 50, fill, 5), border_radius=3)
        surface.blit(card, (tx, ty))
