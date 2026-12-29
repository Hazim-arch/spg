from __future__ import annotations

import math
from typing import Any, Callable, Sequence

import pygame as py
from spg.logger import log, log_created
from spg.widgettypes import ColorSpec, PosSpec, resolve_color, resolve_pos
from spg.context import ctx

Coord = tuple[float, float] | py.Vector2


def _target_uid(target: Any) -> str:
    return str(getattr(target, "uid", id(target)))


def _clamp_channel(val: int) -> int:
    return max(0, min(255, int(val)))


def _fill_overlay(rect: py.Rect, color: py.Color, alpha: int) -> py.Surface:
    s = py.Surface((max(1, rect.width), max(1, rect.height)), py.SRCALPHA)
    s.fill((color.r, color.g, color.b, _clamp_channel(alpha)))
    return s


# ---------------------------------------------------------------------------
# Base Animation
# ---------------------------------------------------------------------------


class Animation:
    _bake_on_finish: bool = False

    def __init__(self, target: Any) -> None:
        self.target: Any = target
        log.debug(f"[Aniamtion] ({_target_uid(target)})   Created animation {type(self).__name__}")

    def update(self, dt: float) -> bool:
        return True

    def render(self, screen: py.Surface) -> None:
        pass

    def finish(self) -> None:
        if self._bake_on_finish:
            base: py.Surface | None = getattr(self.target, "base_surface", None)
            if base is not None:
                self.render(base)
                if hasattr(self.target, "_dirty"):
                    self.target._dirty = True
                log.debug(f"[Aniamtion] ({_target_uid(self.target)})   baked to base_surface")

    def needs_redraw(self) -> bool:
        """True if this animation changed visible pixels this frame."""
        return True

    def render_rect(self) -> py.Rect | None:
        """Extra screen area this animation draws to, beyond target.rect."""
        return None


# ---------------------------------------------------------------------------
# Fade — one-shot overlay that fades an alpha tint in or out
# ---------------------------------------------------------------------------


class Fade(Animation):
    def __init__(
        self,
        target: Any,
        a0: float,
        a1: float,
        duration: float,
        color: ColorSpec = (255, 228, 236),
    ) -> None:
        super().__init__(target)
        self.a0: float = max(0.0, min(1.0, float(a0)))
        self.a1: float = max(0.0, min(1.0, float(a1)))
        self.duration: float = max(0.001, float(duration))
        self.color: py.Color = resolve_color(color)
        self._t: float = 0.0
        self._last_alpha: int = -1

    def update(self, dt: float) -> bool:
        self._t += max(0.0, dt)
        p: float = min(1.0, self._t / self.duration)
        a: float = self.a0 + (self.a1 - self.a0) * p
        curr_alpha = _clamp_channel(int(a * 255))
        changed = curr_alpha != self._last_alpha
        self._last_alpha = curr_alpha
        if changed and hasattr(self.target, "_dirty"):
            self.target._dirty = True
        return p >= 1.0

    def render(self, screen: py.Surface) -> None:
        p: float = min(1.0, self._t / self.duration)
        a: float = self.a0 + (self.a1 - self.a0) * p
        alpha_byte = _clamp_channel(int(a * 255))
        if alpha_byte <= 0:
            return
        r: py.Rect = self.target.rect
        if r.width <= 0 or r.height <= 0:
            return
        screen.blit(_fill_overlay(r, self.color, alpha_byte), r.topleft)


# ---------------------------------------------------------------------------
# AlphaFade — drives widget alpha smoothly (0..255)
# ---------------------------------------------------------------------------


class AlphaFade(Animation):
    """True fade: drives widget alpha without adding a tint overlay."""

    def __init__(
        self,
        target: Any,
        a0: float,
        a1: float,
        duration: float = 0.3,
    ) -> None:
        super().__init__(target)
        self.a0: float = max(0.0, min(1.0, float(a0)))
        self.a1: float = max(0.0, min(1.0, float(a1)))
        self.duration: float = max(0.001, float(duration))
        self._t: float = 0.0
        self._needs: bool = False

    def _set_target_alpha(self, alpha_val: int) -> None:
        clamped = _clamp_channel(alpha_val)
        if hasattr(self.target, "alpha"):
            self.target.alpha = clamped
        else:
            self.target._alpha = clamped
            self.target._dirty = True

    def update(self, dt: float) -> bool:
        old = getattr(self.target, "alpha", getattr(self.target, "_alpha", 255))
        self._t += max(0.0, dt)
        p: float = min(1.0, self._t / self.duration)
        a: float = self.a0 + (self.a1 - self.a0) * p
        new_alpha = _clamp_channel(int(round(a * 255)))
        self._set_target_alpha(new_alpha)
        self._needs = new_alpha != old
        return p >= 1.0

    def finish(self) -> None:
        end_alpha = _clamp_channel(int(round(self.a1 * 255)))
        self._set_target_alpha(end_alpha)
        log.debug(f"[Aniamtion] ({_target_uid(self.target)})   Finished at Alpha {end_alpha}")

    def needs_redraw(self) -> bool:
        return self._needs


