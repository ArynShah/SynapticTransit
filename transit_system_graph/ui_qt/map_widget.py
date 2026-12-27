"""Hardware-sharp QPainter vector schematic transit map widget with Retina HiDPI support."""

import math
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QWheelEvent,
)
from PySide6.QtWidgets import QWidget

from core.network import Edge, Point, TransitNetwork
from ui_qt.theme import (
    COL_ACCENT,
    COL_BG,
    COL_BORDER_LIGHT,
    COL_GRID_DOT,
    COL_TEXT,
    COL_TEXT_DIM,
    COL_TEXT_MUTED,
    congestion_qcolor,
)


def _bezier_samples(p1: Point, p2: Point, ctrl: Point, steps: int = 20) -> List[QPointF]:
    pts: List[QPointF] = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt * mt * p1[0] + 2.0 * mt * t * ctrl[0] + t * t * p2[0]
        y = mt * mt * p1[1] + 2.0 * mt * t * ctrl[1] + t * t * p2[1]
        pts.append(QPointF(x, y))
    return pts


def _point_on_polyline(pts: List[QPointF], t: float) -> QPointF:
    if len(pts) == 1:
        return pts[0]
    t = max(0.0, min(1.0, t))
    segs = []
    total = 0.0
    for i in range(len(pts) - 1):
        d = math.hypot(pts[i + 1].x() - pts[i].x(), pts[i + 1].y() - pts[i].y())
        segs.append(d)
        total += d
    if total <= 1e-6:
        return pts[0]
    target = t * total
    acc = 0.0
    for i, d in enumerate(segs):
        if acc + d >= target or i == len(segs) - 1:
            lt = (target - acc) / d if d > 1e-6 else 0.0
            return QPointF(
                pts[i].x() + (pts[i + 1].x() - pts[i].x()) * lt,
                pts[i].y() + (pts[i + 1].y() - pts[i].y()) * lt,
            )
        acc += d
    return pts[-1]


def _dist_to_seg(px: float, py: float, a: QPointF, b: QPointF) -> float:
    vx, vy = b.x() - a.x(), b.y() - a.y()
    wx, wy = px - a.x(), py - a.y()
    c1 = wx * vx + wy * vy
    if c1 <= 0:
        return math.hypot(px - a.x(), py - a.y())
    c2 = vx * vx + vy * vy
    if c2 <= c1:
        return math.hypot(px - b.x(), py - b.y())
    r = c1 / c2
    return math.hypot(px - (a.x() + r * vx), py - (a.y() + r * vy))


