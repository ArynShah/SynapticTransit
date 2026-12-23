"""Abstract interface shared by all transit frequency optimization agents."""

from abc import ABC, abstractmethod
from typing import Dict, List, Tuple

ACTION_LABELS = {0: "Hold", 1: "Add Train", 2: "Remove Train"}


class TransitAgent(ABC):
    name: str = "Base Agent"
    short_name: str = "BASE"
    epsilon: float = 0.0
    training_mode: bool = True

    @abstractmethod
    def get_action(self, obs: dict) -> int:
        """Select action in {0: WAIT, 1: ADD, 2: REM} for a line observation."""

    @abstractmethod
    def update(self, obs: dict, action: int, reward: float, next_obs: dict) -> None:
        """Learn from a transition (obs, action, reward, next_obs)."""

    def on_step(self) -> None:
        """Optional hook called once per AI decision cycle (e.g. epsilon decay)."""

    @abstractmethod
    def reset(self) -> None:
        """Reset learned weights / tables."""

    def get_strategy_rows(self, line_order: List[str]) -> List[Tuple[str, str, str, str, str]]:
        """Return rows of (period, line_id, own_status, xfer_status, action_label) for UI."""
        return []