# ---------------------------------------------------------------------------
# HoverHighlight — sticky tint that follows hover state
# ---------------------------------------------------------------------------


class HoverHighlight(Animation):
    def __init__(
        self,
        target: Any,
        color: ColorSpec | None = None,
        max_alpha: float = 0.35,
        speed: float = 6.0,
    ) -> None:
        super().__init__(target)
        resolved = resolve_color(color) if color is not None else ctx.theme.get_active_color("Button", "hover_color", (255, 209, 224))
        self.color: py.Color = resolved
        self.max_alpha: float = max(0.0, min(1.0, float(max_alpha)))
        self.speed: float = max(0.0, float(speed))
        self._a: float = 0.0
        self._needs_redraw: bool = False

    def update(self, dt: float) -> bool:
        old: float = self._a
        target_alpha: float = self.max_alpha if getattr(self.target, "hovered", False) else 0.0
        step: float = self.speed * max(0.0, dt) * self.max_alpha
        if self._a < target_alpha:
            self._a = min(target_alpha, self._a + step)
        elif self._a > target_alpha:
            self._a = max(target_alpha, self._a - step)
        self._needs_redraw = abs(self._a - old) > 1e-4
        if self._needs_redraw and hasattr(self.target, "_dirty"):
            self.target._dirty = True
        return False

    def needs_redraw(self) -> bool:
        return self._needs_redraw

    def render(self, screen: py.Surface) -> None:
        alpha_byte = _clamp_channel(int(self._a * 255))
        if alpha_byte <= 0:
            return
        r: py.Rect = self.target.rect
        if r.width <= 0 or r.height <= 0:
            return
        screen.blit(_fill_overlay(r, self.color, alpha_byte), r.topleft)


# ---------------------------------------------------------------------------
# Translate — ease-out cubic lerp to a new position
# ---------------------------------------------------------------------------


class Translate(Animation):
    def __init__(
        self,
        target: Any,
        to: tuple[int, int],
        duration: float = 0.3,
    ) -> None:
        super().__init__(target)
        self.start: py.Vector2 = py.Vector2(target.rect.topleft)
        self.end: py.Vector2 = py.Vector2(to)
        self.duration: float = max(0.001, float(duration))
        self._t: float = 0.0

    def update(self, dt: float) -> bool:
        self._t += max(0.0, dt)
        p: float = min(1.0, self._t / self.duration)
        e: float = 1.0 - ((1.0 - p) ** 3)
        nx = int(round(self.start.x + (self.end.x - self.start.x) * e))
        ny = int(round(self.start.y + (self.end.y - self.start.y) * e))
        if hasattr(self.target, "pos"):
            self.target.pos = (nx, ny)
        else:
            self.target.rect.topleft = (nx, ny)
            if hasattr(self.target, "_dirty"):
                self.target._dirty = True
        return p >= 1.0


# ---------------------------------------------------------------------------
# Pulse — one-shot flash overlay
# ---------------------------------------------------------------------------


class Pulse(Animation):
    def __init__(
        self,
        target: Any,
        color: ColorSpec = (255, 228, 236),
        duration: float = 0.15,
    ) -> None:
        super().__init__(target)
        self.color: py.Color = resolve_color(color)
        self.duration: float = max(0.001, float(duration))
        self._t: float = 0.0

    def update(self, dt: float) -> bool:
        self._t += max(0.0, dt)
        if hasattr(self.target, "_dirty"):
            self.target._dirty = True
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p: float = min(1.0, self._t / self.duration)
        a: int = _clamp_channel(int((1.0 - p) * 180))
        if a <= 0:
            return
        r: py.Rect = self.target.rect
        if r.width <= 0 or r.height <= 0:
            return
        screen.blit(_fill_overlay(r, self.color, a), r.topleft)


# ---------------------------------------------------------------------------
# Shape Animations: Line, Rect, Triangle, Circle, PolyLine, Polygon, Point
# ---------------------------------------------------------------------------


