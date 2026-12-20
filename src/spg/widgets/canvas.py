from __future__ import annotations

from typing import Any

import pygame as py

from spg.context import ctx
from spg.core.animation import (
    Animator,
    Circle,
    Line,
    MathTexWrite,
    PolyLine,
    Polygon,
    Rect,
    Triangle,
)
from spg.core.renderable import Renderable
from spg.logger import log, log_created
from spg.widgettypes import ColorSpec, PosSpec, SizeSpec, W, resolve_color, resolve_pos, resolve_size


class Canvas(Renderable):
    widget_type: W = W.CANVAS
    DEFAULT_COLOR = ctx.theme.color("Canvas", theme_name=ctx.theme.active)
    _font_cache: dict[tuple[str, int], py.font.Font] = {}

    def __init__(
        self,
        uid: str = "Canvas",
        size: SizeSpec = (400, 300),
        pos: PosSpec = (0, 0),
        color: ColorSpec = DEFAULT_COLOR,
    ) -> None:
        log_created(Canvas, uid=uid, size=size, pos=pos, color=color)
        resolved_bg = resolve_color(color, fallback=self.DEFAULT_COLOR)
        self.bg_color: tuple[int, int, int] = (resolved_bg.r, resolved_bg.g, resolved_bg.b)

        w, h = resolve_size(size)
        w, h = max(1, int(w)), max(1, int(h))
        x, y = resolve_pos(pos, (w, h))
        super().__init__(uid, py.Rect(x, y, w, h))

        self.base_surface: py.Surface = py.Surface((w, h)).convert()
        self.base_surface.fill(self.bg_color)
        self.surface: py.Surface | None = py.Surface((w, h)).convert()
        self.surface.blit(self.base_surface, (0, 0))

        self.shape_animator: Animator = Animator(self)
        log.debug(f"[Canvas] ({self.uid})    initialized size=({w}, {h}) bg={self.bg_color}")

    # --- font ------------------------------------------------------------

    @classmethod
    def _font(cls, size: int = 20, name: str = "Arial") -> py.font.Font:
        key = (name, int(size))
        f = cls._font_cache.get(key)
        if f is None:
            if not py.font.get_init():
                py.font.init()
            try:
                f = py.font.SysFont(name, int(size))
            except Exception:
                f = py.font.Font(None, int(size))
            cls._font_cache[key] = f
        return f

    # --- base surface ----------------------------------------------------

    def redraw_base(self) -> None:
        self.base_surface.fill(self.bg_color)
        self._dirty = True
        log.debug(f"[Canvas] ({self.uid})    redrew base surface")

    # --- direct drawing (Animated into shape_animator) -------------------

    def clear(self) -> None:
        self.redraw_base()
        self.shape_animator.clear()
        self._dirty = True
        log.debug(f"[Canvas] ({self.uid})    cleared canvas and animations")

    def line(
        self,
        start: PosSpec,
        end: PosSpec,
        color: ColorSpec = (0, 0, 0),
        width: int = 2,
        duration: float = 0.5,
    ) -> None:
        c = resolve_color(color)
        anim = Line(
            target=self,
            start_pos=resolve_pos(start),
            end_pos=resolve_pos(end),
            color=(c.r, c.g, c.b),
            duration=duration,
            width=width,
        )
        self.shape_animator.add(anim)
        self._dirty = True

    def rectangle(
        self,
        r: py.Rect,
        color: ColorSpec = (0, 0, 0),
        width: int = 2,
        duration: float = 0.5,
    ) -> None:
        c = resolve_color(color)
        anim = Rect(
            target=self,
            top_left=r.topleft,
            bottom_right=r.bottomright,
            color=(c.r, c.g, c.b),
            duration=duration,
            width=width,
        )
        self.shape_animator.add(anim)
        self._dirty = True

    def circle(
        self,
        center: PosSpec,
        radius: int,
        color: ColorSpec = (0, 0, 0),
        width: int = 2,
        duration: float = 0.5,
    ) -> None:
        c = resolve_color(color)
        anim = Circle(
            target=self,
            center=resolve_pos(center),
            radius=radius,
            color=(c.r, c.g, c.b),
            duration=duration,
            width=width,
        )
        self.shape_animator.add(anim)
        self._dirty = True

    def triangle(
        self,
        a: Any,
        b: Any,
        c: Any,
        color: ColorSpec = (0, 0, 0),
        width: int = 2,
        duration: float = 0.5,
    ) -> None:
        col = resolve_color(color)
        self.shape_animator.add(
            Triangle(self, a, b, c, (col.r, col.g, col.b), duration, width)
        )
        self._dirty = True

    def polyline(
        self,
        points: Any,
        color: ColorSpec = (0, 0, 0),
        width: int = 2,
        duration: float = 0.5,
    ) -> None:
        col = resolve_color(color)
        self.shape_animator.add(
            PolyLine(self, points, (col.r, col.g, col.b), duration, width)
        )
        self._dirty = True

    def polygon(
        self,
        center: Any,
        radius: int | float,
        sides: int = 5,
        color: ColorSpec = (0, 0, 0),
        width: int = 2,
        duration: float = 0.5,
    ) -> None:
        col = resolve_color(color)
        self.shape_animator.add(
            Polygon(self, center, radius, sides, (col.r, col.g, col.b), duration, width)
        )
        self._dirty = True

    def latex(
        self,
        surface: py.Surface,
        pos: PosSpec = (0, 0),
        duration: float = 1.0,
    ) -> None:
        anim = MathTexWrite(target=self, surface=surface, pos=resolve_pos(pos), duration=duration)
        self.shape_animator.add(anim)
        self._dirty = True

    def blit(self, other: py.Surface, pos: PosSpec = (0, 0)) -> None:
        x, y = resolve_pos(pos)
        self.base_surface.blit(other, (x, y))
        self._dirty = True

    def text(
        self,
        message: Any,
        pos: PosSpec = (0, 0),
        color: ColorSpec = (0, 0, 0),
        size: int = 20,
        font: str = "Arial",
        *,
        center: bool = False,
        anchor: str = "topleft",
    ) -> py.Rect:
        x, y = resolve_pos(pos)
        if not message:
            return py.Rect((x, y), (0, 0))
        col = resolve_color(color)
        surf = self._font(size, font).render(str(message), True, (col.r, col.g, col.b))
        r = surf.get_rect()
        if center:
            r.center = (x, y)
        else:
            setattr(r, anchor, (x, y))
        self.base_surface.blit(surf, r.topleft)
        self._dirty = True
        return r

    # --- grid ------------------------------------------------------------

    def grids(
        self,
        square_size: SizeSpec | int = (40, 40),
        color: ColorSpec = (200, 200, 200),
        width: int = 1,
        *,
        center: bool = True,
        axis_color: ColorSpec | None = None,
        axis_width: int = 2,
    ) -> None:
        if isinstance(square_size, int):
            cw = ch = square_size
        else:
            cw, ch = resolve_size(square_size)
        cw, ch = max(1, int(cw)), max(1, int(ch))

        col = resolve_color(color)
        line_col = (col.r, col.g, col.b)

        w, h = self.base_surface.get_size()
        sx = (w // 2) % cw if center else 0
        sy = (h // 2) % ch if center else 0

        x = sx
        while x <= w:
            py.draw.line(self.base_surface, line_col, (x, 0), (x, h), width)
            x += cw
        y = sy
        while y <= h:
            py.draw.line(self.base_surface, line_col, (0, y), (w, y), width)
            y += ch

        if axis_color is not None:
            ax = resolve_color(axis_color)
            ax_col = (ax.r, ax.g, ax.b)
            cx, cy = w // 2, h // 2
            py.draw.line(self.base_surface, ax_col, (cx, 0), (cx, h), axis_width)
            py.draw.line(self.base_surface, ax_col, (0, cy), (w, cy), axis_width)

        self._dirty = True

    # --- lifecycle -------------------------------------------------------

    def resize(self, size: SizeSpec) -> None:
        if isinstance(size, tuple):
            w, h = size
        elif isinstance(size, str):
            w, h = resolve_size(size)
        else:
            if not ctx.has_app:
                raise RuntimeError("Canvas.resize requires tuple/preset size or active App")
            w, h = ctx.size
        w, h = max(1, int(w)), max(1, int(h))
        old_base = self.base_surface
        self.rect.width, self.rect.height = w, h
        self.base_surface = py.Surface((w, h)).convert()
        self.base_surface.fill(self.bg_color)
        self.base_surface.blit(old_base, (0, 0))
        self.surface: py.Surface | None = py.Surface((w, h)).convert()
        self._dirty = True
        log.debug(f"[Canvas] ({self.uid})    resized to ({w}, {h})")

    def update(self, dt: float) -> None:
        super().update(dt)
        prev_active = len(getattr(self.shape_animator, "_active", ()))
        self.shape_animator.update(dt)
        curr_active = len(getattr(self.shape_animator, "_active", ()))
        if prev_active > 0 or curr_active > 0:
            self._dirty = True

    def draw(self, screen: py.Surface | None = None) -> None:
        if screen is None:
            screen = ctx.window
        if not getattr(self, "_visible", True):
            return
        if isinstance(self.surface, py.Surface):
            self.surface.blit(self.base_surface, (0, 0))
            self.shape_animator.render(self.surface)
        apply_corners = getattr(self, "apply_rounded_corners", None)
        final_surf = apply_corners(self.surface) if callable(apply_corners) else self.surface
        if isinstance(final_surf, py.Surface):
            screen.blit(final_surf, self.rect.topleft)

    def draw_overlay(self, screen: py.Surface) -> None:
        super().draw_overlay(screen)