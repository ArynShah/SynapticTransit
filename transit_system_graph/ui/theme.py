"""Sleek neutral black + zinc-gray palette with native hinted font & anti-aliased shape rendering."""

import os
from typing import Dict, Optional, Tuple
import pygame
import pygame.gfxdraw

# --- Neutral Obsidian Black & Graphite Gray Palette (No Navy Blue) ---
COL_BG = (9, 9, 11)             # #09090B Pure obsidian canvas
COL_GRID_DOT = (29, 29, 32)     # #1D1D20 Subtle dot grid
COL_PANEL = (17, 17, 19)        # #111113 Elevated side panel
COL_CARD = (24, 24, 27)         # #18181B Card surface
COL_CARD_ALT = (14, 14, 16)     # #0E0E10 Recessed chart/log surface
COL_BORDER = (39, 39, 42)       # #27272A Crisp 1px hairline border
COL_BORDER_LIGHT = (63, 63, 70) # #3F3F46 Hover/active border
COL_CONTROL = (32, 32, 36)      # #202024 Button / track surface
COL_CONTROL_HOVER = (46, 46, 51)# #2E2E33 Hover surface

# Minimal Crisp Accents
COL_ACCENT = (228, 228, 231)      # #E4E4E7 Crisp zinc-white primary accent
COL_ACCENT_HOVER = (255, 255, 255)
COL_ACCENT_DIM = (42, 42, 46)
COL_AI = (196, 181, 253)          # Subtle lavender for AI status/chart
COL_AI_DIM = (46, 38, 64)
COL_GOOD = (34, 197, 94)          # Emerald flow
COL_WARN = (245, 158, 11)         # Amber load
COL_BAD = (239, 68, 68)           # Crimson congestion

# Typography
COL_TEXT = (250, 250, 250)        # #FAFAFA Primary text
COL_TEXT_DIM = (161, 161, 170)    # #A1A1AA Secondary labels
COL_TEXT_MUTED = (113, 113, 122)  # #71717A Captions

# Overlays / HUD
COL_OVERLAY_BG = (0, 0, 0, 210)
COL_HUD_BG = (17, 17, 19, 232)
COL_TOOLTIP_BG = (17, 17, 19, 246)


# --- Direct high-quality font file discovery (avoid faux-bold variable font smearing) ---
_SANS_PATHS = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/HelveticaNeue.ttc",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
_SANS_BOLD_PATHS = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/HelveticaNeue.ttc",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
_MONO_PATHS = [
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/SFNSMono.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
]


def _first_existing(paths) -> Optional[str]:
    for p in paths:
        if os.path.exists(p):
            return p
    return None


class _CrispFont:
    """Native FreeType-hinted font wrapper with surface caching (no blurry smoothscale downscale)."""

    def __init__(self, path: Optional[str], size: int, bold: bool = False):
        self.size_px = size
        if path:
            self._font = pygame.font.Font(path, size)
            if bold and "Bold" not in os.path.basename(path) and "Helvetica" not in os.path.basename(path):
                self._font.set_bold(True)
        else:
            self._font = pygame.font.SysFont("Arial", size, bold=bold)
        self._cache: Dict[Tuple[str, Tuple[int, ...]], pygame.Surface] = {}

    def render(self, text: str, antialias: bool, color) -> pygame.Surface:
        col_key = tuple(color[:3])
        key = (text, col_key)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        surf = self._font.render(text, True, col_key)
        if len(self._cache) > 800:
            self._cache.clear()
        self._cache[key] = surf
        return surf

    def size(self, text: str) -> Tuple[int, int]:
        return self._font.size(text)


class Fonts:
    _instance = None

    def __init__(self):
        pygame.font.init()
        sans_path = _first_existing(_SANS_PATHS)
        sans_bold_path = _first_existing(_SANS_BOLD_PATHS)
        mono_path = _first_existing(_MONO_PATHS)

        self.huge = _CrispFont(sans_bold_path, 38, bold=True)
        self.title = _CrispFont(sans_bold_path, 22, bold=True)
        self.kpi = _CrispFont(sans_bold_path, 24, bold=True)
        self.header = _CrispFont(sans_bold_path, 16, bold=True)
        self.ui = _CrispFont(sans_path, 14)
        self.bold = _CrispFont(sans_bold_path, 14, bold=True)
        self.small = _CrispFont(sans_path, 13)
        self.small_bold = _CrispFont(sans_bold_path, 12, bold=True)
        self.tiny = _CrispFont(sans_bold_path, 11, bold=True)
        self.mono = _CrispFont(mono_path, 12)


def get_fonts() -> Fonts:
    if Fonts._instance is None:
        Fonts._instance = Fonts()
    return Fonts._instance


# --- Anti-aliased shape drawing helpers ---
_RRECT_CACHE: Dict[tuple, pygame.Surface] = {}


def draw_rounded_rect_aa(
    surf: pygame.Surface,
    color,
    rect,
    radius: int = 8,
    border_color=None,
    border_w: int = 1,
):
    """Draw a smooth 2x supersampled rounded rectangle (cached for performance)."""
    r = pygame.Rect(rect)
    if r.w <= 0 or r.h <= 0:
        return
    c_key = tuple(color) if color is not None else None
    b_key = tuple(border_color) if border_color is not None else None
    key = (r.w, r.h, radius, c_key, b_key, border_w)
    cached = _RRECT_CACHE.get(key)
    if cached is None:
        ss = 2
        big = pygame.Surface((r.w * ss, r.h * ss), pygame.SRCALPHA)
        big_rect = pygame.Rect(0, 0, r.w * ss, r.h * ss)
        if color is not None:
            pygame.draw.rect(big, color, big_rect, border_radius=radius * ss)
        if border_color is not None and border_w > 0:
            pygame.draw.rect(big, border_color, big_rect, border_w * ss, border_radius=radius * ss)
        cached = pygame.transform.smoothscale(big, (r.w, r.h))
        if len(_RRECT_CACHE) > 250:
            _RRECT_CACHE.clear()
        _RRECT_CACHE[key] = cached
    surf.blit(cached, r.topleft)


def draw_circle_aa(surf: pygame.Surface, color, center: Tuple[float, float], radius: int):
    """Draw a smooth anti-aliased filled circle."""
    cx, cy = int(round(center[0])), int(round(center[1]))
    r = max(1, int(round(radius)))
    col = (int(color[0]), int(color[1]), int(color[2]))
    pygame.gfxdraw.filled_circle(surf, cx, cy, r, col)
    pygame.gfxdraw.aacircle(surf, cx, cy, r, col)


def draw_ring_aa(surf: pygame.Surface, color, center: Tuple[float, float], radius: int, thickness: int = 2):
    """Draw a smooth anti-aliased ring."""
    cx, cy = int(round(center[0])), int(round(center[1]))
    r = max(1, int(round(radius)))
    col = (int(color[0]), int(color[1]), int(color[2]))
    for i in range(max(1, thickness)):
        pygame.gfxdraw.aacircle(surf, cx, cy, max(1, r - i), col)


def lerp_color(c1, c2, t: float):
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def congestion_color(ratio: float):
    """Smooth emerald -> amber -> crimson gradient for segment load ratio."""
    if ratio <= 0.55:
        return lerp_color(COL_GOOD, COL_WARN, ratio / 0.55 * 0.35)
    elif ratio <= 0.95:
        t = (ratio - 0.55) / 0.40
        return lerp_color(COL_GOOD, COL_WARN, 0.35 + 0.65 * t)
    else:
        t = min(1.0, (ratio - 0.95) / 0.45)
        return lerp_color(COL_WARN, COL_BAD, t)