class Line(Animation):
    _bake_on_finish: bool = True

    def __init__(
        self,
        target: Any,
        start_pos: Coord = (0, 0),
        end_pos: Coord = (0, 0),
        color: ColorSpec = (251, 111, 146),
        duration: float = 0.15,
        width: int = 2,
    ) -> None:
        super().__init__(target)
        self.start_pos: py.Vector2 = py.Vector2(start_pos)
        self.end_pos: py.Vector2 = py.Vector2(end_pos)
        self.color: py.Color = resolve_color(color)
        self.duration: float = max(0.001, float(duration))
        self.width: int = max(1, int(width))
        self._t: float = 0.0

    def update(self, dt: float) -> bool:
        self._t += max(0.0, dt)
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p: float = min(1.0, self._t / self.duration)
        current_end: py.Vector2 = self.start_pos.lerp(self.end_pos, p)
        py.draw.line(screen, self.color, self.start_pos, current_end, self.width)

    def render_rect(self) -> py.Rect | None:
        x0, y0 = int(self.start_pos.x), int(self.start_pos.y)
        x1, y1 = int(self.end_pos.x), int(self.end_pos.y)
        pad = self.width + 2
        return py.Rect(
            min(x0, x1) - pad,
            min(y0, y1) - pad,
            abs(x1 - x0) + pad * 2,
            abs(y1 - y0) + pad * 2,
        )


class Rect(Animation):
    _bake_on_finish: bool = True

    def __init__(
        self,
        target: Any,
        top_left: Coord = (0, 0),
        bottom_right: Coord = (0, 0),
        color: ColorSpec = (251, 111, 146),
        duration: float = 0.15,
        width: int = 2,
    ) -> None:
        super().__init__(target)
        self.top_left: py.Vector2 = py.Vector2(top_left)
        self.bottom_right: py.Vector2 = py.Vector2(bottom_right)
        self.color: py.Color = resolve_color(color)
        self.duration: float = max(0.001, float(duration))
        self.width: int = max(0, int(width))
        self._t: float = 0.0

    def update(self, dt: float) -> bool:
        self._t += max(0.0, dt)
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p: float = min(1.0, self._t / self.duration)
        w: float = (self.bottom_right.x - self.top_left.x) * p
        h: float = (self.bottom_right.y - self.top_left.y) * p
        x: float = min(self.top_left.x, self.top_left.x + w)
        y: float = min(self.top_left.y, self.top_left.y + h)
        py.draw.rect(
            screen,
            self.color,
            py.Rect(int(x), int(y), int(abs(w)), int(abs(h))),
            self.width,
        )

    def render_rect(self) -> py.Rect | None:
        x0, y0 = int(self.top_left.x), int(self.top_left.y)
        x1, y1 = int(self.bottom_right.x), int(self.bottom_right.y)
        pad = self.width + 2
        return py.Rect(
            min(x0, x1) - pad,
            min(y0, y1) - pad,
            abs(x1 - x0) + pad * 2,
            abs(y1 - y0) + pad * 2,
        )


class Triangle(Animation):
    _bake_on_finish: bool = True

    def __init__(
        self,
        target: Any,
        pointA: Coord = (0, 0),
        pointB: Coord = (0, 0),
        pointC: Coord = (0, 0),
        color: ColorSpec = (251, 111, 146),
        duration: float = 0.15,
        width: int = 2,
    ) -> None:
        super().__init__(target)
        self.ptA: py.Vector2 = py.Vector2(pointA)
        self.ptB: py.Vector2 = py.Vector2(pointB)
        self.ptC: py.Vector2 = py.Vector2(pointC)
        self.color: py.Color = resolve_color(color)
        self.duration: float = max(0.001, float(duration))
        self.width: int = max(1, int(width))
        self._t: float = 0.0

    def update(self, dt: float) -> bool:
        self._t += max(0.0, dt)
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p: float = min(1.0, self._t / self.duration)
        if p < 0.333:
            p_side: float = p / 0.333
            curr_B: py.Vector2 = self.ptA.lerp(self.ptB, p_side)
            py.draw.line(screen, self.color, self.ptA, curr_B, self.width)
        elif p < 0.666:
            p_side = (p - 0.333) / 0.333
            curr_C: py.Vector2 = self.ptB.lerp(self.ptC, p_side)
            py.draw.line(screen, self.color, self.ptA, self.ptB, self.width)
            py.draw.line(screen, self.color, self.ptB, curr_C, self.width)
        else:
            p_side = (p - 0.666) / 0.334
            curr_A: py.Vector2 = self.ptC.lerp(self.ptA, p_side)
            py.draw.line(screen, self.color, self.ptA, self.ptB, self.width)
            py.draw.line(screen, self.color, self.ptB, self.ptC, self.width)
            py.draw.line(screen, self.color, self.ptC, curr_A, self.width)

    def render_rect(self) -> py.Rect | None:
        xs = [self.ptA.x, self.ptB.x, self.ptC.x]
        ys = [self.ptA.y, self.ptB.y, self.ptC.y]
        x0, x1 = int(min(xs)), int(max(xs))
        y0, y1 = int(min(ys)), int(max(ys))
        pad = self.width + 2
        return py.Rect(
            x0 - pad, y0 - pad,
            (x1 - x0) + pad * 2, (y1 - y0) + pad * 2,
        )


