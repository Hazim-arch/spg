from __future__ import annotations

from typing import Any, Callable, Optional, cast
import pygame as py

from spg.core.animation import Animator
from spg.logger import log, log_created
from spg.context import ctx
from spg.widgettypes import ColorSpec, PosSpec, SizeSpec, resolve_color, resolve_pos, resolve_size, theme_color


_MASK_CACHE: dict[tuple[int, int, int, int], py.Surface] = {}
_TOOLTIP_FONT_CACHE: dict[int, py.font.Font] = {}


def _get_tooltip_font(size: int) -> py.font.Font:
    key = max(1, int(size))
    font = _TOOLTIP_FONT_CACHE.get(key)
    if font is None:
        if not py.font.get_init():
            py.font.init()
        font = py.font.SysFont("Arial", key)
        _TOOLTIP_FONT_CACHE[key] = font
    return font


def _make_rounded_mask(width: int, height: int, radius: int, scale: int = 2) -> py.Surface:
    """Creates and caches a smooth anti-aliased alpha mask surface using supersampling."""
    w, h = max(1, int(width)), max(1, int(height))
    r = max(0, min(int(radius), min(w, h) // 2))
    key = (w, h, r, scale)
    cached = _MASK_CACHE.get(key)
    if cached is not None:
        return cached

    if r == 0:
        mask = py.Surface((w, h), py.SRCALPHA)
        mask.fill((255, 255, 255, 255))
    else:
        sw, sh = w * scale, h * scale
        sr = r * scale
        big = py.Surface((sw, sh), py.SRCALPHA)
        py.draw.rect(big, (255, 255, 255, 255), py.Rect(0, 0, sw, sh), border_radius=sr)
        mask = py.transform.smoothscale(big, (w, h))

    if len(_MASK_CACHE) > 256:
        _MASK_CACHE.clear()
    _MASK_CACHE[key] = mask
    return mask


class Renderable:
    widget_type = None
    DEFAULT_SIZE: tuple[int, int] = (100, 50)

    def __init__(
        self,
        uid: str,
        rect: Optional[py.Rect] = None,
        surface: Optional[py.Surface] = None,
        *,
        alpha: int = 255,
    ) -> None:
        self.uid: str = uid
        if rect is None:
            rect = (
                surface.get_rect()
                if surface is not None
                else py.Rect(0, 0, *self.DEFAULT_SIZE)
            )

        self.rect: py.Rect = rect
        self.surface: Optional[py.Surface] = surface
        self._visible: bool = True
        self._enabled: bool = True
        self._dirty: bool = True
        self._alpha: int = max(0, min(255, int(alpha)))
        self._last_drawn_rect: py.Rect | None = None

        self.border_radius: int = 0
        self._rounded_mask: py.Surface | None = None
        self._cached_rounded_surf: py.Surface | None = None
        self._cached_rounded_source_id: int | None = None

        self._animator: Animator | None = None
        self._on_hover_enter: Callable[[], Any] | None = None
        self._on_hover_leave: Callable[[], Any] | None = None
        self._was_hovered: bool = False

        self._tooltip_text: str | None = None
        self._tooltip_widget: Optional[Tooltip] = None
        self._tooltip_hover_time: float = 0.0
        self._tooltip_delay: float = 0.4
        self._tooltip_opts: dict[str, Any] = {
            "text_size": 12,
            "padding": 8,
            "radius": 6,
        }

        log_created(self, rect=self.rect, surface=self.surface)

    # --- core state properties -------------------------------------------

    @property
    def alpha(self) -> int:
        return self._alpha

    @alpha.setter
    def alpha(self, value: int) -> None:
        clamped = max(0, min(255, int(value)))
        if clamped != self._alpha:
            self._alpha = clamped
            self._dirty = True
            log.debug(f"[Renderable] ({self.uid})   Changed alpha to {value}")

    @property
    def visible(self) -> bool:
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        flag = bool(value)
        if flag != self._visible:
            self._visible = flag
            if not flag:
                self._was_hovered = False
                self._destroy_tooltip()
            self._dirty = True
            log.debug(f"[Renderable] ({self.uid})   Changed visibility to {value}")

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        flag = bool(value)
        if flag != self._enabled:
            self._enabled = flag
            if not flag:
                self._was_hovered = False
                self._destroy_tooltip()
            self._dirty = True
            log.debug(f"[Renderable] ({self.uid})   Changed enabled to {value}")

    # --- rounded corners -------------------------------------------------

    def rounded(self, radius: int = 0) -> Renderable:
        """Applies a rounded corner radius to the widget. Chainable."""
        new_r = max(0, int(radius))
        if new_r != self.border_radius:
            self.border_radius = new_r
            self._rounded_mask = None
            self._cached_rounded_surf = None
            self._cached_rounded_source_id = None
            self._dirty = True
            log.debug(f"[Renderable] ({self.uid})   Rounded border with raduis {radius}")
            if hasattr(self, "bake"):
                self.bake()
        return self

    def _get_rounded_surface(self) -> py.Surface | None:
        if self.surface is None:
            return None
        if self.border_radius <= 0:
            return self.surface

        w, h = self.surface.get_size()
        src_id = id(self.surface)
        if (
            self._cached_rounded_surf is not None
            and self._cached_rounded_source_id == src_id
            and self._cached_rounded_surf.get_size() == (w, h)
        ):
            return self._cached_rounded_surf

        if self._rounded_mask is None or self._rounded_mask.get_size() != (w, h):
            self._rounded_mask = _make_rounded_mask(w, h, self.border_radius)

        clipped = self.surface.copy()
        if clipped.get_alpha() is None and not (clipped.get_flags() & py.SRCALPHA):
            clipped = clipped.convert_alpha()
        clipped.blit(self._rounded_mask, (0, 0), special_flags=py.BLEND_RGBA_MIN)

        self._cached_rounded_surf = clipped
        self._cached_rounded_source_id = src_id
        return clipped

    def apply_rounded_corners(self, surf: py.Surface) -> py.Surface:
        """Apply the widget's rounded corners to any surface. Efficient: reuses shared mask."""
        if self.border_radius <= 0:
            return surf
        w, h = surf.get_size()
        if self._rounded_mask is None or self._rounded_mask.get_size() != (w, h):
            self._rounded_mask = _make_rounded_mask(w, h, self.border_radius)
        clipped = surf.copy()
        if clipped.get_alpha() is None and not (clipped.get_flags() & py.SRCALPHA):
            clipped = clipped.convert_alpha()
        clipped.blit(self._rounded_mask, (0, 0), special_flags=py.BLEND_RGBA_MIN)
        return clipped

    # --- geometry shortcuts ----------------------------------------------

    @property
    def pos(self) -> tuple[int, int]:
        return (self.rect.x, self.rect.y)

    @pos.setter
    def pos(self, v: PosSpec) -> None:
        nx, ny = int(v[0]), int(v[1])
        if (nx, ny) != (self.rect.x, self.rect.y):
            self.rect.x, self.rect.y = nx, ny
            self._dirty = True
            log.debug(f"[Renderable] ({self.uid})   Changed position to {resolve_pos(v)}")

    @property
    def size(self) -> tuple[int, int]:
        return (self.rect.width, self.rect.height)

    @size.setter
    def size(self, v: SizeSpec) -> None:
        nw, nh = max(1, int(v[0])), max(1, int(v[1]))
        if (nw, nh) != (self.rect.width, self.rect.height):
            self.rect.width, self.rect.height = nw, nh
            self._rounded_mask = None
            self._cached_rounded_surf = None
            self._dirty = True
            log.debug(f"[Renderable] ({self.uid})   Changed size to {v}")

    @property
    def hovered(self) -> bool:
        return self.rect.collidepoint(py.mouse.get_pos())

    # --- tooltip & hover -------------------------------------------------

    @property
    def tooltip(self) -> str | None:
        return self._tooltip_text

    @tooltip.setter
    def tooltip(self, text: str | None) -> None:
        self._tooltip_text = str(text) if text else None
        if not self._tooltip_text:
            self._destroy_tooltip()
        elif self._tooltip_widget is not None:
            self._tooltip_widget.set_text(self._tooltip_text)

    @property
    def animator(self) -> Animator:
        if self._animator is None:
            self._animator = Animator(self)
        return self._animator

    @animator.setter
    def animator(self, value: Animator) -> None:
        self._animator = value

    def style_tooltip(
        self,
        *,
        delay: float | None = None,
        bg_color: ColorSpec | None = None,
        text_color: ColorSpec | None = None,
        border_color: ColorSpec | None = None,
        text_size: int | None = None,
        padding: int | None = None,
        radius: int | None = None,
        border_radius: int | None = None,
        **legacy_style: Any,
    ) -> Renderable:
        """Customize tooltip appearance and hover delay. Chainable."""
        if delay is not None:
            self._tooltip_delay = max(0.0, float(delay))

        if bg_color is not None:
            self._tooltip_opts["bg_color"] = bg_color
        elif "bg" in legacy_style:
            self._tooltip_opts["bg_color"] = legacy_style["bg"]

        if text_color is not None:
            self._tooltip_opts["text_color"] = text_color
        elif "fg" in legacy_style:
            self._tooltip_opts["text_color"] = legacy_style["fg"]

        if border_color is not None:
            self._tooltip_opts["border_color"] = border_color
        elif "border" in legacy_style:
            self._tooltip_opts["border_color"] = legacy_style["border"]

        if text_size is not None:
            self._tooltip_opts["text_size"] = max(1, int(text_size))
        elif "font_size" in legacy_style:
            self._tooltip_opts["text_size"] = max(1, int(legacy_style["font_size"]))

        if padding is not None:
            self._tooltip_opts["padding"] = max(0, int(padding))

        chosen_radius = border_radius if border_radius is not None else radius
        if chosen_radius is not None:
            r = max(0, int(chosen_radius))
            self._tooltip_opts["border_radius"] = r
            self._tooltip_opts["radius"] = r
        elif "radius" in legacy_style:
            r = max(0, int(legacy_style["radius"]))
            self._tooltip_opts["border_radius"] = r
            self._tooltip_opts["radius"] = r

        log.debug(f"[Renderable] ({self.uid})   Styled ToolTip with delay {delay} and style {self._tooltip_opts}")
        if self._tooltip_widget is not None:
            self._destroy_tooltip()
        return self

    def on_hover(
        self,
        on_enter: Callable[[], Any] | None = None,
        on_leave: Callable[[], Any] | None = None,
    ) -> Renderable:
        """Chainable hover callbacks (enter and/or leave)."""
        if on_enter is not None:
            self._on_hover_enter = on_enter
        if on_leave is not None:
            self._on_hover_leave = on_leave
        log.debug(f"[Renderable] ({self.uid})   On hover enter execute {on_enter} and on hover leave do {on_leave}")
        return self

    # --- lifecycle hooks -------------------------------------------------

    def handle_event(self, event: py.event.Event) -> None:
        pass

    def update(self, dt: float) -> None:
        if self._animator is not None:
            self._animator.update(dt)
        self._tick_tooltip(dt)

        is_hovered = self._enabled and self._visible and self.hovered
        if is_hovered and not self._was_hovered:
            if callable(self._on_hover_enter):
                self._on_hover_enter()
        elif not is_hovered and self._was_hovered:
            if callable(self._on_hover_leave):
                self._on_hover_leave()
        self._was_hovered = is_hovered

    def draw(self, screen: py.Surface | None = None) -> None:
        if screen is None:
            screen = ctx.window
        if self.surface is None or not self._visible:
            return
        target_surf = self._get_rounded_surface()
        if target_surf is None:
            return
        if self._alpha < 255:
            target_surf = target_surf.copy()
            target_surf.set_alpha(self._alpha)
        screen.blit(target_surf, self.rect.topleft)

    def draw_overlay(self, screen: py.Surface) -> None:
        if self._animator is not None:
            self._animator.render(screen)

    def resize(self, size: tuple[int, int]) -> None:
        self.rect.width, self.rect.height = max(1, int(size[0])), max(1, int(size[1]))
        self._rounded_mask = None
        self._cached_rounded_surf = None
        self._dirty = True

    def bake(self) -> None:
        self._cached_rounded_surf = None
        self._cached_rounded_source_id = None

    # --- tooltip lifecycle -----------------------------------------------

    def _destroy_tooltip(self) -> None:
        if self._tooltip_widget is not None:
            if ctx.has_app and self._tooltip_widget in ctx.app.widgets:
                ctx.app.remove(self._tooltip_widget)
            self._tooltip_widget = None
        self._tooltip_hover_time = 0.0

    def _tick_tooltip(self, dt: float) -> None:
        if not self._tooltip_text or not self._visible or not self._enabled:
            if self._tooltip_widget is not None:
                self._destroy_tooltip()
            return
        if not hasattr(self, "rect") or self.rect is None or not ctx.has_app:
            return

        if self.rect.collidepoint(py.mouse.get_pos()):
            self._tooltip_hover_time += dt
            if self._tooltip_hover_time >= self._tooltip_delay:
                if self._tooltip_widget is None:
                    self._tooltip_widget = Tooltip(self, self._tooltip_text)
                    ctx.app.add(self._tooltip_widget)
                else:
                    self._tooltip_widget.follow_owner()
        else:
            self._destroy_tooltip()

def _resolve_theme_color(
    widget_key: str,
    fallback: ColorSpec,
    attr: str = "bg_color",
) -> ColorSpec:
    if not ctx.has_app:
        return fallback
    theme = getattr(ctx.app, "theme", None)
    color_fn = getattr(theme, "color", None)
    if not callable(color_fn):
        return fallback
    active = getattr(theme, "active", None)
    try:
        if active is not None:
            resolved = color_fn(widget_key, attr=attr, theme_name=active)
        else:
            resolved = color_fn(widget_key, attr=attr)
    except TypeError:
        try:
            resolved = color_fn(widget_key, attr)
        except Exception:
            return fallback
    except Exception:
        return fallback
    
    if resolved is None:
        return fallback
    return cast(ColorSpec, resolved)

class Tooltip(Renderable):
    """tooltip attached to an owner Renderable."""

    def __init__(self, owner: Renderable, text: str) -> None:

        opts = owner._tooltip_opts
        self.owner: Renderable = owner
        self.text: str = str(text)
        self._text_size: int = int(opts.get("text_size", 12))
        self._bg_color: py.Color = resolve_color(opts.get("bg_color", _resolve_theme_color("Tooltip", (255, 229, 236), attr="bg_color")))
        self._text_color: py.Color = resolve_color(opts.get("text_color", (_resolve_theme_color("Tooltip", (255, 229, 236), attr="text_color"))))
        self._border_color: py.Color = resolve_color(opts.get("border_color", _resolve_theme_color("Tooltip", (255, 229, 236), attr="border_color")))
        self._padding: int = int(opts.get("padding", 8))
        self._radius: int = int(opts.get("radius", 6))

        super().__init__(f"_tooltip_{owner.uid}_{id(owner)}", py.Rect(0, 0, 10, 10))
        self._baked_tooltip: py.Surface | None = None
        self.set_text(self.text)
        self.follow_owner()
        self.current_active = ctx.theme.active

    def set_text(self, text: str) -> None:
        self.text = str(text)
        font = _get_tooltip_font(self._text_size)
        tw, th = font.size(self.text)[0], font.get_height()
        w = max(1, tw + self._padding * 2)
        h = max(1, th + self._padding * 2)
        self.rect.size = (w, h)

        surf = py.Surface((w, h), py.SRCALPHA)
        py.draw.rect(surf, self._bg_color, surf.get_rect(), border_radius=self._radius)
        py.draw.rect(surf, self._border_color, surf.get_rect(), width=1, border_radius=self._radius)
        txt = font.render(self.text, True, self._text_color)
        surf.blit(txt, (self._padding, self._padding))
        self._baked_tooltip = surf
        self._dirty = True

    def follow_owner(self) -> None:
        if not ctx.has_app:
            return
        sw, sh = ctx.size
        o = self.owner.rect
        x = o.centerx - self.rect.width // 2
        y = o.top - self.rect.height - 6
        if y < 4:
            y = o.bottom + 6
        x = max(4, min(sw - self.rect.width - 4, x))
        y = max(4, min(sh - self.rect.height - 4, y))
        if (x, y) != (self.rect.x, self.rect.y):
            self.rect.topleft = (x, y)
            self._dirty = True

    @property
    def bg_color(self) -> py.Color:
        return self._bg_color

    @bg_color.setter
    def bg_color(self, value: ColorSpec) -> None:
        self._bg_color = resolve_color(value)
        self.set_text(self.text)
        self._dirty = True

    @property
    def text_color(self) -> py.Color:
        return self._text_color

    @text_color.setter
    def text_color(self, value: ColorSpec) -> None:
        self._text_color = resolve_color(value)
        self.set_text(self.text)
        self._dirty = True

    @property
    def border_color(self) -> py.Color:
        return self._border_color

    @border_color.setter
    def border_color(self, value: ColorSpec) -> None:
        self._border_color = resolve_color(value)
        self.set_text(self.text)
        self._dirty = True

    def update(self, dt: float) -> None:
        if not ctx.has_app or self.owner not in ctx.app.widgets or not self.owner.visible:
            if ctx.has_app and self in ctx.app.widgets:
                ctx.app.remove(self)
            return

        self.animator.update(dt)

        theme = getattr(ctx, "theme", None)
        active = getattr(theme, "active", None)
        if active is not None and active != self.current_active:
            self.current_active = active
            self._dirty = True

        self.follow_owner()

    def draw(self, screen: py.Surface | None = None) -> None:
        if screen is None:
            screen = ctx.window
        if not self._visible or self._baked_tooltip is None:
            return
        out = self._baked_tooltip
        if self._alpha < 255:
            out = out.copy()
            out.set_alpha(self._alpha)
        screen.blit(out, self.rect.topleft)