class TransitMapWidget(QWidget):
    """Pure vector schematic transit map rendered crisply at native Retina/HiDPI resolution."""

    def __init__(self, sim, parent=None):
        super().__init__(parent)
        self.sim = sim
        self.network: TransitNetwork = sim.network
        self.setMouseTracking(True)
        self.setMinimumSize(520, 420)

        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self._dragging = False
        self._drag_last = QPointF()
        self._mouse_pos = QPointF(-999, -999)
        self._anim_phase = 0.0

        self.view_mode = 0  # 0 = Heatmap, 1 = Lines, 2 = Minimal
        self.show_trains = True
        self.show_labels = False

    def set_network(self, network: TransitNetwork):
        self.network = network
        self.reset_view()
        self.update()

    def reset_view(self):
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.update()

    def advance_animation(self, dt: float):
        if not self.sim.paused:
            self._anim_phase += dt * (0.45 + 0.12 * self.sim.time_speed)

    def _transform_params(self) -> Tuple[float, float, float]:
        min_x, min_y, max_x, max_y = self.network.bounds
        pad = 64.0
        vw = max(100.0, (max_x - min_x) + pad * 2)
        vh = max(100.0, (max_y - min_y) + pad * 2)
        avail_h = max(100.0, self.height() - 56.0)
        base_scale = min(self.width() / vw, avail_h / vh)
        cx = (min_x + max_x) / 2.0
        cy = (min_y + max_y) / 2.0
        return base_scale * self.zoom, cx, cy

    def _w2s(self, x: float, y: float, scale: float, cx: float, cy: float) -> QPointF:
        sx = (x - cx) * scale + self.width() / 2.0 + self.pan_x
        sy = (y - cy) * scale + (self.height() / 2.0) + 12.0 + self.pan_y
        return QPointF(sx, sy)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_last = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            self.unsetCursor()

    def mouseMoveEvent(self, event: QMouseEvent):
        self._mouse_pos = event.position()
        if self._dragging:
            delta = event.position() - self._drag_last
            self.pan_x += delta.x()
            self.pan_y += delta.y()
            self._drag_last = event.position()
        self.update()

    def leaveEvent(self, event):
        self._mouse_pos = QPointF(-999, -999)
        self.update()

    def wheelEvent(self, event: QWheelEvent):
        dy = event.angleDelta().y()
        if dy == 0:
            return
        old_zoom = self.zoom
        factor = 1.12 if dy > 0 else (1.0 / 1.12)
        self.zoom = max(0.55, min(4.0, self.zoom * factor))
        ratio = self.zoom / old_zoom
        pos = event.position()
        cx = self.width() / 2.0
        cy = self.height() / 2.0 + 12.0
        self.pan_x = (self.pan_x + cx - pos.x()) * ratio - (cx - pos.x())
        self.pan_y = (self.pan_y + cy - pos.y()) * ratio - (cy - pos.y())
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        # Obsidian canvas
        painter.fillRect(self.rect(), COL_BG)

        # Subtle neutral dot grid
        spacing = max(24, int(36 * min(1.5, max(0.8, self.zoom))))
        ox = int(self.pan_x) % spacing
        oy = int(self.pan_y) % spacing
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(COL_GRID_DOT)
        for x in range(ox, self.width(), spacing):
            for y in range(oy, self.height(), spacing):
                painter.drawRect(x, y, 2, 2)

        net = self.network
        scale, cx, cy = self._transform_params()
        pulse = 0.5 + 0.5 * math.sin(self._anim_phase * 5.0)
        curves = net.all_curve_controls

        # Precompute screen polylines & paths for each edge
        edge_pts: Dict[Edge, List[QPointF]] = {}
        edge_paths: Dict[Edge, QPainterPath] = {}
        for edge in net.edges:
            u, v = edge
            p1 = net.pos[u]
            p2 = net.pos[v]
            sp1 = self._w2s(p1[0], p1[1], scale, cx, cy)
            sp2 = self._w2s(p2[0], p2[1], scale, cx, cy)
            path = QPainterPath(sp1)
            if edge in curves:
                c = curves[edge]
                sc = self._w2s(c[0], c[1], scale, cx, cy)
                path.quadTo(sc, sp2)
                edge_pts[edge] = _bezier_samples(
                    (sp1.x(), sp1.y()), (sp2.x(), sp2.y()), (sc.x(), sc.y()), steps=18
                )
            else:
                path.lineTo(sp2)
                edge_pts[edge] = [sp1, sp2]
            edge_paths[edge] = path

        # Hover detection
        mx, my = self._mouse_pos.x(), self._mouse_pos.y()
        hovered_station: Optional[str] = None
        best_sd = 14.0 * max(0.85, min(1.3, self.zoom))
        for s in net.stations:
            sp = self._w2s(*net.pos[s], scale, cx, cy)
            d = math.hypot(mx - sp.x(), my - sp.y())
            if d < best_sd:
                best_sd = d
                hovered_station = s

        hovered_edge: Optional[Edge] = None
        if hovered_station is None and self.rect().contains(self._mouse_pos.toPoint()):
            best_ed = 10.0
            for edge, pts in edge_pts.items():
                for i in range(len(pts) - 1):
                    d = _dist_to_seg(mx, my, pts[i], pts[i + 1])
                    if d < best_ed:
                        best_ed = d
                        hovered_edge = edge

        base_w = max(3.5, 5.5 * self.zoom)
        cap_style = Qt.PenCapStyle.RoundCap
        join_style = Qt.PenJoinStyle.RoundJoin

        # 1. Soft dark casing under tracks for sharp figure-ground separation
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for edge, path in edge_paths.items():
            veh = max(1, self.sim.vehicles[edge])
            w = base_w + (min(7.0, veh * 0.9 * max(0.75, self.zoom)) if self.view_mode == 0 else 1.0)
            painter.setPen(QPen(QColor(4, 4, 5), w + 4.0, Qt.PenStyle.SolidLine, cap_style, join_style))
            painter.drawPath(path)

        # 2. Optional soft congestion halo glow in Heatmap mode
        if self.view_mode == 0:
            for edge, path in edge_paths.items():
                veh = max(1, self.sim.vehicles[edge])
                cap = veh * max(1, self.sim.vehicle_capacity)
                ratio = self.sim.passenger_load[edge] / cap
                if ratio > 0.68:
                    col = congestion_qcolor(ratio)
                    alpha = int(min(105, (ratio - 0.52) * 85) * (0.72 + 0.28 * pulse))
                    glow = QColor(col.red(), col.green(), col.blue(), alpha)
                    w = base_w + min(7.0, veh * 0.9 * max(0.75, self.zoom)) + 10.0
                    painter.setPen(QPen(glow, w, Qt.PenStyle.SolidLine, cap_style, join_style))
                    painter.drawPath(path)

        # 3. Main track strokes
        for edge, path in edge_paths.items():
            veh = max(1, self.sim.vehicles[edge])
            cap = veh * max(1, self.sim.vehicle_capacity)
            ratio = self.sim.passenger_load[edge] / cap
            lids = net.edge_to_lines.get(edge, [])
            line_col = QColor(*net.lines[lids[0]].color) if lids else COL_ACCENT

            if self.view_mode == 0:
                col = congestion_qcolor(ratio)
                w = base_w + min(7.0, veh * 0.9 * max(0.75, self.zoom))
            elif self.view_mode == 1:
                col = line_col
                w = base_w + 1.0
            else:
                col = QColor(78, 78, 86)
                w = max(2.5, base_w - 2.0)

            if hovered_edge == edge:
                col = col.lighter(130)
                w += 2.0
            elif hovered_station is not None and hovered_station not in edge:
                col = QColor(col.red() // 2 + 12, col.green() // 2 + 12, col.blue() // 2 + 14)

            painter.setPen(QPen(col, w, Qt.PenStyle.SolidLine, cap_style, join_style))
            painter.drawPath(path)

        # 4. Animated train dots gliding smoothly along tracks
        if self.show_trains and self.view_mode != 2:
            painter.setPen(Qt.PenStyle.NoPen)
            for idx, edge in enumerate(net.edges):
                pts = edge_pts[edge]
                veh = max(1, self.sim.vehicles[edge])
                n_dots = 1 if veh <= 2 else (2 if veh <= 5 else 3)
                lids = net.edge_to_lines.get(edge, [])
                badge = QColor(*net.lines[lids[0]].color) if lids else COL_TEXT
                r = max(2.6, 3.0 * min(1.35, max(0.85, self.zoom)))
                for k in range(n_dots):
                    t = (self._anim_phase * 0.6 + idx * 0.17 + k / n_dots) % 1.0
                    pos = _point_on_polyline(pts, t)
                    painter.setBrush(COL_TEXT)
                    painter.drawEllipse(pos, r, r)
                    painter.setBrush(badge)
                    painter.drawEllipse(pos, max(1.3, r - 1.1), max(1.3, r - 1.1))

        # 5. Stations, interchanges, and line terminus badges
        terminals = set()
        for line in net.lines.values():
            if line.stations:
                terminals.add(line.stations[0])
                terminals.add(line.stations[-1])

        lbl_font = QFont()
        lbl_font.setPointSize(10)
        lbl_font.setWeight(QFont.Weight.DemiBold)
        badge_font = QFont()
        badge_font.setPointSize(9)
        badge_font.setWeight(QFont.Weight.Bold)

        for s in net.stations:
            sp = self._w2s(*net.pos[s], scale, cx, cy)
            is_inter = s in net.interchanges
            is_term = s in terminals
            is_hov = s == hovered_station

            if is_hov:
                painter.setPen(QPen(COL_ACCENT, 2.0))
                painter.setBrush(COL_BG)
                painter.drawEllipse(sp, 11.5, 11.5)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(COL_TEXT)
                painter.drawEllipse(sp, 8.0, 8.0)
                painter.setBrush(COL_BG)
                painter.drawEllipse(sp, 4.5, 4.5)
            elif is_inter:
                ro = max(6.0, 7.2 * min(1.3, max(0.85, self.zoom)))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(COL_TEXT)
                painter.drawEllipse(sp, ro, ro)
                painter.setBrush(COL_BG)
                painter.drawEllipse(sp, max(3.0, ro - 2.8), max(3.0, ro - 2.8))
            elif is_term:
                lids = net.station_to_lines.get(s, [])
                lcol = QColor(*net.lines[lids[0]].color) if lids else COL_ACCENT
                short = net.lines[lids[0]].short if lids else "?"
                rt = max(9.5, 10.8 * min(1.25, max(0.85, self.zoom)))
                painter.setPen(QPen(COL_BG, 2.0))
                painter.setBrush(lcol)
                painter.drawEllipse(sp, rt, rt)
                txt_col = QColor(12, 12, 14) if (lcol.red() + lcol.green() + lcol.blue()) > 420 else COL_TEXT
                painter.setFont(badge_font)
                painter.setPen(txt_col)
                painter.drawText(
                    QRectF(sp.x() - rt, sp.y() - rt, rt * 2, rt * 2),
                    Qt.AlignmentFlag.AlignCenter,
                    short,
                )
            else:
                r = max(3.2, 4.0 * min(1.25, max(0.85, self.zoom)))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(COL_TEXT)
                painter.drawEllipse(sp, r, r)
                painter.setBrush(COL_BG)
                painter.drawEllipse(sp, max(1.4, r - 1.8), max(1.4, r - 1.8))

            show_lbl = (self.show_labels and (is_inter or is_term or self.zoom >= 1.2)) or (self.zoom >= 1.85)
            if show_lbl and not is_hov:
                painter.setFont(lbl_font)
                painter.setPen(COL_TEXT if (is_inter or is_term) else COL_TEXT_DIM)
                painter.drawText(QPointF(sp.x() + 11, sp.y() + 4), s)

        # 6. Floating hover tooltips
        if hovered_station is not None:
            self._draw_station_tooltip(painter, hovered_station, scale, cx, cy)
        elif hovered_edge is not None:
            self._draw_edge_tooltip(painter, hovered_edge)

        painter.end()

    def _draw_station_tooltip(self, painter: QPainter, station: str, scale: float, cx: float, cy: float):
        net = self.network
        sp = self._w2s(*net.pos[station], scale, cx, cy)
        lids = net.station_to_lines.get(station, [])
        zone = net.zones.get(station, "suburb").title()
        adj = [e for e in net.edges if station in e]
        adj_load = sum(self.sim.passenger_load[e] for e in adj)
        adj_cap = sum(max(1, self.sim.vehicles[e]) * self.sim.vehicle_capacity for e in adj)
        ratio = adj_load / adj_cap if adj_cap > 0 else 0.0

        w, h = 216.0, 84.0
        tx = sp.x() + 18
        ty = sp.y() - h / 2.0
        if tx + w > self.width() - 12:
            tx = sp.x() - w - 18
        ty = max(58.0, min(self.height() - h - 54.0, ty))

        rect = QRectF(tx, ty, w, h)
        painter.setPen(QPen(COL_BORDER_LIGHT, 1.0))
        painter.setBrush(QColor(17, 17, 19, 244))
        painter.drawRoundedRect(rect, 9, 9)

        title_f = QFont()
        title_f.setPointSize(12)
        title_f.setWeight(QFont.Weight.Bold)
        painter.setFont(title_f)
        painter.setPen(COL_TEXT)
        painter.drawText(QPointF(tx + 12, ty + 22), station)

        meta_f = QFont()
        meta_f.setPointSize(9)
        meta_f.setWeight(QFont.Weight.Bold)
        painter.setFont(meta_f)
        bx = tx + 12
        for lid in lids:
            line = net.lines[lid]
            bw = max(22.0, painter.fontMetrics().horizontalAdvance(line.short) + 10.0)
            lcol = QColor(*line.color)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(lcol)
            painter.drawRoundedRect(QRectF(bx, ty + 31, bw, 16), 4, 4)
            tc = QColor(12, 12, 14) if (lcol.red() + lcol.green() + lcol.blue()) > 420 else COL_TEXT
            painter.setPen(tc)
            painter.drawText(QRectF(bx, ty + 31, bw, 16), Qt.AlignmentFlag.AlignCenter, line.short)
            bx += bw + 5

        painter.setPen(COL_TEXT_MUTED)
        painter.drawText(QPointF(bx + 2, ty + 43), f"· {zone}")

        rcol = congestion_qcolor(ratio)
        painter.setPen(rcol)
        painter.drawText(QPointF(tx + 12, ty + 62), f"Corridor Load: {int(ratio * 100)}%")

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(39, 39, 42))
        painter.drawRoundedRect(QRectF(tx + 12, ty + 69, w - 24, 5), 2.5, 2.5)
        fill = min(1.0, ratio) * (w - 24)
        if fill > 1:
            painter.setBrush(rcol)
            painter.drawRoundedRect(QRectF(tx + 12, ty + 69, fill, 5), 2.5, 2.5)

    def _draw_edge_tooltip(self, painter: QPainter, edge: Edge):
        load = int(self.sim.passenger_load[edge])
        veh = max(1, self.sim.vehicles[edge])
        cap = int(veh * self.sim.vehicle_capacity)
        ratio = load / cap if cap > 0 else 0.0
        rcol = congestion_qcolor(ratio)

        title = f"{edge[0]} — {edge[1]}"
        title_f = QFont()
        title_f.setPointSize(11)
        title_f.setWeight(QFont.Weight.Bold)
        painter.setFont(title_f)
        tw = painter.fontMetrics().horizontalAdvance(title)
        w = max(216.0, tw + 26.0)
        h = 68.0
        tx = self._mouse_pos.x() + 16
        ty = self._mouse_pos.y() - h - 8
        if tx + w > self.width() - 12:
            tx = self._mouse_pos.x() - w - 16
        if ty < 58.0:
            ty = self._mouse_pos.y() + 18

        rect = QRectF(tx, ty, w, h)
        painter.setPen(QPen(COL_BORDER_LIGHT, 1.0))
        painter.setBrush(QColor(17, 17, 19, 244))
        painter.drawRoundedRect(rect, 9, 9)

        painter.setPen(COL_TEXT)
        painter.drawText(QPointF(tx + 12, ty + 22), title)

        meta_f = QFont()
        meta_f.setPointSize(10)
        meta_f.setWeight(QFont.Weight.DemiBold)
        painter.setFont(meta_f)
        painter.setPen(rcol)
        painter.drawText(QPointF(tx + 12, ty + 42), f"Load {load}/{cap} ({int(ratio * 100)}%)  ·  {veh} trains")

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(39, 39, 42))
        painter.drawRoundedRect(QRectF(tx + 12, ty + 52, w - 24, 5), 2.5, 2.5)
        fill = min(1.0, ratio) * (w - 24)
        if fill > 1:
            painter.setBrush(rcol)
            painter.drawRoundedRect(QRectF(tx + 12, ty + 52, fill, 5), 2.5, 2.5)