class Circle(Animation):
    _bake_on_finish: bool = True

    def __init__(
        self,
        target: Any,
        center: Coord = (0, 0),
        radius: float = 10,
        color: ColorSpec = (251, 111, 146),
        duration: float = 0.15,
        width: int = 2,
    ) -> None:
        super().__init__(target)
        self.center: Coord = center
        self.radius: float = max(0.0, float(radius))
        self.color: py.Color = resolve_color(color)
        self.duration: float = max(0.001, float(duration))
        self.width: int = max(0, int(width))
        self._t: float = 0.0

    def update(self, dt: float) -> bool:
        self._t += max(0.0, dt)
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p: float = min(1.0, self._t / self.duration)
        curr_radius: int = max(1, int(self.radius * p))
        py.draw.circle(screen, self.color, self.center, curr_radius, self.width)

    def render_rect(self) -> py.Rect | None:
        r = int(self.radius) + self.width + 2
        cx, cy = int(self.center[0]), int(self.center[1])
        return py.Rect(cx - r, cy - r, r * 2, r * 2)


class PolyLine(Animation):
    _bake_on_finish: bool = True

    def __init__(
        self,
        target: Any,
        points: Sequence[Coord],
        color: ColorSpec = (251, 111, 146),
        duration: float = 0.3,
        width: int = 2,
    ) -> None:
        super().__init__(target)
        self.points: list[py.Vector2] = [py.Vector2(pt) for pt in points]
        self.color: py.Color = resolve_color(color)
        self.duration: float = max(0.001, float(duration))
        self.width: int = max(1, int(width))
        self._t: float = 0.0

    def update(self, dt: float) -> bool:
        self._t += max(0.0, dt)
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        if len(self.points) < 2:
            return
        p: float = min(1.0, self._t / self.duration)
        total_segments: int = len(self.points) - 1
        active_segments_float: float = p * total_segments
        completed_segments: int = int(active_segments_float)

        if completed_segments > 0:
            pts: list[tuple[int, int]] = [
                (int(pt.x), int(pt.y)) for pt in self.points[: completed_segments + 1]
            ]
            py.draw.lines(screen, self.color, False, pts, self.width)

        if completed_segments < total_segments:
            seg_p: float = active_segments_float - completed_segments
            start: py.Vector2 = self.points[completed_segments]
            end: py.Vector2 = self.points[completed_segments + 1]
            current_end: py.Vector2 = start.lerp(end, seg_p)
            py.draw.line(screen, self.color, start, current_end, self.width)

    def render_rect(self) -> py.Rect | None:
        if not self.points:
            return None
        xs = [p.x for p in self.points]
        ys = [p.y for p in self.points]
        x0, x1 = int(min(xs)), int(max(xs))
        y0, y1 = int(min(ys)), int(max(ys))
        pad = self.width + 2
        return py.Rect(
            x0 - pad, y0 - pad,
            (x1 - x0) + pad * 2, (y1 - y0) + pad * 2,
        )


class Polygon(Animation):
    _bake_on_finish: bool = True

    def __init__(
        self,
        target: Any,
        center: tuple[float, float] = (0, 0),
        radius: float = 10,
        sides: int = 5,
        color: ColorSpec = (251, 111, 146),
        duration: float = 0.3,
        width: int = 2,
        _points: Sequence[Coord] | None = None,
    ) -> None:
        super().__init__(target)
        self.color: py.Color = resolve_color(color)
        self.duration: float = max(0.001, float(duration))
        self.width: int = max(1, int(width))
        self._t: float = 0.0
        self.points: list[py.Vector2] = []

        if _points is not None:
            self.points = [py.Vector2(p) for p in _points]
        else:
            cx, cy = center
            sides = max(3, int(sides))
            for i in range(sides):
                angle: float = (2 * math.pi * i / sides) - (math.pi / 2)
                x: float = cx + radius * math.cos(angle)
                y: float = cy + radius * math.sin(angle)
                self.points.append(py.Vector2(x, y))
            if self.points:
                self.points.append(py.Vector2(self.points[0]))

    def update(self, dt: float) -> bool:
        self._t += max(0.0, dt)
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        if not self.points:
            return
        p: float = min(1.0, self._t / self.duration)
        total_segments: int = len(self.points) - 1
        active_segments_float: float = p * total_segments
        completed_segments: int = int(active_segments_float)

        if completed_segments > 0:
            pts: list[tuple[int, int]] = [
                (int(pt.x), int(pt.y)) for pt in self.points[: completed_segments + 1]
            ]
            py.draw.lines(screen, self.color, False, pts, self.width)

        if completed_segments < total_segments:
            seg_p: float = active_segments_float - completed_segments
            start: py.Vector2 = self.points[completed_segments]
            end: py.Vector2 = self.points[completed_segments + 1]
            current_end: py.Vector2 = start.lerp(end, seg_p)
            py.draw.line(screen, self.color, start, current_end, self.width)

    def render_rect(self) -> py.Rect | None:
        if not self.points:
            return None
        xs = [p.x for p in self.points]
        ys = [p.y for p in self.points]
        x0, x1 = int(min(xs)), int(max(xs))
        y0, y1 = int(min(ys)), int(max(ys))
        pad = self.width + 2
        return py.Rect(
            x0 - pad, y0 - pad,
            (x1 - x0) + pad * 2, (y1 - y0) + pad * 2,
        )


