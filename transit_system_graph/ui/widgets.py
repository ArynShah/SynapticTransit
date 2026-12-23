"""Smooth anti-aliased Pygame UI widgets in sleek black + graphite gray."""

from typing import Callable, List, Tuple
import pygame

from ui.theme import (
    COL_ACCENT,
    COL_BORDER,
    COL_BORDER_LIGHT,
    COL_CARD,
    COL_CONTROL,
    COL_CONTROL_HOVER,
    COL_TEXT,
    COL_TEXT_DIM,
    COL_TEXT_MUTED,
    draw_circle_aa,
    draw_rounded_rect_aa,
    get_fonts,
)


class Button:
    def __init__(
        self,
        rect: Tuple[int, int, int, int],
        text: str,
        callback: Callable,
        bg=COL_CONTROL,
        hover_bg=COL_CONTROL_HOVER,
        fg=COL_TEXT,
        border=COL_BORDER_LIGHT,
        radius: int = 8,
    ):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.callback = callback
        self.bg = bg
        self.hover_bg = hover_bg
        self.fg = fg
        self.border = border
        self.radius = radius
        self.hover = False
        self.enabled = True

    def draw(self, surf: pygame.Surface, scroll_y: int = 0):
        r = self.rect.move(0, -scroll_y)
        col = self.hover_bg if (self.hover and self.enabled) else self.bg
        if not self.enabled:
            col = (24, 24, 27)
        bcol = (95, 95, 105) if (self.hover and self.enabled) else self.border
        draw_rounded_rect_aa(surf, col, r, self.radius, border_color=bcol, border_w=1)
        fonts = get_fonts()
        txt_col = self.fg if self.enabled else COL_TEXT_MUTED
        lbl = fonts.small_bold.render(self.text, True, txt_col)
        surf.blit(lbl, (r.centerx - lbl.get_width() // 2, r.centery - lbl.get_height() // 2))

    def handle_event(self, event: pygame.event.Event, scroll_y: int = 0) -> bool:
        r = self.rect.move(0, -scroll_y)
        if event.type == pygame.MOUSEMOTION:
            self.hover = r.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.enabled and r.collidepoint(event.pos):
                self.callback()
                return True
        return False


class ToggleSwitch:
    def __init__(self, x: int, y: int, label: str, value: bool, callback: Callable[[bool], None]):
        self.pos = (x, y)
        self.w = 42
        self.h = 22
        self.label = label
        self.value = value
        self.callback = callback
        self.total_w = 240

    def _switch_rect(self, scroll_y: int = 0) -> pygame.Rect:
        return pygame.Rect(self.pos[0] + self.total_w - self.w, self.pos[1] - scroll_y, self.w, self.h)

    def draw(self, surf: pygame.Surface, width: int, scroll_y: int = 0):
        self.total_w = width
        fonts = get_fonts()
        lbl = fonts.ui.render(self.label, True, COL_TEXT)
        surf.blit(lbl, (self.pos[0], self.pos[1] - scroll_y + 3))

        r = self._switch_rect(scroll_y)
        track_col = COL_ACCENT if self.value else COL_CONTROL
        bcol = None if self.value else COL_BORDER_LIGHT
        draw_rounded_rect_aa(surf, track_col, r, r.h // 2, border_color=bcol, border_w=1)
        knob_x = r.right - 11 if self.value else r.x + 11
        knob_col = (14, 14, 16) if self.value else COL_TEXT
        draw_circle_aa(surf, knob_col, (knob_x, r.centery), 8)

    def handle_event(self, event: pygame.event.Event, scroll_y: int = 0) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            row_rect = pygame.Rect(self.pos[0], self.pos[1] - scroll_y - 2, self.total_w, self.h + 4)
            if row_rect.collidepoint(event.pos):
                self.value = not self.value
                self.callback(self.value)
                return True
        return False


class Slider:
    def __init__(
        self,
        min_val: float,
        max_val: float,
        val: float,
        label: str,
        is_int: bool = True,
        suffix: str = "",
        accent=COL_ACCENT,
        left_hint: str = "",
        right_hint: str = "",
    ):
        self.rect = pygame.Rect(0, 0, 200, 6)
        self.min = float(min_val)
        self.max = float(max_val)
        self.val = float(val)
        self.label = label
        self.is_int = is_int
        self.suffix = suffix
        self.accent = accent
        self.left_hint = left_hint
        self.right_hint = right_hint
        self.dragging = False

    def _ratio(self) -> float:
        if self.max <= self.min:
            return 0.0
        return max(0.0, min(1.0, (self.val - self.min) / (self.max - self.min)))

    def _set_from_x(self, px: float):
        rel = max(0.0, min(1.0, (px - self.rect.x) / max(1, self.rect.w)))
        raw = self.min + rel * (self.max - self.min)
        self.val = float(round(raw)) if self.is_int else raw

    def draw(self, surf: pygame.Surface, scroll_y: int = 0):
        fonts = get_fonts()
        r = self.rect.move(0, -scroll_y)
        if self.label:
            lbl = fonts.small_bold.render(self.label, True, COL_TEXT_DIM)
            surf.blit(lbl, (r.x, r.y - 22))
            v_str = f"{int(round(self.val))}{self.suffix}" if self.is_int else f"{self.val:.2f}{self.suffix}"
            vs = fonts.small_bold.render(v_str, True, self.accent)
            surf.blit(vs, (r.right - vs.get_width(), r.y - 22))

        draw_rounded_rect_aa(surf, COL_CONTROL_HOVER, r, 3)
        fill_w = int(self._ratio() * r.w)
        if fill_w > 3:
            draw_rounded_rect_aa(surf, self.accent, (r.x, r.y, fill_w, r.h), 3)

        hx = r.x + fill_w
        hy = r.centery
        draw_circle_aa(surf, COL_TEXT, (hx, hy), 7)
        draw_circle_aa(surf, (18, 18, 21), (hx, hy), 3)

        if self.left_hint or self.right_hint:
            if self.left_hint:
                surf.blit(fonts.tiny.render(self.left_hint, True, COL_TEXT_MUTED), (r.x, r.bottom + 9))
            if self.right_hint:
                rs = fonts.tiny.render(self.right_hint, True, COL_TEXT_MUTED)
                surf.blit(rs, (r.right - rs.get_width(), r.bottom + 9))

    def handle_event(self, event: pygame.event.Event, scroll_y: int = 0) -> bool:
        r = self.rect.move(0, -scroll_y)
        hit = r.inflate(14, 24)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if hit.collidepoint(event.pos):
                self.dragging = True
                self._set_from_x(event.pos[0])
                return True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.dragging:
                self.dragging = False
                return True
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self._set_from_x(event.pos[0])
            return True
        return False


class SegmentedControl:
    def __init__(self, rect: Tuple[int, int, int, int], options: List[str], active_idx: int, on_change: Callable[[int], None]):
        self.rect = pygame.Rect(rect)
        self.options = options
        self.active_idx = active_idx
        self.on_change = on_change

    def draw(self, surf: pygame.Surface):
        fonts = get_fonts()
        draw_rounded_rect_aa(surf, COL_CARD, self.rect, 9, border_color=COL_BORDER, border_w=1)
        n = max(1, len(self.options))
        seg_w = (self.rect.w - 6) / n
        for i, opt in enumerate(self.options):
            sr = pygame.Rect(int(self.rect.x + 3 + i * seg_w), self.rect.y + 3, int(seg_w), self.rect.h - 6)
            is_active = i == self.active_idx
            if is_active:
                draw_rounded_rect_aa(surf, (46, 46, 52), sr, 6, border_color=COL_BORDER_LIGHT, border_w=1)
            txt = fonts.small_bold.render(opt, True, COL_TEXT if is_active else COL_TEXT_DIM)
            surf.blit(txt, (sr.centerx - txt.get_width() // 2, sr.centery - txt.get_height() // 2))

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos):
            n = max(1, len(self.options))
            seg_w = self.rect.w / n
            idx = int((event.pos[0] - self.rect.x) // seg_w)
            idx = max(0, min(n - 1, idx))
            if idx != self.active_idx:
                self.active_idx = idx
                self.on_change(idx)
            return True
        return False


class Dropdown:
    """Compact obsidian selector for switching transit systems on the map HUD."""

    def __init__(self, rect: Tuple[int, int, int, int], items: List[dict], active_idx: int, on_select: Callable[[int], None]):
        self.rect = pygame.Rect(rect)
        self.items = items
        self.active_idx = active_idx
        self.on_select = on_select
        self.open = False

    def draw(self, surf: pygame.Surface):
        fonts = get_fonts()
        bcol = COL_BORDER_LIGHT if self.open else COL_BORDER
        draw_rounded_rect_aa(surf, COL_CARD, self.rect, 8, border_color=bcol, border_w=1)
        label = self.items[self.active_idx]["name"] if self.items else "No systems"
        ts = fonts.small_bold.render(label, True, COL_TEXT)
        surf.blit(ts, (self.rect.x + 12, self.rect.centery - ts.get_height() // 2))
        arrow = "▲" if self.open else "▼"
        asurf = fonts.tiny.render(arrow, True, COL_TEXT_DIM)
        surf.blit(asurf, (self.rect.right - 20, self.rect.centery - asurf.get_height() // 2))

        if self.open:
            item_h = 32
            menu_rect = pygame.Rect(self.rect.x, self.rect.bottom + 5, self.rect.w, item_h * len(self.items))
            draw_rounded_rect_aa(surf, COL_CARD, menu_rect, 8, border_color=COL_BORDER_LIGHT, border_w=1)
            mpos = pygame.mouse.get_pos()
            for i, item in enumerate(self.items):
                ir = pygame.Rect(menu_rect.x + 3, menu_rect.y + i * item_h + 3, menu_rect.w - 6, item_h - 6)
                if ir.collidepoint(mpos):
                    draw_rounded_rect_aa(surf, COL_CONTROL_HOVER, ir, 5)
                elif i == self.active_idx:
                    draw_rounded_rect_aa(surf, COL_CONTROL, ir, 5)
                col = COL_TEXT if i == self.active_idx else COL_TEXT_DIM
                surf.blit(fonts.small_bold.render(item["name"], True, col), (ir.x + 9, ir.y + 6))

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.open = not self.open
                return True
            if self.open:
                item_h = 32
                for i in range(len(self.items)):
                    ir = pygame.Rect(self.rect.x, self.rect.bottom + 5 + i * item_h, self.rect.w, item_h)
                    if ir.collidepoint(event.pos):
                        self.open = False
                        if i != self.active_idx:
                            self.active_idx = i
                            self.on_select(i)
                        return True
                self.open = False
                return True
        return False
