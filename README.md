# SynapticTransit

**Multi-system reinforcement learning environment for real-time urban rail headway optimization.**

SynapticTransit models urban transit networks as weighted graphs driven by non-stationary origin–destination (OD) demand, exposing a decoupled fixed-timestep simulation loop to interchangeable RL control policies — **Factored Tabular Q-Learning** and a **shared-weight PyTorch Deep Q-Network (DQN)** — paired with a pure-vector schematic visualizer.

---

## Problem Formulation

Fixed train schedules systematically misallocate rolling stock across asymmetric peak/off-peak demand regimes. SynapticTransit frames dynamic line-frequency control as a **multi-objective Markov Decision Process (MDP)** parameterized by an operator preference weight $\lambda \in [0, 1]$ (`Optimization Goal`):

- **Graph Topology**: $G = (V, E)$ where vertices $V$ represent stations labeled by urban zone (`core`, `downtown`, `suburb`) and edges $E$ represent track segments assigned to one or more line topologies $L_k \subseteq E$. Interchanges emerge naturally wherever $| \{k : v \in L_k\} | \ge 2$.
- **Demand Process**: Time-varying OD sampling with directional rush regimes (`INBOUND` 07:00–10:00, `MIXED` 11:00–14:00, `OUTBOUND` 16:00–19:00, `OFF-PEAK`, and `NIGHT`), routed over precomputed all-pairs shortest paths via NetworkX.
- **State Space** (per line $L_k$):
  - *Tabular (Factored Q-Learning)*: $(\text{period}, \text{bucket}(r_k), \text{bucket}(r_{\text{xfer}}))$ where $r_k$ is line load/capacity ratio and $r_{\text{xfer}} = \max_{j \ne k} r_j$ captures transfer pressure from intersecting corridors.
  - *Continuous (PyTorch DQN)*:
    $$s_k = \left[\sin\!\left(\tfrac{2\pi h}{24}\right),\; \cos\!\left(\tfrac{2\pi h}{24}\right),\; \frac{\min(r_k, 2.5)}{2.5},\; \frac{\min(r_{\text{xfer}}, 2.5)}{2.5},\; \frac{\bar{v}_k - 1}{9},\; \lambda\right] \in \mathbb{R}^6$$
    Cyclical clock encoding avoids midnight discontinuities; conditioning on $\lambda$ enables real-time policy steering between cost minimization and rider satisfaction.
- **Action Space**: Per-line discrete headway adjustments $a_k \in \{\text{HOLD}, \text{ADD}, \text{REMOVE}\}$, clamped to $[1, 10]$ vehicles per segment.
- **Reward Signal**:
  $$R_t = \lambda \cdot S_t + (1 - \lambda) \cdot C_t$$
  combining normalized rider satisfaction $S_t$ (weighted crowding ratio, mean headway wait proxy, and traversal speed) with normalized fleet cost efficiency $C_t$. During policy updates, global network reward is blended 50/50 with line-local reward to improve credit assignment across independent corridors.

---

## RL Control Backends

Both agents implement a shared abstract interface (`agents/base.py`) and can be hot-swapped live inside the UI without restarting the simulation:

| Agent | Implementation | State Representation | Exploration | Key Properties |
|---|---|---|---|---|
| **Factored Q-Learning** | `agents/q_learning.py` | Discrete tuple per line | $\varepsilon$-greedy with exponential decay ($0.35 \to 0.05$) | Independent per-line Q-heads avoid joint-action blowup ($O(\|L\|)$ vs $O(3^{\|L\|})$) |
| **PyTorch DQN** | `agents/dqn.py` | Continuous $\mathbb{R}^6$ vector | $\varepsilon$-greedy with exponential decay ($0.40 \to 0.05$) | Shared-weight 2-layer MLP (`6 → 64 → 64 → 3`), Huber loss (`SmoothL1Loss`), gradient clipping, replay buffer (`4,000`), periodic target network sync (`40` steps) |

Because both controllers act at the **line level** using normalized observations, learned policies generalize structurally across systems of different sizes — from a single-line light rail corridor (**GRT ION**) to a multi-line heavy rail network (**TTC**).

---

## Architecture