class Point(Animation):
    _bake_on_finish: bool = True

    def __init__(
        self,
        target: Any,
        center: Coord = (0, 0),
        radius: float = 5,
        color: ColorSpec = (251, 111, 146),
        duration: float = 0.2,
    ) -> None:
        super().__init__(target)
        self.center: Coord = center
        self.target_radius: float = max(1.0, float(radius))
        self.color: py.Color = resolve_color(color)
        self.duration: float = max(0.001, float(duration))
        self._t: float = 0.0

    def update(self, dt: float) -> bool:
        self._t += max(0.0, dt)
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p: float = min(1.0, self._t / self.duration)
        curr_radius: int = max(1, int(self.target_radius * p))
        py.draw.circle(screen, self.color, self.center, curr_radius)
        py.draw.circle(screen, (61, 35, 46), self.center, curr_radius, width=1)

    def render_rect(self) -> py.Rect | None:
        r = int(self.target_radius) + 4
        cx, cy = int(self.center[0]), int(self.center[1])
        return py.Rect(cx - r, cy - r, r * 2, r * 2)


# ---------------------------------------------------------------------------
# Text & Math Animations: MathTexWrite, TypewriterReveal
# ---------------------------------------------------------------------------


class MathTexWrite(Animation):
    _bake_on_finish: bool = True

    def __init__(
        self,
        target: Any,
        surface: py.Surface,
        pos: tuple[int, int],
        duration: float = 1.2,
    ) -> None:
        super().__init__(target)
        self.surface: py.Surface = surface
        self.pos: tuple[int, int] = pos
        self.duration: float = max(0.001, float(duration))
        self._t: float = 0.0
        self.outline_surface: py.Surface = self._build_outline_surface(surface)

    @staticmethod
    def _build_outline_surface(surf: py.Surface) -> py.Surface:
        w, h = surf.get_size()
        outline_surf = py.Surface((max(1, w), max(1, h)), py.SRCALPHA)
        mask: py.mask.Mask = py.mask.from_surface(surf, threshold=60)

        fg_color: tuple[int, int, int, int] = (61, 35, 46, 255)
        for y in range(h):
            for x in range(w):
                c: py.Color = surf.get_at((x, y))
                if c.a > 180:
                    fg_color = (c.r, c.g, c.b, 255)
                    break
            if fg_color != (61, 35, 46, 255):
                break

        for component in mask.connected_components():
            pts: list[tuple[int, int]] = component.outline()
            if len(pts) >= 2:
                py.draw.lines(outline_surf, fg_color, True, pts, 1)

        return outline_surf

    def update(self, dt: float) -> bool:
        self._t += max(0.0, dt)
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p: float = min(1.0, self._t / self.duration)
        w, h = self.surface.get_size()

        stroke_p: float = min(1.0, p / 0.75)
        ease_stroke: float = 1.0 - ((1.0 - stroke_p) ** 2)
        reveal_w: int = int(w * ease_stroke)

        if reveal_w > 0:
            outline_alpha: int = _clamp_channel(int(255 * (1.0 - max(0.0, (p - 0.5) / 0.5) * 0.6)))
            temp_outline: py.Surface = self.outline_surface.copy()
            temp_outline.set_alpha(outline_alpha)
            screen.blit(temp_outline, self.pos, area=py.Rect(0, 0, reveal_w, h))

        if p > 0.45:
            fill_p: float = min(1.0, (p - 0.45) / 0.55)
            fill_alpha: int = _clamp_channel(int(255 * (fill_p ** 2)))
            temp_fill: py.Surface = self.surface.copy()
            temp_fill.set_alpha(fill_alpha)
            screen.blit(temp_fill, self.pos, area=py.Rect(0, 0, reveal_w, h))

    def render_rect(self) -> py.Rect | None:
        w, h = self.surface.get_size()
        return py.Rect(self.pos[0], self.pos[1], w, h)


