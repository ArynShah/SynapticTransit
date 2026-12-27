"""Native Qt 6 dialogs for AI Strategy Insights and Daily Telemetry Report."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ui_qt.theme import COL_BAD, COL_GOOD, COL_TEXT, COL_TEXT_DIM, COL_WARN, HEX_AI, HEX_BAD, HEX_GOOD, HEX_WARN


class StrategyInsightsDialog(QDialog):
    def __init__(self, sim, parent=None):
        super().__init__(parent)
        self.setWindowTitle("AI Strategy Insights")
        self.resize(780, 480)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(14)

        title = QLabel("AI Strategy Insights")
        title.setProperty("class", "title")
        root.addWidget(title)

        sub = QLabel(f"{sim.agent.name}  ·  {sim.network.name}  ·  ε = {sim.agent.epsilon:.3f}")
        sub.setProperty("class", "dim")
        root.addWidget(sub)

        body = QHBoxLayout()
        body.setSpacing(16)

        # Left summary column
        left = QVBoxLayout()
        left.setSpacing(12)

        score_card = QFrame()
        score_card.setProperty("class", "card")
        score_card.setFixedWidth(210)
        sl = QVBoxLayout(score_card)
        sl.setContentsMargins(16, 14, 16, 14)
        sc_lbl = QLabel("COMPOSITE SCORE")
        sc_lbl.setProperty("class", "muted")
        sl.addWidget(sc_lbl)
        score = sim.current_reward
        sc_hex = HEX_GOOD if score > 72 else (HEX_WARN if score > 45 else HEX_BAD)
        sc_val = QLabel(f"{int(round(score))} / 100")
        sc_val.setStyleSheet(f"color: {sc_hex}; font-size: 26px; font-weight: 700;")
        sl.addWidget(sc_val)
        left.addWidget(score_card)

        comp_card = QFrame()
        comp_card.setProperty("class", "card")
        comp_card.setFixedWidth(210)
        cl = QVBoxLayout(comp_card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(8)
        c_hdr = QLabel("REWARD COMPONENTS")
        c_hdr.setProperty("class", "muted")
        cl.addWidget(c_hdr)
        for name, val, hex_c in (
            ("Satisfaction", f"{sim.avg_satisfaction:.1f}%", HEX_GOOD),
            ("Cost Efficiency", f"{sim.cost_score:.1f} / 100", HEX_WARN),
            ("Peak Load", f"{sim.peak_congestion * 100:.0f}%", HEX_BAD if sim.peak_congestion > 1.0 else "#FAFAFA"),
            ("Goal Weight", f"{sim.ai_balance:.2f} Sat", HEX_AI),
        ):
            row = QHBoxLayout()
            l_n = QLabel(name)
            l_n.setProperty("class", "dim")
            l_v = QLabel(val)
            l_v.setStyleSheet(f"color: {hex_c}; font-weight: 700;")
            row.addWidget(l_n)
            row.addStretch()
            row.addWidget(l_v)
            cl.addLayout(row)
        left.addWidget(comp_card)
        left.addStretch()
        body.addLayout(left)

        # Right policy table
        table = QTableWidget(0, 5)
        table.setHorizontalHeaderLabels(["PERIOD", "LINE", "OWN LOAD", "XFER LOAD", "BEST ACTION"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)

        rows = sim.agent.get_strategy_rows(sim.network.line_order)
        table.setRowCount(len(rows))
        for r, (period, lid, own_b, xfer_b, act_label) in enumerate(rows):
            own_c = COL_BAD if own_b == "HIGH" else (COL_WARN if own_b == "MED" else COL_GOOD)
            xf_c = COL_BAD if xfer_b == "HIGH" else (COL_WARN if xfer_b == "MED" else COL_GOOD)
            act_c = COL_GOOD if "Add" in act_label else (COL_BAD if "Remove" in act_label else COL_TEXT_DIM)

            for c, (txt, col) in enumerate((
                (period, COL_TEXT),
                (lid, QColor("#E4E4E7")),
                (own_b, own_c),
                (xfer_b, xf_c),
                (act_label, act_c),
            )):
                item = QTableWidgetItem(txt)
                item.setForeground(col)
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                table.setItem(r, c, item)

        body.addWidget(table, 1)
        root.addLayout(body, 1)

        footer = QHBoxLayout()
        if not rows:
            hint = QLabel("Enable AI and let it run to populate learned policy entries.")
            hint.setProperty("class", "dim")
            footer.addWidget(hint)
        footer.addStretch()
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)
        root.addLayout(footer)


class DailyReportDialog(QDialog):
    def __init__(self, sim, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Daily Telemetry Report")
        self.resize(560, 290)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(12)

        title = QLabel("Daily Telemetry Report")
        title.setProperty("class", "title")
        root.addWidget(title)

        sub = QLabel(f"{sim.network.name}  ·  Day {sim.day}  ·  Local Aggregator")
        sub.setProperty("class", "dim")
        root.addWidget(sub)

        card = QFrame()
        card.setProperty("class", "cardAlt")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 16, 16, 16)
        body = QLabel(sim.reporter.last_report)
        body.setWordWrap(True)
        body.setStyleSheet("font-size: 13px; line-height: 1.5; color: #FAFAFA;")
        cl.addWidget(body)
        root.addWidget(card, 1)

        footer = QHBoxLayout()
        footer.addStretch()
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)
        root.addLayout(footer)
