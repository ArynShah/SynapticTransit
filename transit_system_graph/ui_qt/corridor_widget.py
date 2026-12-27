"""Per-line corridor health bar card widget."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from ui_qt.theme import COL_BORDER, COL_CARD, COL_TEXT, COL_TEXT_DIM, COL_TEXT_MUTED, congestion_qcolor


class CorridorHealthWidget(QWidget):
    def __init__(self, sim, parent=None):
        super().__init__(parent)
        self.sim = sim
        self._sync_height()

    def _sync_height(self):
        n = max(1, len(self.sim.network.line_order))
        h = 38 + n * 30
        self.setMinimumHeight(h)
        self.setMaximumHeight(h)

    def refresh(self):
        self._sync_height()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        rect = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        painter.setPen(QPen(COL_BORDER, 1.0))
        painter.setBrush(COL_CARD)
        painter.drawRoundedRect(rect, 10, 10)

        hdr_f = QFont()
        hdr_f.setPointSize(9)
        hdr_f.setWeight(QFont.Weight.Bold)
        hdr_f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.6)
        painter.setFont(hdr_f)
        painter.setPen(COL_TEXT_MUTED)
        painter.drawText(QPointF(12, 20), "CORRIDOR HEALTH")

        badge_f = QFont()
        badge_f.setPointSize(9)
        badge_f.setWeight(QFont.Weight.Bold)
        info_f = QFont()
        info_f.setPointSize(10)
        info_f.setWeight(QFont.Weight.Medium)

        ry = 34.0
        for lid in self.sim.network.line_order:
            spec = self.sim.network.lines[lid]
            m = self.sim.line_metrics.get(lid, {"ratio": 0.0, "avg_vehicles": 2.0})
            ratio = m["ratio"]
            rcol = congestion_qcolor(ratio)

            # Line badge pill
            painter.setFont(badge_f)
            bw = max(24.0, painter.fontMetrics().horizontalAdvance(spec.short) + 12.0)
            lcol = QColor(*spec.color)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(lcol)
            painter.drawRoundedRect(QRectF(12, ry, bw, 17), 4, 4)
            tc = QColor(12, 12, 14) if (lcol.red() + lcol.green() + lcol.blue()) > 420 else COL_TEXT
            painter.setPen(tc)
            painter.drawText(QRectF(12, ry, bw, 17), Qt.AlignmentFlag.AlignCenter, spec.short)

            # Load bar
            bar_x = 12 + bw + 10
            bar_w = max(40.0, self.width() - bar_x - 86.0)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(39, 39, 42))
            painter.drawRoundedRect(QRectF(bar_x, ry + 5.5, bar_w, 6), 3, 3)
            fill = min(1.0, ratio) * bar_w
            if fill > 1:
                painter.setBrush(rcol)
                painter.drawRoundedRect(QRectF(bar_x, ry + 5.5, fill, 6), 3, 3)

            # Metric label
            painter.setFont(info_f)
            painter.setPen(COL_TEXT_DIM)
            txt = f"{int(ratio * 100)}% · {m['avg_vehicles']:.1f}x"
            painter.drawText(
                QRectF(bar_x + bar_w + 6, ry, 68, 17),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                txt,
            )
            ry += 30.0
        painter.end()
