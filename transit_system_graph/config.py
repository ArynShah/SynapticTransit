"""Application configuration and simulation constants."""

import os
import sys

APP_TITLE = "SynapticTransit — Transit Optimization Studio"
FPS = 60

# Default simulation parameters
DEFAULT_CAPACITY = 150
COST_PER_VEHICLE = 100
TICKET_PRICE = 3.25

# Satisfaction weights
W_WAIT = 0.4
W_CROWD = 0.4
W_SPEED = 0.2

# Fixed simulation timestep (in simulated minutes per tick)
SIM_TICK_MINUTES = 0.5
MAX_TICKS_PER_FRAME = 20


def resource_path(relative_path: str) -> str:
    """Resolve absolute path to a resource in dev or PyInstaller builds."""
    try:
        base_path = sys._MEIPASS  # type: ignore[attr-defined]
    except Exception:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


def systems_dir() -> str:
    """Return path to the directory containing transit system JSON configs."""
    return resource_path(os.path.join("data", "systems"))
