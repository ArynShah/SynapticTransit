"""Obsidian black + zinc-gray design tokens and QSS stylesheet for PySide6."""

from PySide6.QtGui import QColor

# Core neutral palette (zero navy blue)
HEX_BG = "#09090B"
HEX_PANEL = "#111113"
HEX_CARD = "#18181B"
HEX_CARD_ALT = "#0E0E10"
HEX_BORDER = "#27272A"
HEX_BORDER_LIGHT = "#3F3F46"
HEX_CONTROL = "#202024"
HEX_CONTROL_HOVER = "#2C2C31"

HEX_TEXT = "#FAFAFA"
HEX_TEXT_DIM = "#A1A1AA"
HEX_TEXT_MUTED = "#71717A"

HEX_GOOD = "#22C55E"
HEX_WARN = "#F59E0B"
HEX_BAD = "#EF4444"
HEX_AI = "#C4B5FD"

COL_BG = QColor(9, 9, 11)
COL_GRID_DOT = QColor(34, 34, 38)
COL_PANEL = QColor(17, 17, 19)
COL_CARD = QColor(24, 24, 27)
COL_CARD_ALT = QColor(14, 14, 16)
COL_BORDER = QColor(39, 39, 42)
COL_BORDER_LIGHT = QColor(63, 63, 70)
COL_TEXT = QColor(250, 250, 250)
COL_TEXT_DIM = QColor(161, 161, 170)
COL_TEXT_MUTED = QColor(113, 113, 122)
COL_GOOD = QColor(34, 197, 94)
COL_WARN = QColor(245, 158, 11)
COL_BAD = QColor(239, 68, 68)
COL_AI = QColor(196, 181, 253)
COL_ACCENT = QColor(228, 228, 231)


def lerp_qcolor(c1: QColor, c2: QColor, t: float) -> QColor:
    t = max(0.0, min(1.0, t))
    return QColor(
        int(c1.red() + (c2.red() - c1.red()) * t),
        int(c1.green() + (c2.green() - c1.green()) * t),
        int(c1.blue() + (c2.blue() - c1.blue()) * t),
    )


def congestion_qcolor(ratio: float) -> QColor:
    if ratio <= 0.55:
        return lerp_qcolor(COL_GOOD, COL_WARN, ratio / 0.55 * 0.35)
    elif ratio <= 0.95:
        t = (ratio - 0.55) / 0.40
        return lerp_qcolor(COL_GOOD, COL_WARN, 0.35 + 0.65 * t)
    else:
        t = min(1.0, (ratio - 0.95) / 0.45)
        return lerp_qcolor(COL_WARN, COL_BAD, t)


APP_QSS = f"""
QMainWindow, QWidget#root {{
    background-color: {HEX_BG};
    color: {HEX_TEXT};
}}
QWidget#panel {{
    background-color: {HEX_PANEL};
    border-left: 1px solid {HEX_BORDER};
}}
QFrame.card {{
    background-color: {HEX_CARD};
    border: 1px solid {HEX_BORDER};
    border-radius: 10px;
}}
QFrame.cardAlt {{
    background-color: {HEX_CARD_ALT};
    border: 1px solid {HEX_BORDER};
    border-radius: 10px;
}}
QFrame.hudPill {{
    background-color: rgba(17, 17, 19, 235);
    border: 1px solid {HEX_BORDER};
    border-radius: 9px;
}}
QLabel {{
    color: {HEX_TEXT};
    background: transparent;
}}
QLabel.dim {{
    color: {HEX_TEXT_DIM};
}}
QLabel.muted {{
    color: {HEX_TEXT_MUTED};
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.6px;
}}
QLabel.title {{
    font-size: 20px;
    font-weight: 700;
    color: {HEX_TEXT};
}}
QLabel.kpiValue {{
    font-size: 22px;
    font-weight: 700;
}}
QPushButton {{
    background-color: {HEX_CONTROL};
    color: {HEX_TEXT};
    border: 1px solid {HEX_BORDER_LIGHT};
    border-radius: 8px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: {HEX_CONTROL_HOVER};
    border-color: #52525B;
}}
QPushButton:pressed {{
    background-color: #18181B;
}}
QPushButton:disabled {{
    background-color: #18181B;
    color: {HEX_TEXT_MUTED};
    border-color: {HEX_BORDER};
}}
QPushButton#primaryBtn {{
    background-color: #FAFAFA;
    color: #09090B;
    border: 1px solid #FAFAFA;
}}
QPushButton#primaryBtn:hover {{
    background-color: #E4E4E7;
    border-color: #E4E4E7;
}}
QPushButton#dangerBtn {{
    background-color: #3B181B;
    color: #FCA5A5;
    border: 1px solid #7F1D1D;
}}
QPushButton#dangerBtn:hover {{
    background-color: #4C1D22;
    border-color: #EF4444;
}}
QPushButton#segBtn {{
    background-color: transparent;
    color: {HEX_TEXT_DIM};
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 600;
}}
QPushButton#segBtn:hover {{
    color: {HEX_TEXT};
}}
QPushButton#segBtn:checked {{
    background-color: #2E2E34;
    color: {HEX_TEXT};
    border: 1px solid {HEX_BORDER_LIGHT};
}}
QComboBox {{
    background-color: {HEX_CARD};
    color: {HEX_TEXT};
    border: 1px solid {HEX_BORDER};
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
    min-width: 165px;
}}
QComboBox:hover {{
    border-color: {HEX_BORDER_LIGHT};
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox::down-arrow {{
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid {HEX_TEXT_DIM};
    margin-right: 8px;
}}
QComboBox QAbstractItemView {{
    background-color: {HEX_CARD};
    color: {HEX_TEXT};
    border: 1px solid {HEX_BORDER_LIGHT};
    selection-background-color: {HEX_CONTROL_HOVER};
    selection-color: {HEX_TEXT};
    outline: none;
    padding: 4px;
}}
QSlider::groove:horizontal {{
    height: 5px;
    background: #2C2C31;
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background: #E4E4E7;
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
    background: #FAFAFA;
    border: 2px solid #18181B;
}}
QSlider#aiSlider::sub-page:horizontal {{
    background: {HEX_AI};
}}
QCheckBox {{
    color: {HEX_TEXT};
    font-size: 13px;
    spacing: 10px;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1px solid {HEX_BORDER_LIGHT};
    background-color: {HEX_CONTROL};
}}
QCheckBox::indicator:checked {{
    background-color: #FAFAFA;
    border-color: #FAFAFA;
}}
QScrollArea {{
    border: none;
    background: transparent;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 7px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: #3F3F46;
    border-radius: 3px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background: #52525B;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QPlainTextEdit#logView {{
    background-color: {HEX_CARD_ALT};
    color: {HEX_TEXT_DIM};
    border: 1px solid {HEX_BORDER};
    border-radius: 10px;
    padding: 8px;
    font-family: Menlo, SF Mono, Consolas, monospace;
    font-size: 11px;
}}
QTableWidget {{
    background-color: {HEX_CARD_ALT};
    color: {HEX_TEXT};
    border: 1px solid {HEX_BORDER};
    border-radius: 10px;
    gridline-color: #1F1F23;
    font-size: 12px;
}}
QHeaderView::section {{
    background-color: {HEX_CARD};
    color: {HEX_TEXT_MUTED};
    border: none;
    border-bottom: 1px solid {HEX_BORDER};
    padding: 8px 10px;
    font-size: 10px;
    font-weight: 700;
}}
QDialog {{
    background-color: {HEX_PANEL};
    color: {HEX_TEXT};
}}
"""