class TypewriterReveal(Animation):
    _bake_on_finish: bool = True

    def __init__(
        self,
        target: Any,
        full_text: str,
        pos: tuple[int, int],
        color: ColorSpec = (61, 35, 46),
        size: int = 20,
        font_name: str = "Arial",
        speed: float = 0.03,
        center: bool = False,
    ) -> None:
        super().__init__(target)
        self.full_text: str = str(full_text)
        self.pos: tuple[int, int] = pos
        self.color: py.Color = resolve_color(color)
        self.size: int = max(1, int(size))
        self.font_name: str = font_name
        self.speed: float = max(0.005, float(speed))
        self.center: bool = bool(center)

        self._timer: float = 0.0
        self._char_index: int = 0
        self._cached_index: int = -1
        self._cached_surf: py.Surface | None = None

    def update(self, dt: float) -> bool:
        if not self.full_text:
            return True
        self._timer += max(0.0, dt)
        while self._timer >= self.speed and self._char_index < len(self.full_text):
            self._timer -= self.speed
            self._char_index += 1
        return self._char_index >= len(self.full_text)

    def render(self, screen: py.Surface) -> None:
        if not self.full_text:
            return

        idx: int = (
            len(self.full_text)
            if self._char_index >= len(self.full_text)
            else max(1, self._char_index)
        )
        partial: str = self.full_text[:idx]

        if idx != self._cached_index or self._cached_surf is None:
            font: py.font.Font = self.target._font(self.size, self.font_name)
            self._cached_surf = font.render(partial, True, self.color)
            self._cached_index = idx

        if self._cached_surf:
            r: py.Rect = self._cached_surf.get_rect()
            if self.center:
                r.center = self.pos
            else:
                r.topleft = self.pos
            screen.blit(self._cached_surf, r.topleft)

    def render_rect(self) -> py.Rect | None:
        if not self.full_text:
            return None
        if self._cached_surf is not None:
            w, h = self._cached_surf.get_size()
        else:
            font = self.target._font(self.size, self.font_name)
            w, h = font.size(self.full_text)
        r = py.Rect(0, 0, w, h)
        if self.center:
            r.center = self.pos
        else:
            r.topleft = self.pos
        return r


# ---------------------------------------------------------------------------
# Motion & Color Animations: Orbit, ChangeColor, ColorLift, ContinuousSpin
# ---------------------------------------------------------------------------


class Orbit(Animation):
    def __init__(
        self,
        target: Any,
        center: Coord = (0, 0),
        radius: float = 50.0,
        speed: float = 2.0,
        initial_angle: float = 0.0,
    ) -> None:
        super().__init__(target)
        self.center: Coord = center
        self.radius: float = float(radius)
        self.speed: float = float(speed)
        self.angle: float = float(initial_angle)

    def update(self, dt: float) -> bool:
        self.angle += self.speed * max(0.0, dt)
        self.angle %= 2 * math.pi

        cx, cy = self.center
        target_x: float = cx + self.radius * math.cos(self.angle)
        target_y: float = cy + self.radius * math.sin(self.angle)

        if hasattr(self.target, "rect"):
            self.target.rect.center = (int(target_x), int(target_y))
            if hasattr(self.target, "bake"):
                self.target.bake()
            if hasattr(self.target, "_dirty"):
                self.target._dirty = True

        return False

    def render_rect(self) -> py.Rect | None:
        return None


class ChangeColor(Animation):
    def __init__(
        self,
        target: Any,
        obj: str,
        end_color: ColorSpec,
        duration: float = 0.3,
        start_color: ColorSpec | None = None,
    ) -> None:
        super().__init__(target)
        self.obj: str = obj
        self.end_color: py.Color = resolve_color(end_color)
        self.duration: float = max(0.001, float(duration))
        self._t: float = 0.0
        self._changed: bool = False

        if start_color is not None:
            self.start_color: py.Color = resolve_color(start_color)
        else:
            current_val: Any = getattr(target, obj, (255, 228, 236))
            if current_val is None:
                current_val = (255, 228, 236)
            self.start_color = resolve_color(current_val)

    def update(self, dt: float) -> bool:
        self._t += max(0.0, dt)
        p: float = min(1.0, self._t / self.duration)

        r: int = _clamp_channel(int(round(self.start_color.r + (self.end_color.r - self.start_color.r) * p)))
        g: int = _clamp_channel(int(round(self.start_color.g + (self.end_color.g - self.start_color.g) * p)))
        b: int = _clamp_channel(int(round(self.start_color.b + (self.end_color.b - self.start_color.b) * p)))

        new_color: tuple[int, int, int] = (r, g, b)
        current = getattr(self.target, self.obj, None)
        current_rgb = tuple(current)[:3] if isinstance(current, (tuple, list, py.Color)) else current
        changed = current_rgb != new_color
        self._changed = changed

        if changed:
            setattr(self.target, self.obj, new_color)
            if hasattr(self.target, "bake"):
                self.target.bake()
            if hasattr(self.target, "_dirty"):
                self.target._dirty = True

        return self._t >= self.duration

    def needs_redraw(self) -> bool:
        return self._changed or self._t >= self.duration


