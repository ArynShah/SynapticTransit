"""Main PySide6 control-room window combining the vector map and telemetry panel."""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from agents.dqn import HAS_TORCH, PyTorchDQNAgent
from agents.q_learning import FactoredQLearningAgent
from config import APP_TITLE
from core.network import discover_systems, load_network
from core.simulation import TransitSim
from ui_qt.chart_widget import AreaChartWidget
from ui_qt.corridor_widget import CorridorHealthWidget
from ui_qt.dialogs import DailyReportDialog, StrategyInsightsDialog
from ui_qt.map_widget import TransitMapWidget
from ui_qt.theme import (
    COL_AI,
    COL_BAD,
    COL_GOOD,
    COL_WARN,
    HEX_AI,
    HEX_BAD,
    HEX_GOOD,
    HEX_TEXT,
    HEX_WARN,
)


def _format_time(decimal_hours: float) -> str:
    total_mins = int(decimal_hours * 60) % 1440
    h = total_mins // 60
    m = total_mins % 60
    period = "PM" if h >= 12 else "AM"
    dh = h % 12 or 12
    return f"{dh:02d}:{m:02d} {period}"


def _make_kpi_card(label_text: str):
    card = QFrame()
    card.setProperty("class", "card")
    lay = QVBoxLayout(card)
    lay.setContentsMargins(13, 11, 13, 11)
    lay.setSpacing(2)
    lbl = QLabel(label_text.upper())
    lbl.setProperty("class", "muted")
    val = QLabel("—")
    val.setProperty("class", "kpiValue")
    sub = QLabel("")
    sub.setProperty("class", "dim")
    sub.setStyleSheet("font-size: 11px;")
    lay.addWidget(lbl)
    lay.addWidget(val)
    lay.addWidget(sub)
    return card, val, sub


