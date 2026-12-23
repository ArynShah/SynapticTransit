"""Decoupled fixed-timestep transit simulation engine."""

from collections import deque
import math
import random
from typing import Dict, List, Optional, Tuple
import networkx as nx

from config import MAX_TICKS_PER_FRAME, SIM_TICK_MINUTES, W_CROWD, W_SPEED, W_WAIT
from core.network import Edge, TransitNetwork
from core.reporter import DailyReporter


class TransitSim:
    def __init__(self, network: TransitNetwork, agent):
        self.network = network
        self.agent = agent
        self.reporter = DailyReporter()

        # Precompute all-pairs shortest paths once per network for fast ticking
        self._shortest_paths = dict(nx.all_pairs_shortest_path(network.graph))

        # Simulation state
        self.time = 5.0  # Decimal hours (5:00 AM)
        self.day = 1
        self._tick_accum = 0.0
        self._ticks_since_ai = 0
        self._ai_interval_ticks = 30  # Every 15 simulated minutes

        self.vehicles: Dict[Edge, int] = {e: 2 for e in network.edges}
        self.passenger_load: Dict[Edge, float] = {e: 0.0 for e in network.edges}

        # Telemetry histories
        self.satisfaction_history = deque(maxlen=220)
        self.cost_history = deque(maxlen=220)
        self.congestion_history = deque(maxlen=220)
        self.reward_history = deque(maxlen=220)
        self.action_log = deque(maxlen=80)
        self.log_scroll = 0

        self.passengers_served = 0
        self.total_revenue = 0.0

        # Parameters (editable via UI)
        self.base_spawn_rate = network.base_spawn_rate
        self.vehicle_capacity = network.default_capacity
        self.time_speed = 1.0
        self.ai_balance = 0.5  # 0.0 = pure cost, 1.0 = pure satisfaction
        self.ai_enabled = False
        self.paused = False

        self.current_reward = 0.0
        self.cost_score = 0.0
        self.peak_congestion = 0.0
        self.avg_satisfaction = 100.0
        self.current_op_cost = 0.0
        self.max_possible_cost = max(1.0, len(network.edges) * 10 * network.cost_per_vehicle)

        # Agent transition tracking
        self._last_obs: Dict[str, dict] = {}
        self._last_actions: Dict[str, int] = {}

        # Per-line cached metrics for UI
        self.line_metrics: Dict[str, dict] = {}
        self._update_metrics(record_history=True)

    def set_agent(self, agent):
        self.agent = agent
        self._last_obs = {}
        self._last_actions = {}
        self.action_log.append(f"SYS: Switched to {agent.name}")

    def switch_network(self, network: TransitNetwork):
        self.network = network
        self._shortest_paths = dict(nx.all_pairs_shortest_path(network.graph))
        self.time = 5.0
        self.day = 1
        self._tick_accum = 0.0
        self._ticks_since_ai = 0
        self.vehicles = {e: 2 for e in network.edges}
        self.passenger_load = {e: 0.0 for e in network.edges}
        self.satisfaction_history.clear()
        self.cost_history.clear()
        self.congestion_history.clear()
        self.reward_history.clear()
        self.action_log.clear()
        self.passengers_served = 0
        self.total_revenue = 0.0
        self.base_spawn_rate = network.base_spawn_rate
        self.vehicle_capacity = network.default_capacity
        self.max_possible_cost = max(1.0, len(network.edges) * 10 * network.cost_per_vehicle)
        self._last_obs = {}
        self._last_actions = {}
        self.reporter.reset()
        self.agent.reset()
        self.action_log.append(f"SYS: Loaded {network.name}")
        self._update_metrics(record_history=True)

    def get_demand_profile(self) -> Tuple[float, str]:
        h = self.time % 24
        if 7 <= h < 10:
            return 3.0, "INBOUND"
        elif 11 <= h < 14:
            return 1.5, "MIXED"
        elif 16 <= h < 19:
            return 3.0, "OUTBOUND"
        elif 22 <= h or h < 5:
            return 0.25, "NIGHT"
        return 0.85, "OFF-PEAK"

    def get_period_code(self) -> str:
        h = self.time % 24
        if 7 <= h < 10:
            return "MORN"
        elif 11 <= h < 14:
            return "NOON"
        elif 16 <= h < 19:
            return "EVE"
        elif 22 <= h or h < 5:
            return "NIGHT"
        return "OFF"

    def _compute_line_stats(self):
        stats: Dict[str, dict] = {}
        for lid in self.network.line_order:
            line_edges = self.network.lines[lid].edges
            if not line_edges:
                stats[lid] = {"ratio": 0.0, "avg_vehicles": 2.0, "total_load": 0.0, "total_cap": 1.0}
                continue
            total_load = sum(self.passenger_load[e] for e in line_edges)
            total_cap = sum(max(1, self.vehicles[e]) * self.vehicle_capacity for e in line_edges)
            avg_veh = sum(self.vehicles[e] for e in line_edges) / len(line_edges)
            stats[lid] = {
                "ratio": total_load / total_cap if total_cap > 0 else 0.0,
                "avg_vehicles": avg_veh,
                "total_load": total_load,
                "total_cap": total_cap,
            }
        return stats

    def _build_line_observations(self) -> Dict[str, dict]:
        stats = self._compute_line_stats()
        period = self.get_period_code()
        hour = self.time % 24
        sin_h = math.sin(2 * math.pi * hour / 24.0)
        cos_h = math.cos(2 * math.pi * hour / 24.0)
        obs: Dict[str, dict] = {}

        for lid in self.network.line_order:
            own = stats[lid]
            other_ratios = [stats[o]["ratio"] for o in self.network.line_order if o != lid]
            transfer_ratio = max(other_ratios) if other_ratios else own["ratio"]
            obs[lid] = {
                "period": period,
                "line_id": lid,
                "ratio": own["ratio"],
                "transfer_ratio": transfer_ratio,
                "avg_vehicles": own["avg_vehicles"],
                "vec": [
                    sin_h,
                    cos_h,
                    min(own["ratio"], 2.5) / 2.5,
                    min(transfer_ratio, 2.5) / 2.5,
                    (own["avg_vehicles"] - 1.0) / 9.0,
                    self.ai_balance,
                ],
            }
        return obs

    def _spawn_passengers_tick(self) -> int:
        mult, mode = self.get_demand_profile()
        # Per fixed 0.5-minute tick (scaled cleanly from base_spawn_rate per ~10 sim mins)
        expected = self.base_spawn_rate * mult * (SIM_TICK_MINUTES / 10.0)
        count = int(expected) + (1 if random.random() < (expected - int(expected)) else 0)
        if count <= 0:
            # Gentle decay even when no new passengers spawn
            for e in self.network.edges:
                self.passenger_load[e] *= 0.94
            return 0

        new_load: Dict[Edge, float] = {}
        net = self.network
        for _ in range(count):
            if mode == "INBOUND":
                start = random.choice(net.suburb_nodes)
                end = random.choice(net.core_nodes) if random.random() < 0.7 else random.choice(net.downtown_nodes)
            elif mode == "OUTBOUND":
                start = random.choice(net.core_nodes) if random.random() < 0.7 else random.choice(net.downtown_nodes)
                end = random.choice(net.suburb_nodes)
            else:
                start = random.choice(net.stations)
                end = random.choice(net.stations)

            if start == end:
                continue

            path = self._shortest_paths.get(start, {}).get(end)
            if not path:
                continue
            for i in range(len(path) - 1):
                seg: Edge = tuple(sorted((path[i], path[i + 1])))
                new_load[seg] = new_load.get(seg, 0.0) + 1.0

        # Smooth exponential decay independent of frame rate or time_speed
        decay = 0.94
        for e in net.edges:
            self.passenger_load[e] = self.passenger_load[e] * decay + new_load.get(e, 0.0) * 1.4
        return count

    def _apply_line_action(self, lid: str, action_idx: int):
        # action_idx: 0 = WAIT, 1 = ADD, 2 = REM
        if action_idx == 0:
            return
        delta = 1 if action_idx == 1 else -1
        target_edges = self.network.lines[lid].edges
        changed = False
        for e in target_edges:
            old_v = self.vehicles[e]
            new_v = max(1, min(10, old_v + delta))
            if new_v != old_v:
                self.vehicles[e] = new_v
                changed = True
        if changed:
            verb = "ADD" if delta > 0 else "REM"
            self.action_log.append(f"AI: {verb} {lid} -> {self.vehicles[target_edges[0]]}x")
            self.log_scroll = 0

    def _update_metrics(self, record_history: bool = True):
        total_sat = 0.0
        peak_cong = 0.0
        current_op_cost = 0.0
        edges = self.network.edges
        n_edges = max(1, len(edges))

        for e in edges:
            n_veh = max(1, self.vehicles[e])
            load = self.passenger_load[e]
            cap = n_veh * max(1, self.vehicle_capacity)
            crowd_ratio = load / cap
            if crowd_ratio > peak_cong:
                peak_cong = crowd_ratio
            crowd_score = max(0.0, 1.0 - (crowd_ratio / 1.5))
            avg_wait = 15.0 / n_veh
            wait_score = max(0.0, 1.0 - (avg_wait / 20.0))
            total_sat += (W_CROWD * crowd_score) + (W_WAIT * wait_score) + (W_SPEED * 1.0)
            current_op_cost += n_veh * self.network.cost_per_vehicle

        avg_sat = (total_sat / n_edges) * 100.0
        raw_cost_score = 100.0 * (1.0 - (current_op_cost / self.max_possible_cost))
        raw_cost_score = max(0.0, min(100.0, raw_cost_score))
        reward = avg_sat * self.ai_balance + raw_cost_score * (1.0 - self.ai_balance)

        self.avg_satisfaction = avg_sat
        self.current_op_cost = current_op_cost
        self.peak_congestion = peak_cong
        self.cost_score = raw_cost_score
        self.current_reward = reward
        self.line_metrics = self._compute_line_stats()

        if record_history:
            self.satisfaction_history.append(avg_sat)
            self.cost_history.append(current_op_cost)
            self.congestion_history.append(peak_cong * 100.0)
            self.reward_history.append(reward)
            self.reporter.log_step(avg_sat, current_op_cost, peak_cong)

    def _ai_step(self):
        if not self.ai_enabled:
            return
        obs_by_line = self._build_line_observations()
        # Update previous transitions with current line-aware reward
        if self._last_obs and self._last_actions:
            for lid, next_obs in obs_by_line.items():
                if lid not in self._last_obs or lid not in self._last_actions:
                    continue
                # Blend global reward with line-specific congestion penalty for faster credit assignment
                line_ratio = next_obs["ratio"]
                line_sat = max(0.0, 1.0 - (line_ratio / 1.5)) * 100.0
                line_cost = 100.0 * (1.0 - (next_obs["avg_vehicles"] / 10.0))
                line_reward = line_sat * self.ai_balance + line_cost * (1.0 - self.ai_balance)
                combined_reward = 0.5 * self.current_reward + 0.5 * line_reward
                self.agent.update(self._last_obs[lid], self._last_actions[lid], combined_reward / 100.0, next_obs)

        actions: Dict[str, int] = {}
        for lid, obs in obs_by_line.items():
            act = self.agent.get_action(obs)
            actions[lid] = act
            self._apply_line_action(lid, act)

        self.agent.on_step()
        self._last_obs = obs_by_line
        self._last_actions = actions

    def step(self, dt: float):
        if self.paused:
            return
        # Accumulate simulated minutes cleanly; 1.0x speed ~= 15 sim min / real sec
        sim_minutes = dt * 15.0 * self.time_speed
        self._tick_accum += sim_minutes
        ticks = 0
        while self._tick_accum >= SIM_TICK_MINUTES and ticks < MAX_TICKS_PER_FRAME:
            self._tick_accum -= SIM_TICK_MINUTES
            ticks += 1
            prev_day = int(self.time / 24.0)
            self.time += SIM_TICK_MINUTES / 60.0
            new_day = int(self.time / 24.0)

            new_pax = self._spawn_passengers_tick()
            self.passengers_served += new_pax
            self.total_revenue += new_pax * self.network.ticket_price

            self._ticks_since_ai += 1
            if self._ticks_since_ai >= self._ai_interval_ticks:
                self._ticks_since_ai = 0
                self._update_metrics(record_history=True)
                self._ai_step()

            if new_day > prev_day:
                self.day += 1
                self.reporter.generate_report(
                    self.day - 1,
                    self.ai_balance,
                    self.network.name,
                    self.agent.name,
                )

        if ticks > 0:
            self._update_metrics(record_history=False)

    def get_network_state_snapshot(self):
        return {
            "time": self.time,
            "day": self.day,
            "avg_satisfaction": self.avg_satisfaction,
            "cost": self.current_op_cost,
            "peak_congestion": self.peak_congestion,
            "reward": self.current_reward,
        }