class ColorLift(Animation):
    def __init__(
        self,
        target: Any,
        obj: str,
        lift_color: ColorSpec | None = None,
        speed: float = 6.0,
        active_check: Callable[[Any], bool] | None = None,
    ) -> None:
        super().__init__(target)
        self.obj: str = obj
        self.lift_color: py.Color = (
            resolve_color(lift_color)
            if lift_color is not None
            else ctx.theme.get_active_color("Button", "hover_color", (255, 179, 203))
        )
        self.speed: float = max(0.0, float(speed))
        self.active_check: Callable[[Any], bool] | None = active_check

        current_val: Any = getattr(target, obj, (255, 228, 236))
        self.base_color: py.Color = resolve_color(current_val if current_val is not None else (255, 228, 236))
        self._current_factor: float = 0.0
        self._needs_redraw: bool = False

    def _is_active(self) -> bool:
        if self.active_check is not None:
            return bool(self.active_check(self.target))
        return bool(getattr(self.target, "hovered", False))

    def update(self, dt: float) -> bool:
        old_factor = self._current_factor
        target_factor: float = 1.0 if self._is_active() else 0.0
        step: float = self.speed * max(0.0, dt)

        if self._current_factor < target_factor:
            self._current_factor = min(target_factor, self._current_factor + step)
        elif self._current_factor > target_factor:
            self._current_factor = max(target_factor, self._current_factor - step)

        if abs(self._current_factor - old_factor) <= 1e-4:
            self._needs_redraw = False
            return False

        r: int = _clamp_channel(int(round(self.base_color.r + (self.lift_color.r - self.base_color.r) * self._current_factor)))
        g: int = _clamp_channel(int(round(self.base_color.g + (self.lift_color.g - self.base_color.g) * self._current_factor)))
        b: int = _clamp_channel(int(round(self.base_color.b + (self.lift_color.b - self.base_color.b) * self._current_factor)))

        setattr(self.target, self.obj, (r, g, b))
        if hasattr(self.target, "bake"):
            self.target.bake()
        if hasattr(self.target, "_dirty"):
            self.target._dirty = True

        self._needs_redraw = True
        return False

    def needs_redraw(self) -> bool:
        return self._needs_redraw


class ContinuousSpin(Animation):
    def __init__(
        self,
        target: Any,
        center: Coord = (0, 0),
        radius: float = 20,
        color: ColorSpec = (251, 111, 146),
        speed: float = 2.0,
        width: int = 2,
    ) -> None:
        super().__init__(target)
        self.center_offset: py.Vector2 = py.Vector2(center)
        self.radius: float = max(0.0, float(radius))
        self.color: py.Color = resolve_color(color)
        self.speed: float = float(speed)
        self.width: int = max(1, int(width))
        self.angle: float = 0.0

    def update(self, dt: float) -> bool:
        self.angle += self.speed * max(0.0, dt)
        self.angle %= 2 * math.pi
        if hasattr(self.target, "_dirty"):
            self.target._dirty = True
        return False

    def render(self, screen: py.Surface) -> None:
        base_pos: py.Vector2 = (
            py.Vector2(self.target.rect.topleft)
            if hasattr(self.target, "rect")
            else py.Vector2(0, 0)
        )
        center: py.Vector2 = base_pos + self.center_offset

        x1: float = center.x + self.radius * math.cos(self.angle)
        y1: float = center.y + self.radius * math.sin(self.angle)
        x2: float = center.x + self.radius * math.cos(self.angle + math.pi)
        y2: float = center.y + self.radius * math.sin(self.angle + math.pi)

        py.draw.line(
            screen, self.color, (int(x1), int(y1)), (int(x2), int(y2)), self.width
        )

    def render_rect(self) -> py.Rect | None:
        base = self.target.rect.topleft if hasattr(self.target, "rect") else (0, 0)
        cx = int(base[0] + self.center_offset.x)
        cy = int(base[1] + self.center_offset.y)
        r = int(self.radius) + self.width + 2
        return py.Rect(cx - r, cy - r, r * 2, r * 2)


