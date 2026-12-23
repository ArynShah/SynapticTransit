"""Factored per-line tabular Q-learning agent with epsilon decay."""

from collections import defaultdict
import random
from typing import Dict, List, Tuple

from agents.base import ACTION_LABELS, TransitAgent

PERIOD_LABELS = {
    "MORN": "Morning Rush",
    "NOON": "Midday",
    "EVE": "Evening Rush",
    "OFF": "Off-Peak",
    "NIGHT": "Night",
}


def bucket_congestion(ratio: float) -> str:
    if ratio >= 0.95:
        return "HIGH"
    elif ratio >= 0.55:
        return "MED"
    return "LOW"


class FactoredQLearningAgent(TransitAgent):
    """Independent Q-head per line (scales seamlessly from 1-line ION to 20+ line NYC)."""

    name = "Factored Q-Learning"
    short_name = "Q-Learn"

    def __init__(
        self,
        alpha: float = 0.15,
        gamma: float = 0.90,
        epsilon_start: float = 0.35,
        epsilon_min: float = 0.05,
        epsilon_decay: float = 0.992,
    ):
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon_start = epsilon_start
        self.epsilon = epsilon_start
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay
        self.training_mode = True
        self.actions = (0, 1, 2)  # WAIT, ADD, REM
        self.q_table: Dict[Tuple[tuple, int], float] = defaultdict(float)

    def _encode_state(self, obs: dict) -> tuple:
        return (
            obs["line_id"],
            obs["period"],
            bucket_congestion(obs["ratio"]),
            bucket_congestion(obs["transfer_ratio"]),
        )

    def get_action(self, obs: dict) -> int:
        state = self._encode_state(obs)
        if self.training_mode and random.random() < self.epsilon:
            return random.choice(self.actions)
        q_values = [self.q_table[(state, a)] for a in self.actions]
        max_q = max(q_values)
        best = [a for a, q in zip(self.actions, q_values) if q == max_q]
        return random.choice(best)

    def update(self, obs: dict, action: int, reward: float, next_obs: dict) -> None:
        if not self.training_mode:
            return
        s = self._encode_state(obs)
        ns = self._encode_state(next_obs)
        current_q = self.q_table[(s, action)]
        next_max_q = max(self.q_table[(ns, a)] for a in self.actions)
        self.q_table[(s, action)] = current_q + self.alpha * (reward + self.gamma * next_max_q - current_q)

    def on_step(self) -> None:
        if self.training_mode and self.epsilon > self.epsilon_min:
            self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)

    def reset(self) -> None:
        self.q_table.clear()
        self.epsilon = self.epsilon_start

    def get_strategy_rows(self, line_order: List[str]) -> List[Tuple[str, str, str, str, str]]:
        grouped: Dict[tuple, List[Tuple[int, float]]] = defaultdict(list)
        for (state, action), q_val in self.q_table.items():
            grouped[state].append((action, q_val))
        sorted_states = sorted(
            grouped.keys(),
            key=lambda st: max(q for _, q in grouped[st]),
            reverse=True,
        )
        rows = []
        for state in sorted_states[:14]:
            lid, period, own_b, xfer_b = state
            best_act, _ = max(grouped[state], key=lambda pair: pair[1])
            rows.append((
                PERIOD_LABELS.get(period, period),
                lid,
                own_b,
                xfer_b,
                ACTION_LABELS.get(best_act, str(best_act)),
            ))
        return rows
