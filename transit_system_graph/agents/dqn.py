"""Optional PyTorch Deep Q-Network (DQN) agent operating on continuous line state vectors."""

from collections import deque
import random
from typing import List, Tuple

from agents.base import ACTION_LABELS, TransitAgent

try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False


if HAS_TORCH:
    class _QNetwork(nn.Module):
        def __init__(self, state_dim: int = 6, action_dim: int = 3, hidden: int = 64):
            super().__init__()
            self.net = nn.Sequential(
                nn.Linear(state_dim, hidden),
                nn.ReLU(),
                nn.Linear(hidden, hidden),
                nn.ReLU(),
                nn.Linear(hidden, action_dim),
            )

        def forward(self, x):
            return self.net(x)


class PyTorchDQNAgent(TransitAgent):
    """Shared-weight DQN with replay buffer and target network across all transit lines."""

    name = "PyTorch DQN"
    short_name = "DQN"

    def __init__(
        self,
        state_dim: int = 6,
        action_dim: int = 3,
        lr: float = 1e-3,
        gamma: float = 0.90,
        epsilon_start: float = 0.40,
        epsilon_min: float = 0.05,
        epsilon_decay: float = 0.990,
        batch_size: int = 32,
        buffer_size: int = 4000,
        target_sync_every: int = 40,
    ):
        if not HAS_TORCH:
            raise RuntimeError("PyTorch is not installed. Run: pip install torch")
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.lr = lr
        self.gamma = gamma
        self.epsilon_start = epsilon_start
        self.epsilon = epsilon_start
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay
        self.batch_size = batch_size
        self.buffer_size = buffer_size
        self.target_sync_every = target_sync_every
        self.training_mode = True

        self.device = torch.device("cpu")
        self.policy_net = _QNetwork(state_dim, action_dim).to(self.device)
        self.target_net = _QNetwork(state_dim, action_dim).to(self.device)
        self.target_net.load_state_dict(self.policy_net.state_dict())
        self.target_net.eval()

        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=lr)
        self.loss_fn = nn.SmoothL1Loss()
        self.replay = deque(maxlen=buffer_size)
        self._updates = 0
        self.last_loss = 0.0

    def get_action(self, obs: dict) -> int:
        if self.training_mode and random.random() < self.epsilon:
            return random.randrange(self.action_dim)
        state = torch.tensor(obs["vec"], dtype=torch.float32, device=self.device).unsqueeze(0)
        with torch.no_grad():
            q_vals = self.policy_net(state)
        return int(torch.argmax(q_vals, dim=1).item())

    def update(self, obs: dict, action: int, reward: float, next_obs: dict) -> None:
        if not self.training_mode:
            return
        self.replay.append((obs["vec"], action, float(reward), next_obs["vec"]))
        if len(self.replay) < self.batch_size:
            return

        batch = random.sample(self.replay, self.batch_size)
        states = torch.tensor([b[0] for b in batch], dtype=torch.float32, device=self.device)
        actions = torch.tensor([b[1] for b in batch], dtype=torch.long, device=self.device).unsqueeze(1)
        rewards = torch.tensor([b[2] for b in batch], dtype=torch.float32, device=self.device)
        next_states = torch.tensor([b[3] for b in batch], dtype=torch.float32, device=self.device)

        q_pred = self.policy_net(states).gather(1, actions).squeeze(1)
        with torch.no_grad():
            next_max = self.target_net(next_states).max(1)[0]
            q_target = rewards + self.gamma * next_max

        loss = self.loss_fn(q_pred, q_target)
        self.optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(self.policy_net.parameters(), 2.0)
        self.optimizer.step()
        self.last_loss = float(loss.item())

        self._updates += 1
        if self._updates % self.target_sync_every == 0:
            self.target_net.load_state_dict(self.policy_net.state_dict())

    def on_step(self) -> None:
        if self.training_mode and self.epsilon > self.epsilon_min:
            self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)

    def reset(self) -> None:
        self.policy_net = _QNetwork(self.state_dim, self.action_dim).to(self.device)
        self.target_net = _QNetwork(self.state_dim, self.action_dim).to(self.device)
        self.target_net.load_state_dict(self.policy_net.state_dict())
        self.target_net.eval()
        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=self.lr)
        self.replay.clear()
        self._updates = 0
        self.last_loss = 0.0
        self.epsilon = self.epsilon_start

    def get_strategy_rows(self, line_order: List[str]) -> List[Tuple[str, str, str, str, str]]:
        """Probe the learned policy across canonical rush/off-peak scenarios."""
        import math

        scenarios = [
            ("Morning Rush", 8.0, 0.25, "LOW", 0.25, "LOW"),
            ("Morning Rush", 8.0, 0.75, "MED", 0.65, "MED"),
            ("Morning Rush", 8.0, 1.35, "HIGH", 1.10, "HIGH"),
            ("Midday", 12.5, 0.55, "MED", 0.50, "LOW"),
            ("Evening Rush", 17.5, 1.25, "HIGH", 0.90, "MED"),
            ("Off-Peak", 15.0, 0.30, "LOW", 0.30, "LOW"),
            ("Night", 23.5, 0.15, "LOW", 0.15, "LOW"),
        ]
        rows = []
        lid_label = line_order[0] if line_order else "ALL"
        for label, hour, own_r, own_b, xfer_r, xfer_b in scenarios:
            vec = [
                math.sin(2 * math.pi * hour / 24.0),
                math.cos(2 * math.pi * hour / 24.0),
                min(own_r, 2.5) / 2.5,
                min(xfer_r, 2.5) / 2.5,
                (3.0 - 1.0) / 9.0,
                0.5,
            ]
            t = torch.tensor(vec, dtype=torch.float32, device=self.device).unsqueeze(0)
            with torch.no_grad():
                act = int(torch.argmax(self.policy_net(t), dim=1).item())
            rows.append((label, f"*{lid_label}*", own_b, xfer_b, ACTION_LABELS.get(act, str(act))))
        return rows