# ---------------------------------------------------------------------------
# Animator — one per widget
# ---------------------------------------------------------------------------


class Animator:
    def __init__(self, target: Any) -> None:
        log_created(Animator, targeted=target)
        self.target: Any = target
        self._active: list[Animation] = []

    def fade_in(self, duration: float = 0.2) -> None:
        """True alpha fade-in: widget goes invisible -> visible."""
        log.debug(f"[Aniamtion] ({_target_uid(self.target)})   Fade in Animaiton activated for {duration}")
        self._active.append(AlphaFade(self.target, 0.0, 1.0, duration))

    def fade_out(self, duration: float = 0.2, color: ColorSpec = (255, 228, 236)) -> None:
        """True alpha fade-out: widget goes visible -> invisible."""
        log.debug(f"[Aniamtion] ({_target_uid(self.target)})   Fade out Animaiton activated for {duration}")
        self._active.append(AlphaFade(self.target, 1.0, 0.0, duration))

    def fade_tint_in(self, duration: float = 0.2, color: ColorSpec = (255, 228, 236)) -> None:
        log.debug(f"[Aniamtion] ({_target_uid(self.target)})   Fade in tint Animaiton activated for {duration} with tint {color}")
        self._active.append(Fade(self.target, 1.0, 0.0, duration, color))

    def fade_tint_out(self, duration: float = 0.2, color: ColorSpec = (255, 228, 236)) -> None:
        log.debug(f"[Aniamtion] ({_target_uid(self.target)})   Fade out tint Animaiton activated for {duration} with tint {color}")
        self._active.append(Fade(self.target, 0.0, 1.0, duration, color))

    def flash(
        self, duration: float = 0.15, color: ColorSpec = (255, 228, 236)
    ) -> None:
        log.debug(f"[Aniamtion] ({_target_uid(self.target)})   Flash Animaiton activated for {duration} with flash color {color}")
        self._active.append(Pulse(self.target, color, duration))

    def move_to(self, to: PosSpec, duration: float = 0.3) -> None:
        resolved_pos = resolve_pos(to)
        log.debug(f"[Aniamtion] ({_target_uid(self.target)})   Move to Animaiton activated for {duration} with end position {resolved_pos}")
        self._active.append(Translate(self.target, resolved_pos, duration))

    def highlight_on_hover(
        self,
        color: ColorSpec | None = None,
        max_alpha: float = 0.35,
        speed: float = 6.0,
    ) -> None:
        log.debug(f"[Aniamtion] ({_target_uid(self.target)})   Highlight (on hover) Animaiton activated with highligh color {color} max highligh alpha {max_alpha} and speed {speed}")
        self._active = [
            a for a in self._active if not isinstance(a, HoverHighlight)
        ]
        self._active.append(HoverHighlight(self.target, color, max_alpha, speed))

    def stop_hover_highlight(self) -> None:
        log.debug(f"[Aniamtion] ({_target_uid(self.target)})   Stoped Highligh (on hover) Animation")
        self._active = [
            a for a in self._active if not isinstance(a, HoverHighlight)
        ]

    def clear(self) -> None:
        log.debug(f"[Aniamtion] ({_target_uid(self.target)})   Cleared all Animaitons")
        self._active.clear()

    def change_color(
        self, obj: str, end_color: ColorSpec, duration: float = 0.3
    ) -> None:
        log.debug(f"[Aniamtion] ({_target_uid(self.target)})   Color Change Animaiton activated for {duration} with end color {end_color}")
        self._active.append(ChangeColor(self.target, obj, end_color, duration))

    def add(self, animation: Animation) -> Animation:
        log.debug(f"[Aniamtion] ({_target_uid(self.target)})   Added {type(animation).__name__} Animaiton")
        self._active.append(animation)
        return animation

    def remove(self, animation: Animation) -> None:
        try:
            self._active.remove(animation)
            log.debug(f"[Aniamtion] ({_target_uid(self.target)})   Removed {type(animation).__name__} Animaiton")
        except ValueError:
            pass

    def update(self, dt: float) -> None:
        if not self._active:
            return
        alive: list[Animation] = []
        dirty = False
        for a in self._active:
            finished = a.update(dt)
            if finished:
                a.finish()
                dirty = True
            else:
                alive.append(a)
                if a.needs_redraw():
                    dirty = True
        self._active = alive
        if dirty and hasattr(self.target, "_dirty"):
            self.target._dirty = True

    def render(self, screen: py.Surface) -> None:
        for a in self._active:
            a.render(screen)