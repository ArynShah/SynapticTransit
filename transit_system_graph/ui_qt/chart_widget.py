"""Crisp Retina/HiDPI area chart widget rendered with QPainter."""

from typing import Optional, Sequence

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import QWidget

from ui_qt.theme import COL_BORDER, COL_CARD_ALT, COL_TEXT, COL_TEXT_MUTED


class AreaChartWidget(QWidget):
    """Sleek dark-mode area chart with neutral gridlines, live badge, and smooth gradient fill."""

    def __init__(
        self,
        title: str,
        color: QColor,
        value_fmt: str = "{:.0f}",
        fixed_min: Optional[float] = None,
        fixed_max: Optional[float] = None,
        parent=None,
    ):
        super().__init__(parent)
        self.title = title
        self.color = color
        self.value_fmt = value_fmt
        self.fixed_min = fixed_min
        self.fixed_max = fixed_max
        self._data: list[float] = []
        self.setMinimumHeight(114)
        self.setMaximumHeight(124)

    def set_data(self, data: Sequence[float]):
        self._data = list(data)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        rect = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        painter.setPen(QPen(COL_BORDER, 1.0))
        painter.setBrush(COL_CARD_ALT)
        painter.drawRoundedRect(rect, 10, 10)

        # Header
        hdr_f = QFont()
        hdr_f.setPointSize(9)
        hdr_f.setWeight(QFont.Weight.Bold)
        hdr_f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.6)
        painter.setFont(hdr_f)
        painter.setPen(COL_TEXT_MUTED)
        painter.drawText(QPointF(12, 20), self.title.upper())

        if self._data:
            val_f = QFont()
            val_f.setPointSize(11)
            val_f.setWeight(QFont.Weight.Bold)
            painter.setFont(val_f)
            painter.setPen(self.color)
            val_txt = self.value_fmt.format(self._data[-1])
            painter.drawText(QRectF(12, 6, self.width() - 24, 18), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, val_txt)

        px, py = 12.0, 32.0
        pw, ph = self.width() - 24.0, self.height() - 44.0
        if pw < 10 or ph < 10:
            painter.end()
            return

        # Neutral zinc gridlines
        grid_pen = QPen(QColor(34, 34, 38), 1.0)
        painter.setPen(grid_pen)
        for frac in (0.0, 0.5, 1.0):
            gy = py + ph * frac
            painter.drawLine(QPointF(px, gy), QPointF(px + pw, gy))

        if len(self._data) < 2:
            hint_f = QFont()
            hint_f.setPointSize(10)
            painter.setFont(hint_f)
            painter.setPen(COL_TEXT_MUTED)
            painter.drawText(QRectF(px, py, pw, ph), Qt.AlignmentFlag.AlignCenter, "Collecting telemetry…")
            painter.end()
            return

        min_v = min(self._data) if self.fixed_min is None else self.fixed_min
        max_v = max(self._data) if self.fixed_max is None else self.fixed_max
        if max_v <= min_v:
            max_v = min_v + 1.0
        rng = max_v - min_v

        n = len(self._data)
        pts = []
        for i, val in enumerate(self._data):
            x = px + (i / (n - 1)) * pw
            norm = max(0.0, min(1.0, (val - min_v) / rng))
            y = py + ph - norm * ph
            pts.append(QPointF(x, y))

        line_path = QPainterPath(pts[0])
        for p in pts[1:]:
            line_path.lineTo(p)

        fill_path = QPainterPath(line_path)
        fill_path.lineTo(QPointF(pts[-1].x(), py + ph))
        fill_path.lineTo(QPointF(pts[0].x(), py + ph))
        fill_path.closeSubpath()

        grad = QLinearGradient(0, py, 0, py + ph)
        grad.setColorAt(0.0, QColor(self.color.red(), self.color.green(), self.color.blue(), 58))
        grad.setColorAt(1.0, QColor(self.color.red(), self.color.green(), self.color.blue(), 4))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(grad)
        painter.drawPath(fill_path)

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(self.color, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.drawPath(line_path)

        # Live terminal dot
        end = pts[-1]
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self.color.red(), self.color.green(), self.color.blue(), 85))
        painter.drawEllipse(end, 6.0, 6.0)
        painter.setBrush(COL_TEXT)
        painter.drawEllipse(end, 3.0, 3.0)

        # Pure neutral axis markers (no navy tint)
        axis_f = QFont()
        axis_f.setPointSize(9)
        axis_f.setWeight(QFont.Weight.DemiBold)
        painter.setFont(axis_f)
        painter.setPen(COL_TEXT_MUTED)
        painter.drawText(QPointF(px + 2, py + 11), self.value_fmt.format(max_v))
        painter.drawText(QPointF(px + 2, py + ph - 4), self.value_fmt.format(min_v))
        painter.end()