def _make_slider_row(label_text: str, min_v: int, max_v: int, init_v: int, ai_accent: bool = False):
    wrap = QWidget()
    lay = QVBoxLayout(wrap)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(6)
    hdr = QHBoxLayout()
    lbl = QLabel(label_text)
    lbl.setStyleSheet("font-size: 12px; font-weight: 600; color: #A1A1AA;")
    val_lbl = QLabel(str(init_v))
    val_lbl.setStyleSheet(f"font-size: 12px; font-weight: 700; color: {HEX_AI if ai_accent else HEX_TEXT};")
    hdr.addWidget(lbl)
    hdr.addStretch()
    hdr.addWidget(val_lbl)
    lay.addLayout(hdr)
    slider = QSlider(Qt.Orientation.Horizontal)
    slider.setRange(min_v, max_v)
    slider.setValue(init_v)
    if ai_accent:
        slider.setObjectName("aiSlider")
    lay.addWidget(slider)
    return wrap, slider, val_lbl


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(1380, 860)
        self.setMinimumSize(1020, 660)

        self.systems = discover_systems()
        if not self.systems:
            raise RuntimeError("No transit system JSON files found in data/systems/")

        network = load_network(self.systems[0]["path"])
        self.q_agent = FactoredQLearningAgent()
        self.dqn_agent = PyTorchDQNAgent() if HAS_TORCH else None
        self.using_dqn = False
        self.sim = TransitSim(network, self.q_agent)

        self._last_log_count = -1
        self._build_ui()
        self._bind_shortcuts()

        # ~60 FPS simulation & animation timer
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

        # Lower-frequency UI metric refresh (~12 Hz) for buttery CPU efficiency
        self._ui_timer = QTimer(self)
        self._ui_timer.setInterval(85)
        self._ui_timer.timeout.connect(self._refresh_ui)
        self._ui_timer.start()

        self._refresh_ui()

    def _build_ui(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        main_lay = QHBoxLayout(root)
        main_lay.setContentsMargins(0, 0, 0, 0)
        main_lay.setSpacing(0)

        # --- Left: Pure Vector Map with Floating HUD ---
        map_container = QWidget()
        map_container_lay = QVBoxLayout(map_container)
        map_container_lay.setContentsMargins(0, 0, 0, 0)
        map_container_lay.setSpacing(0)

        self.map_widget = TransitMapWidget(self.sim, map_container)
        map_container_lay.addWidget(self.map_widget, 1)

        # Floating top HUD overlaid inside map_widget
        top_hud = QFrame(self.map_widget)
        top_hud.setProperty("class", "hudPill")
        th_lay = QHBoxLayout(top_hud)
        th_lay.setContentsMargins(8, 6, 8, 6)
        th_lay.setSpacing(8)

        self.system_combo = QComboBox()
        for sys_meta in self.systems:
            self.system_combo.addItem(sys_meta["name"])
        self.system_combo.currentIndexChanged.connect(self._on_system_changed)
        th_lay.addWidget(self.system_combo)

        self.view_group = QButtonGroup(self)
        seg_wrap = QFrame()
        seg_wrap.setStyleSheet("background: #18181B; border: 1px solid #27272A; border-radius: 7px;")
        sw_lay = QHBoxLayout(seg_wrap)
        sw_lay.setContentsMargins(3, 3, 3, 3)
        sw_lay.setSpacing(2)
        for idx, name in enumerate(("Heatmap", "Lines", "Minimal")):
            b = QPushButton(name)
            b.setObjectName("segBtn")
            b.setCheckable(True)
            b.setChecked(idx == 0)
            self.view_group.addButton(b, idx)
            sw_lay.addWidget(b)
        self.view_group.idClicked.connect(self._on_view_mode_changed)
        th_lay.addWidget(seg_wrap)

        self.btn_pause = QPushButton("Pause")
        self.btn_pause.clicked.connect(self._toggle_pause)
        th_lay.addWidget(self.btn_pause)

        top_hud.move(16, 16)
        top_hud.adjustSize()
        self._top_hud = top_hud

        # Floating bottom legend pill
        bot_hud = QFrame(self.map_widget)
        bot_hud.setProperty("class", "hudPill")
        bh_lay = QHBoxLayout(bot_hud)
        bh_lay.setContentsMargins(12, 6, 12, 6)
        bh_lay.setSpacing(10)
        for txt, color in (("FLOW", HEX_GOOD), ("BUSY", HEX_WARN), ("CONGESTED", HEX_BAD)):
            lbl = QLabel(txt)
            lbl.setStyleSheet(f"color: {color}; font-size: 10px; font-weight: 700; letter-spacing: 0.5px;")
            bh_lay.addWidget(lbl)
        sep = QLabel("·")
        sep.setProperty("class", "dim")
        bh_lay.addWidget(sep)
        self.zoom_lbl = QLabel("100% · Drag / Scroll")
        self.zoom_lbl.setStyleSheet("color: #A1A1AA; font-size: 10px; font-weight: 600;")
        bh_lay.addWidget(self.zoom_lbl)
        bot_hud.adjustSize()
        self._bot_hud = bot_hud

        main_lay.addWidget(map_container, 1)

        # --- Right: Telemetry & Control Panel ---
        panel = QWidget()
        panel.setObjectName("panel")
        panel.setFixedWidth(388)
        p_lay = QVBoxLayout(panel)
        p_lay.setContentsMargins(0, 0, 0, 0)
        p_lay.setSpacing(0)

        # Fixed header
        hdr = QWidget()
        hdr_lay = QVBoxLayout(hdr)
        hdr_lay.setContentsMargins(20, 18, 20, 12)
        hdr_lay.setSpacing(10)

        brand_row = QHBoxLayout()
        brand = QLabel("SynapticTransit")
        brand.setProperty("class", "title")
        lab_badge = QLabel("LAB")
        lab_badge.setStyleSheet(
            "background: #202024; color: #A1A1AA; border: 1px solid #27272A; "
            "border-radius: 5px; padding: 2px 7px; font-size: 10px; font-weight: 700;"
        )
        brand_row.addWidget(brand)
        brand_row.addSpacing(4)
        brand_row.addWidget(lab_badge)
        brand_row.addStretch()
        hdr_lay.addLayout(brand_row)

        status_row = QHBoxLayout()
        self.time_lbl = QLabel("05:00 AM  ·  Day 1")
        self.time_lbl.setProperty("class", "dim")
        self.time_lbl.setStyleSheet("font-size: 12px; font-weight: 500;")
        self.mode_pill = QLabel("OFF-PEAK")
        self.mode_pill.setStyleSheet(
            "border: 1px solid #22C55E; color: #22C55E; border-radius: 9px; "
            "padding: 2px 9px; font-size: 10px; font-weight: 700;"
        )
        status_row.addWidget(self.time_lbl)
        status_row.addStretch()
        status_row.addWidget(self.mode_pill)
        hdr_lay.addLayout(status_row)

        # Segmented tabs
        tab_bar = QFrame()
        tab_bar.setStyleSheet("background: #18181B; border: 1px solid #27272A; border-radius: 8px;")
        tb_lay = QHBoxLayout(tab_bar)
        tb_lay.setContentsMargins(3, 3, 3, 3)
        tb_lay.setSpacing(2)
        self.tab_group = QButtonGroup(self)
        for idx, name in enumerate(("Dashboard", "AI Agent", "Settings")):
            b = QPushButton(name)
            b.setObjectName("segBtn")
            b.setCheckable(True)
            b.setChecked(idx == 0)
            self.tab_group.addButton(b, idx)
            tb_lay.addWidget(b, 1)
        self.tab_group.idClicked.connect(lambda i: self.pages.setCurrentIndex(i))
        hdr_lay.addWidget(tab_bar)
        p_lay.addWidget(hdr)

        # Scrollable tab pages
        self.pages = QStackedWidget()
        self.pages.addWidget(self._wrap_scroll(self._build_dashboard_page()))
        self.pages.addWidget(self._wrap_scroll(self._build_ai_page()))
        self.pages.addWidget(self._wrap_scroll(self._build_settings_page()))
        p_lay.addWidget(self.pages, 1)

        main_lay.addWidget(panel)

    def _wrap_scroll(self, widget: QWidget) -> QScrollArea:
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sa.setWidget(widget)
        return sa

    def _build_dashboard_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(20, 4, 20, 20)
        lay.setSpacing(12)

        grid = QGridLayout()
        grid.setSpacing(10)
        c1, self.kpi_sat, self.kpi_sat_sub = _make_kpi_card("Satisfaction")
        c2, self.kpi_cost, self.kpi_cost_sub = _make_kpi_card("Operating Cost")
        c3, self.kpi_rev, self.kpi_rev_sub = _make_kpi_card("Fare Revenue")
        c4, self.kpi_pax, self.kpi_pax_sub = _make_kpi_card("Riders Served")
        grid.addWidget(c1, 0, 0)
        grid.addWidget(c2, 0, 1)
        grid.addWidget(c3, 1, 0)
        grid.addWidget(c4, 1, 1)
        lay.addLayout(grid)

        self.chart_sat = AreaChartWidget("Customer Satisfaction", COL_GOOD, "{:.0f}%", fixed_min=0, fixed_max=100)
        self.chart_cost = AreaChartWidget("Operating Cost / Hr", COL_WARN, "${:.0f}")
        self.chart_cong = AreaChartWidget("Peak Congestion Ratio", COL_BAD, "{:.0f}%", fixed_min=0)
        lay.addWidget(self.chart_sat)
        lay.addWidget(self.chart_cost)
        lay.addWidget(self.chart_cong)

        self.corridor_widget = CorridorHealthWidget(self.sim)
        lay.addWidget(self.corridor_widget)
        lay.addStretch()
        return page

    def _build_ai_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(20, 4, 20, 20)
        lay.setSpacing(12)

        # Agent status card
        sc = QFrame()
        sc.setProperty("class", "card")
        sl = QVBoxLayout(sc)
        sl.setContentsMargins(14, 12, 14, 12)
        sl.setSpacing(10)

        top = QHBoxLayout()
        self.ai_status_lbl = QLabel("●  AI AGENT  ·  OFFLINE")
        self.ai_status_lbl.setStyleSheet("color: #A1A1AA; font-size: 11px; font-weight: 700;")
        self.eps_lbl = QLabel("ε = 0.350")
        self.eps_lbl.setStyleSheet(f"color: {HEX_AI}; font-size: 11px; font-weight: 700;")
        top.addWidget(self.ai_status_lbl)
        top.addStretch()
        top.addWidget(self.eps_lbl)
        sl.addLayout(top)

        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.btn_ai_toggle = QPushButton("Enable AI")
        self.btn_ai_toggle.setObjectName("primaryBtn")
        self.btn_ai_toggle.clicked.connect(self._toggle_ai)

        self.btn_backend = QPushButton("Model: Q-Learn")
        self.btn_backend.setEnabled(HAS_TORCH)
        self.btn_backend.clicked.connect(self._switch_backend)
        btns.addWidget(self.btn_ai_toggle, 1)
        btns.addWidget(self.btn_backend, 1)
        sl.addLayout(btns)
        lay.addWidget(sc)

        # Optimization goal slider card
        bc = QFrame()
        bc.setProperty("class", "card")
        bl = QVBoxLayout(bc)
        bl.setContentsMargins(14, 12, 14, 12)
        bl.setSpacing(4)
        sw, self.slider_balance, self.lbl_balance = _make_slider_row("Optimization Goal", 0, 100, 50, ai_accent=True)
        self.lbl_balance.setText("0.50")
        self.slider_balance.valueChanged.connect(self._on_balance_changed)
        bl.addWidget(sw)
        hints = QHBoxLayout()
        h1 = QLabel("Cost Focus (0.0)")
        h1.setStyleSheet("color: #71717A; font-size: 10px; font-weight: 600;")
        h2 = QLabel("Satisfaction (1.0)")
        h2.setStyleSheet("color: #71717A; font-size: 10px; font-weight: 600;")
        hints.addWidget(h1)
        hints.addStretch()
        hints.addWidget(h2)
        bl.addLayout(hints)
        lay.addWidget(bc)

        # Reward chart
        self.chart_reward = AreaChartWidget("Composite Reward Score", COL_AI, "{:.1f}", fixed_min=0, fixed_max=100)
        lay.addWidget(self.chart_reward)

        # Log view
        log_hdr = QLabel("AGENT ACTION LOG")
        log_hdr.setProperty("class", "muted")
        lay.addWidget(log_hdr)
        self.log_view = QPlainTextEdit()
        self.log_view.setObjectName("logView")
        self.log_view.setReadOnly(True)
        self.log_view.setMinimumHeight(140)
        self.log_view.setMaximumHeight(170)
        lay.addWidget(self.log_view)

        # Modal buttons
        mrow = QHBoxLayout()
        mrow.setSpacing(8)
        b_ins = QPushButton("Strategy Insights")
        b_ins.clicked.connect(lambda: StrategyInsightsDialog(self.sim, self).exec())
        b_rep = QPushButton("Daily Report")
        b_rep.clicked.connect(lambda: DailyReportDialog(self.sim, self).exec())
        mrow.addWidget(b_ins, 1)
        mrow.addWidget(b_rep, 1)
        lay.addLayout(mrow)
        lay.addStretch()
        return page

    def _build_settings_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(20, 4, 20, 20)
        lay.setSpacing(12)

        # Sliders card
        sc = QFrame()
        sc.setProperty("class", "card")
        sl = QVBoxLayout(sc)
        sl.setContentsMargins(14, 14, 14, 14)
        sl.setSpacing(16)
        sh = QLabel("SIMULATION PARAMETERS")
        sh.setProperty("class", "muted")
        sl.addWidget(sh)

        w1, self.slider_spawn, self.lbl_spawn = _make_slider_row("Passenger Volume", 10, 180, int(self.sim.base_spawn_rate))
        self.lbl_spawn.setText(f"{int(self.sim.base_spawn_rate)}/10m")
        self.slider_spawn.valueChanged.connect(self._on_spawn_changed)
        sl.addWidget(w1)

        w2, self.slider_speed, self.lbl_speed = _make_slider_row("Time Scale", 5, 50, int(self.sim.time_speed * 10))
        self.lbl_speed.setText(f"{self.sim.time_speed:.1f}×")
        self.slider_speed.valueChanged.connect(self._on_speed_changed)
        sl.addWidget(w2)

        w3, self.slider_cap, self.lbl_cap = _make_slider_row("Train Capacity", 60, 350, int(self.sim.vehicle_capacity))
        self.lbl_cap.setText(f"{int(self.sim.vehicle_capacity)} pax")
        self.slider_cap.valueChanged.connect(self._on_cap_changed)
        sl.addWidget(w3)
        lay.addWidget(sc)

        # Display toggles card
        tc = QFrame()
        tc.setProperty("class", "card")
        tl = QVBoxLayout(tc)
        tl.setContentsMargins(14, 14, 14, 14)
        tl.setSpacing(12)
        th = QLabel("MAP & DISPLAY")
        th.setProperty("class", "muted")
        tl.addWidget(th)

        self.chk_trains = QCheckBox("Show Animated Trains")
        self.chk_trains.setChecked(True)
        self.chk_trains.toggled.connect(lambda v: setattr(self.map_widget, "show_trains", v))
        self.chk_labels = QCheckBox("Show Station Labels")
        self.chk_labels.setChecked(False)
        self.chk_labels.toggled.connect(lambda v: setattr(self.map_widget, "show_labels", v))
        self.chk_pause = QCheckBox("Pause Simulation")
        self.chk_pause.setChecked(False)
        self.chk_pause.toggled.connect(self._set_paused)
        tl.addWidget(self.chk_trains)
        tl.addWidget(self.chk_labels)
        tl.addWidget(self.chk_pause)
        lay.addWidget(tc)

        # Actions row
        ar = QHBoxLayout()
        ar.setSpacing(8)
        b_rst_view = QPushButton("Reset Map View")
        b_rst_view.clicked.connect(self.map_widget.reset_view)
        b_rst_ai = QPushButton("Reset AI Model")
        b_rst_ai.setObjectName("dangerBtn")
        b_rst_ai.clicked.connect(self._reset_ai)
        ar.addWidget(b_rst_view, 1)
        ar.addWidget(b_rst_ai, 1)
        lay.addLayout(ar)

        note = QLabel("Shortcuts: Space = Pause  ·  R = Reset View  ·  Drag/Scroll = Pan/Zoom")
        note.setProperty("class", "dim")
        note.setStyleSheet("font-size: 11px;")
        note.setWordWrap(True)
        lay.addWidget(note)
        lay.addStretch()
        return page

    def _bind_shortcuts(self):
        QShortcut(QKeySequence(Qt.Key.Key_Space), self, activated=self._toggle_pause)
        QShortcut(QKeySequence(Qt.Key.Key_R), self, activated=self.map_widget.reset_view)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._bot_hud.adjustSize()
        self._bot_hud.move(16, max(16, self.map_widget.height() - self._bot_hud.height() - 16))

    # --- Handlers ---
    def _on_system_changed(self, idx: int):
        new_net = load_network(self.systems[idx]["path"])
        self.sim.switch_network(new_net)
        self.map_widget.set_network(new_net)
        self.slider_spawn.setValue(int(new_net.base_spawn_rate))
        self.slider_cap.setValue(int(new_net.default_capacity))
        self.corridor_widget.refresh()
        self._last_log_count = -1
        self._refresh_ui()

    def _on_view_mode_changed(self, mode: int):
        self.map_widget.view_mode = mode
        self.map_widget.update()

    def _toggle_pause(self):
        self._set_paused(not self.sim.paused)

    def _set_paused(self, paused: bool):
        self.sim.paused = paused
        self.chk_pause.blockSignals(True)
        self.chk_pause.setChecked(paused)
        self.chk_pause.blockSignals(False)
        self.btn_pause.setText("Play" if paused else "Pause")

    def _toggle_ai(self):
        self.sim.ai_enabled = not self.sim.ai_enabled
        if self.sim.ai_enabled:
            self.btn_ai_toggle.setText("Disable AI")
            self.btn_ai_toggle.setObjectName("dangerBtn")
            self.ai_status_lbl.setText("●  AI AGENT  ·  ONLINE")
            self.ai_status_lbl.setStyleSheet(f"color: {HEX_GOOD}; font-size: 11px; font-weight: 700;")
        else:
            self.btn_ai_toggle.setText("Enable AI")
            self.btn_ai_toggle.setObjectName("primaryBtn")
            self.ai_status_lbl.setText("●  AI AGENT  ·  OFFLINE")
            self.ai_status_lbl.setStyleSheet("color: #A1A1AA; font-size: 11px; font-weight: 700;")
        self.btn_ai_toggle.style().unpolish(self.btn_ai_toggle)
        self.btn_ai_toggle.style().polish(self.btn_ai_toggle)

    def _switch_backend(self):
        if not HAS_TORCH or self.dqn_agent is None:
            return
        self.using_dqn = not self.using_dqn
        self.sim.set_agent(self.dqn_agent if self.using_dqn else self.q_agent)
        self.btn_backend.setText("Model: DQN" if self.using_dqn else "Model: Q-Learn")

    def _on_balance_changed(self, v: int):
        f = v / 100.0
        self.sim.ai_balance = f
        self.lbl_balance.setText(f"{f:.2f}")

    def _on_spawn_changed(self, v: int):
        self.sim.base_spawn_rate = v
        self.lbl_spawn.setText(f"{v}/10m")

    def _on_speed_changed(self, v: int):
        s = v / 10.0
        self.sim.time_speed = s
        self.lbl_speed.setText(f"{s:.1f}×")

    def _on_cap_changed(self, v: int):
        self.sim.vehicle_capacity = v
        self.lbl_cap.setText(f"{v} pax")

    def _reset_ai(self):
        self.sim.agent.reset()
        self.sim.action_log.append(f"SYS: Reset {self.sim.agent.short_name} policy")

    # --- Loop ---
    def _on_tick(self):
        self.sim.step(0.016)
        self.map_widget.advance_animation(0.016)
        self.map_widget.update()

    def _refresh_ui(self):
        sim = self.sim
        self.time_lbl.setText(f"{_format_time(sim.time)}  ·  Day {sim.day}")
        _, mode = sim.get_demand_profile()
        mode_hex = HEX_BAD if mode == "OUTBOUND" else (HEX_WARN if mode == "INBOUND" else ("#E4E4E7" if mode == "MIXED" else HEX_GOOD))
        self.mode_pill.setText(mode)
        self.mode_pill.setStyleSheet(
            f"border: 1px solid {mode_hex}; color: {mode_hex}; border-radius: 9px; "
            "padding: 2px 9px; font-size: 10px; font-weight: 700;"
        )

        # Position bottom HUD cleanly if map resized
        self._bot_hud.move(16, max(16, self.map_widget.height() - self._bot_hud.height() - 16))
        self.zoom_lbl.setText(f"{int(self.map_widget.zoom * 100)}% · Drag / Scroll")

        # KPI cards
        sat_hex = HEX_GOOD if sim.avg_satisfaction > 72 else (HEX_WARN if sim.avg_satisfaction > 45 else HEX_BAD)
        self.kpi_sat.setText(f"{sim.avg_satisfaction:.1f}%")
        self.kpi_sat.setStyleSheet(f"color: {sat_hex}; font-size: 22px; font-weight: 700;")
        self.kpi_sat_sub.setText(f"Peak Load {int(sim.peak_congestion * 100)}%")

        cur = sim.network.currency
        self.kpi_cost.setText(f"{cur}{int(sim.current_op_cost):,}")
        self.kpi_cost.setStyleSheet(f"color: {HEX_WARN}; font-size: 22px; font-weight: 700;")
        self.kpi_cost_sub.setText("per simulated hour")

        self.kpi_rev.setText(f"{cur}{int(sim.total_revenue):,}")
        self.kpi_rev.setStyleSheet("color: #FAFAFA; font-size: 22px; font-weight: 700;")
        self.kpi_rev_sub.setText(f"{cur}{sim.network.ticket_price:.2f} / rider")

        self.kpi_pax.setText(f"{sim.passengers_served:,}")
        self.kpi_pax.setStyleSheet("color: #FAFAFA; font-size: 22px; font-weight: 700;")
        self.kpi_pax_sub.setText(f"{len(sim.network.stations)} stations")

        # Charts & corridor bars
        self.chart_sat.set_data(sim.satisfaction_history)
        self.chart_cost.set_data(sim.cost_history)
        self.chart_cong.set_data(sim.congestion_history)
        self.chart_reward.set_data(sim.reward_history)
        self.corridor_widget.refresh()

        self.eps_lbl.setText(f"ε = {sim.agent.epsilon:.3f}")

        if len(sim.action_log) != self._last_log_count:
            self._last_log_count = len(sim.action_log)
            lines = list(reversed(list(sim.action_log)[-40:]))
            self.log_view.setPlainText("\n".join(lines) if lines else "No actions yet — enable AI.")