```text
transit_system_graph/
├── app.py                 # Launcher shim (delegates to main.py)
├── main.py                # PySide6 (Qt 6) HiDPI application entry point
├── config.py              # Simulation constants, timestep parameters, resource paths
├── core/
│   ├── network.py         # JSON -> NetworkX graph, line topology, automatic interchange detection
│   ├── simulation.py      # Fixed-timestep accumulator, OD demand generator, MDP step loop
│   └── reporter.py        # Local deterministic daily telemetry aggregator (no external APIs)
├── agents/
│   ├── base.py            # Abstract TransitAgent interface
│   ├── q_learning.py      # Factored per-line tabular Q-learning with ε-decay
│   └── dqn.py             # Shared-weight PyTorch DQN with replay buffer & target network
├── ui_qt/
│   ├── theme.py           # Neutral obsidian/zinc palette & Qt stylesheet (QSS)
│   ├── map_widget.py      # Native Retina QPainter schematic renderer, Bézier bends, pan/zoom, animated trains
│   ├── chart_widget.py    # Crisp HiDPI area-filled telemetry charts
│   ├── corridor_widget.py # Per-line load & headway health bars
│   ├── dialogs.py         # Strategy Insights policy table & daily telemetry report dialogs
│   └── main_window.py     # Control-room layout, floating HUD & telemetry tabs
└── data/systems/
    ├── ttc.json           # Toronto TTC (Lines 1, 2, 4, 6 — 87 stations, 87 edges, 5 interchanges)
    └── grt_ion.json       # Waterloo Region GRT ION LRT (301 — 18 stations, 17 edges)
```

---

## Engineering Design Notes

- **Fixed-Timestep Simulation**: Simulation time advances via a fixed `0.5`-minute tick accumulator (`core/simulation.py`). Scaling `Time Scale` from `0.5×` to `5.0×` executes more uniform ticks rather than multiplying per-frame passenger spawns, preserving consistent load dynamics across frame rates and playback speeds.
- **Data-Driven Multi-System Schema**: Network topology, station zones, schematic coordinates, Bézier curve controls, fare prices, and fleet costs live entirely in `data/systems/*.json`. Edge-to-line membership and interchange detection are derived automatically at load time — adding a new city (e.g., NYC Subway) requires only dropping a new JSON file into `data/systems/`.
- **Zero External API Dependencies**: Daily performance briefings are computed locally and deterministically from accumulated simulation telemetry. No API keys, tokens, or network requests are required.
- **Native Retina / HiDPI Rendering**: Migrated from Pygame to **PySide6 (Qt 6)** with `PassThrough` HiDPI scaling and anti-aliased `QPainter` vector rendering for razor-sharp typography, hairline borders, smooth curves, and immediate native window focus on macOS and Windows.
- **Cross-Platform Releases**: Push a `v*` tag to trigger `.github/workflows/release.yml`, which builds and attaches both **macOS (`.app` zip)** and **Windows (`.exe`)** release artifacts via PyInstaller.

---

## Quick Start

### Requirements
- Python 3.9+
- `PySide6`, `networkx`, `numpy`, `torch`

### Install & Run
```bash
pip install PySide6 networkx numpy torch
python3 transit_system_graph/app.py
```

### Controls
| Input | Action |
|---|---|
| Drag on map | Pan camera |
| Scroll on map | Zoom toward cursor |
| `R` | Reset map view |
| `SPACE` | Pause / resume simulation |

---

## Adding a New Transit System

Create a new file `transit_system_graph/data/systems/<id>.json` following this schema — it is automatically discovered in the in-app selector on launch:

```json
{
  "id": "example_rail",
  "name": "Example Rail",
  "city": "Metropolis",
  "currency": "$",
  "ticket_price": 3.50,
  "cost_per_vehicle": 95,
  "default_capacity": 160,
  "base_spawn_rate": 40,
  "stations": {
    "North Term": { "pos": [200, 100], "zone": "suburb" },
    "Central":    { "pos": [200, 300], "zone": "core" },
    "South Term": { "pos": [200, 500], "zone": "suburb" }
  },
  "lines": [
    {
      "id": "L1",
      "name": "Line 1 Express",
      "short": "1",
      "color": "#38BDF8",
      "stations": ["North Term", "Central", "South Term"],
      "curves": []
    }
  ]
}
```
