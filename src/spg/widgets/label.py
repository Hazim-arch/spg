from __future__ import annotations

import difflib
from typing import Any, Self, cast, TYPE_CHECKING

import numpy as np
import pygame as py

from spg.HardewareAccelration import HardewareAccelration, ti
from spg.context import ctx
from spg.core.renderable import Renderable
from spg.logger import log, log_created
from spg.widgettypes import (
    ColorSpec,
    PosSpec,
    SizeSpec,
    W,
    resolve_color,
    resolve_pos,
    resolve_size,
)

if TYPE_CHECKING:
    U8Image3D = Any
    U8Image4D = Any
    F32Vec4 = Any
    TiInt = int
    TiFloat = float
else:
    U8Image3D = ti.types.ndarray(dtype=ti.u8, ndim=3)
    U8Image4D = ti.types.ndarray(dtype=ti.u8, ndim=4)
    F32Vec4 = ti.types.vector(4, ti.f32)
    TiInt = ti.i32
    TiFloat = ti.f32


@HardewareAccelration
def _bilinear_gradient_kernel(
    out: U8Image3D,
    c00: F32Vec4,
    c10: F32Vec4,
    c01: F32Vec4,
    c11: F32Vec4,
    w: TiInt,
    h: TiInt,
) -> None:
    inv_w = 1.0 / ti.max(1, w - 1)
    inv_h = 1.0 / ti.max(1, h - 1)
    for y, x in ti.ndrange(h, w):
        fx = ti.cast(x, ti.f32) * inv_w
        fy = ti.cast(y, ti.f32) * inv_h
        w00 = (1.0 - fy) * (1.0 - fx)
        w10 = (1.0 - fy) * fx
        w01 = fy * (1.0 - fx)
        w11 = fy * fx
        color = w00 * c00 + w10 * c10 + w01 * c01 + w11 * c11
        for c in ti.static(range(4)):
            out[y, x, c] = ti.cast(ti.min(255.0, ti.max(0.0, color[c])), ti.u8)


@HardewareAccelration
def _blur_h_kernel(
    src: U8Image3D,
    dst: U8Image3D,
    w: TiInt,
    h: TiInt,
    radius: TiInt,
) -> None:
    for y, x in ti.ndrange(h, w):
        r_sum = 0
        g_sum = 0
        b_sum = 0
        count = 0
        for dx in range(-radius, radius + 1):
            nx = ti.min(w - 1, ti.max(0, x + dx))
            r_sum += ti.cast(src[y, nx, 0], ti.i32)
            g_sum += ti.cast(src[y, nx, 1], ti.i32)
            b_sum += ti.cast(src[y, nx, 2], ti.i32)
            count += 1
        dst[y, x, 0] = ti.cast(r_sum // count, ti.u8)
        dst[y, x, 1] = ti.cast(g_sum // count, ti.u8)
        dst[y, x, 2] = ti.cast(b_sum // count, ti.u8)


@HardewareAccelration
def _blur_v_kernel(
    src: U8Image3D,
    dst: U8Image3D,
    w: TiInt,
    h: TiInt,
    radius: TiInt,
    tint_r: TiInt,
    tint_g: TiInt,
    tint_b: TiInt,
    tint_alpha: TiFloat,
) -> None:
    inv_alpha = 1.0 - tint_alpha
    for y, x in ti.ndrange(h, w):
        r_sum = 0
        g_sum = 0
        b_sum = 0
        count = 0
        for dy in range(-radius, radius + 1):
            ny = ti.min(h - 1, ti.max(0, y + dy))
            r_sum += ti.cast(src[ny, x, 0], ti.i32)
            g_sum += ti.cast(src[ny, x, 1], ti.i32)
            b_sum += ti.cast(src[ny, x, 2], ti.i32)
            count += 1

        avg_r = ti.cast(r_sum // count, ti.f32)
        avg_g = ti.cast(g_sum // count, ti.f32)
        avg_b = ti.cast(b_sum // count, ti.f32)

        out_r = avg_r * inv_alpha + ti.cast(tint_r, ti.f32) * tint_alpha
        out_g = avg_g * inv_alpha + ti.cast(tint_g, ti.f32) * tint_alpha
        out_b = avg_b * inv_alpha + ti.cast(tint_b, ti.f32) * tint_alpha

        dst[y, x, 0] = ti.cast(ti.min(255.0, ti.max(0.0, out_r)), ti.u8)
        dst[y, x, 1] = ti.cast(ti.min(255.0, ti.max(0.0, out_g)), ti.u8)
        dst[y, x, 2] = ti.cast(ti.min(255.0, ti.max(0.0, out_b)), ti.u8)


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

_DEFAULT_FONT_CACHE: dict[tuple[str, int], py.font.Font] = {}


def _get_default_label_font(size: int, family: str = "Arial") -> py.font.Font:
    key = (family, max(1, int(size)))
    cached = _DEFAULT_FONT_CACHE.get(key)
    if cached is None:
        if not py.font.get_init():
            py.font.init()
        cached = py.font.SysFont(family, key[1])
        _DEFAULT_FONT_CACHE[key] = cached
    return cached

class Label(Renderable):
    widget_type: W = W.LABEL

    def __init__(
        self,
        uid: str = "Label",
        text: str = "",
        align: str = "center",
        size: SizeSpec = (123, 50),
        pos: PosSpec = (100, 100),
        *,
        font: py.font.Font | None = None,
        color: ColorSpec | None = None,
        gradient: dict[str, ColorSpec] | list[ColorSpec] | None = None,
        gradient_dir: str = "horizontal",
        text_color: ColorSpec | None = None,
        text_size: int = 20,
        border_color: ColorSpec | None = None,
        border_width: int = 2,
        border_radius: int = 8,
        padding_x: int = 10,
    ) -> None:
        self.align: str = align
        self.padding_x: int = padding_x

        # --- text offsets ---
        self.text_offset_x: int = 0
        self.text_offset_y: int = 0

        # --- text ---
        self.text: str = "" if text is None else str(text)
        if font is None and not py.font.get_init():
            py.font.init()
        self.font: py.font.Font = font or _get_default_label_font(text_size)
        self._text_color: ColorSpec | None = (
            text_color
            if text_color is not None
            else _resolve_theme_color("Label", (61, 35, 46), attr="text_color")
        )

        # --- background ---
        self.gradient: dict[str, ColorSpec] | list[ColorSpec] | None = gradient
        self.gradient_dir: str = gradient_dir
        theme_bg = _resolve_theme_color("Label", (255, 229, 236), attr="bg_color")
        self._bg_color: ColorSpec | None = (
            None if gradient else (color if color is not None else theme_bg)
        )

        # --- border ---
        self.border_color: ColorSpec | None = border_color
        self.border_width: int = border_width

        # --- frosted-glass blur ---
        self._blur_intensity: float = 0.0
        self._blur_tint: py.Color = py.Color(20, 18, 35)
        self._blur_tint_alpha: float = 0.25
        self._blur_static: bool = False
        self._blur_tick: int = 0
        self._cached_frosted_out: py.Surface | None = None
        self._cached_tint_surf: py.Surface | None = None
        self._cached_tint_key: tuple[int, ...] | None = None
        self._cached_mask: py.Surface | None = None
        self._cached_mask_key: tuple[int, ...] | None = None

        # --- geometry ---
        w, h = resolve_size(size)
        x, y = resolve_pos(pos, (w, h))
        super().__init__(uid, py.Rect(x, y, w, h))
        self.border_radius: int = max(0, int(border_radius))

        self._rendered_text: py.Surface | None = None
        self._baked: py.Surface | None = None
        self.bake()

    # --- props -----------------------------------------------------------

    @property
    def bg_color(self) -> ColorSpec | None:
        """Return the background color of the Label."""
        return self._bg_color

    @bg_color.setter
    def bg_color(self, value: ColorSpec | None) -> None:
        self._bg_color = value
        self.gradient = None
        self.bake()
        self._dirty = True
        log.debug(f"[{type(self).__name__}] ({self.uid})   Changed bg to {value}")

    @property
    def text_color(self) -> ColorSpec | None:
        """Return the text color of the Label."""
        return self._text_color

    @text_color.setter
    def text_color(self, value: ColorSpec | None) -> None:
        self._text_color = value
        self.bake()
        self._dirty = True
        log.debug(f"[Window] ({self.uid})   Changed text_color to {value}")

    # --- rendering -------------------------------------------------------

    def set_text_offset(self, dx: int, dy: int) -> None:
        """Offset just the text position inside the label box."""
        self.text_offset_x = dx
        self.text_offset_y = dy
        self.bake()
        self._dirty = True
        log.debug(f"[Window] ({self.uid})   Offseted text by {dx, dy}")

    def bake(self) -> None:
        """Recreate the baked surface for the Label."""
        w, h = max(1, self.rect.width), max(1, self.rect.height)
        surface = py.Surface((w, h), py.SRCALPHA)

        if self.gradient:
            surface = self._bake_gradient(surface, w, h)
        elif self._bg_color is not None:
            surface.fill(resolve_color(self._bg_color))

        if self.border_radius > 0:
            mask = py.Surface((w, h), py.SRCALPHA)
            py.draw.rect(
                mask,
                (255, 255, 255, 255),
                (0, 0, w, h),
                border_radius=self.border_radius,
            )
            surface.blit(mask, (0, 0), special_flags=py.BLEND_RGBA_MIN)

        if self.text:
            self._rendered_text = self.font.render(
                self.text,
                True,
                self._text_color or self._auto_text_color(),
            )
            text_rect = self._rendered_text.get_rect()

            if self.align == "left":
                text_rect.x = self.padding_x + self.text_offset_x
            elif self.align == "right":
                text_rect.right = w - self.padding_x + self.text_offset_x
            else:
                text_rect.centerx = w // 2 + self.text_offset_x

            text_rect.centery = h // 2 + self.text_offset_y
            surface.blit(self._rendered_text, text_rect)
        else:
            self._rendered_text = None

        if self.border_color and self.border_width > 0:
            py.draw.rect(
                surface,
                resolve_color(self.border_color),
                (0, 0, w, h),
                width=self.border_width,
                border_radius=self.border_radius,
            )

        self._baked = surface
        self._dirty = False

    def _bake_gradient(self, surface: py.Surface, w: int, h: int) -> py.Surface:
        if not self.gradient:
            return surface

        def to_rgba(c: ColorSpec) -> tuple[int, int, int, int]:
            resolved = resolve_color(c)
            return (resolved.r, resolved.g, resolved.b, resolved.a)

        expected_corners: set[str] = {"corner1", "corner2", "corner3", "corner4"}

        if isinstance(self.gradient, dict):
            keys = set(self.gradient.keys())
            is_four_corner_attempt = len(keys) == 4 or any("corn" in k for k in keys)

            if is_four_corner_attempt:
                for k in keys:
                    if k not in expected_corners:
                        matches = difflib.get_close_matches(
                            k, expected_corners, n=1, cutoff=0.6
                        )
                        suggestion = f' Did you mean "{matches[0]}"?' if matches else ""
                        raise KeyError(f'KeyValue "{k}" is not recognized.{suggestion}')

        is_four_corner = isinstance(self.gradient, dict) and all(
            k in self.gradient for k in expected_corners
        )

        if is_four_corner and isinstance(self.gradient, dict):
            grad_dict: dict[str, ColorSpec] = self.gradient
            c00 = ti.math.vec4(*to_rgba(grad_dict["corner1"]))
            c10 = ti.math.vec4(*to_rgba(grad_dict["corner2"]))
            c01 = ti.math.vec4(*to_rgba(grad_dict["corner3"]))
            c11 = ti.math.vec4(*to_rgba(grad_dict["corner4"]))

            img_array = np.empty((h, w, 4), dtype=np.uint8)
            _bilinear_gradient_kernel(img_array, c00, c10, c01, c11, w, h)

            grad_surf = py.image.frombuffer(img_array.tobytes(), (w, h), "RGBA")
            surface.blit(grad_surf, (0, 0))
            return surface

        if isinstance(self.gradient, dict):
            colors = [to_rgba(v) for v in self.gradient.values()]
        else:
            colors = [to_rgba(c) for c in self.gradient]

        n = len(colors)
        if n == 0:
            return surface
        if n == 1:
            surface.fill(colors[0])
            return surface

        if self.gradient_dir == "vertical":
            strip = py.Surface((1, n), py.SRCALPHA)
            for i, color in enumerate(colors):
                strip.set_at((0, i), color)
        else:
            strip = py.Surface((n, 1), py.SRCALPHA)
            for i, color in enumerate(colors):
                strip.set_at((i, 0), color)

        scaled = py.transform.smoothscale(strip, (w, h))
        surface.blit(scaled, (0, 0))
        return surface

    def _auto_text_color(self) -> tuple[int, int, int]:
        """Automatically choose dark or light text based on background luminance."""
        base: ColorSpec | None = None
        if self.gradient and isinstance(self.gradient, dict):
            base = self.gradient.get("corner1")
        elif self._bg_color is not None:
            base = self._bg_color
        if base is None:
            return (61, 35, 46)
        resolved = resolve_color(base)
        r, g, b = resolved.r, resolved.g, resolved.b
        return (
            (20, 20, 20)
            if (0.299 * r + 0.587 * g + 0.114 * b) > 140
            else (61, 35, 46)
        )

    def _render_frosted_bg(self, screen: py.Surface) -> None:
        """Render a fast frosted-glass backdrop behind the label."""
        clip_rect = self.rect.clip(screen.get_rect())
        bw, bh = clip_rect.width, clip_rect.height
        if bw <= 0 or bh <= 0:
            return

        tick = self._blur_tick
        self._blur_tick = tick + 1
        cached = self._cached_frosted_out

        if cached is not None and cached.get_size() == (bw, bh) and (tick % 2 == 1):
            screen.blit(cached, clip_rect.topleft)
            return

        factor = max(2, int(round(self._blur_intensity * 12)))
        mid_w, mid_h = max(1, bw // 4), max(1, bh // 4)
        tiny_w, tiny_h = max(1, bw // factor), max(1, bh // factor)

        snap = screen.subsurface(clip_rect)
        step1 = py.transform.smoothscale(snap, (mid_w, mid_h))
        step2 = py.transform.smoothscale(step1, (tiny_w, tiny_h))
        frosted = py.transform.smoothscale(step2, (bw, bh))

        if self._blur_tint_alpha > 0.001 and self._cached_tint_surf is not None:
            tint_key = (
                bw,
                bh,
                self._blur_tint.r,
                self._blur_tint.g,
                self._blur_tint.b,
                int(self._blur_tint_alpha * 255),
            )
            if self._cached_tint_key != tint_key:
                tint_surf = py.Surface((bw, bh), py.SRCALPHA)
                tint_surf.fill((tint_key[2], tint_key[3], tint_key[4], tint_key[5]))
                self._cached_tint_surf = tint_surf
                self._cached_tint_key = tint_key
            frosted.blit(self._cached_tint_surf, (0, 0))
        elif self._blur_tint_alpha > 0.001:
            tint_key = (
                bw,
                bh,
                self._blur_tint.r,
                self._blur_tint.g,
                self._blur_tint.b,
                int(self._blur_tint_alpha * 255),
            )
            tint_surf = py.Surface((bw, bh), py.SRCALPHA)
            tint_surf.fill((tint_key[2], tint_key[3], tint_key[4], tint_key[5]))
            self._cached_tint_surf = tint_surf
            self._cached_tint_key = tint_key
            frosted.blit(self._cached_tint_surf, (0, 0))

        if self.border_radius > 0:
            mask_key = (bw, bh, self.border_radius)
            if self._cached_mask_key != mask_key or self._cached_mask is None:
                mask = py.Surface((bw, bh), py.SRCALPHA)
                py.draw.rect(
                    mask,
                    (255, 255, 255, 255),
                    (0, 0, bw, bh),
                    border_radius=self.border_radius,
                )
                self._cached_mask = mask
                self._cached_mask_key = mask_key

            masked = self._cached_mask.copy()
            masked.blit(frosted, (0, 0), special_flags=py.BLEND_RGBA_MIN)
            frosted = masked

        self._cached_frosted_out = frosted
        screen.blit(frosted, clip_rect.topleft)

    # --- lifecycle -------------------------------------------------------

    def draw(self, screen: py.Surface | None = None) -> None:
        if screen is None:
            screen = ctx.window
        if not self._visible:
            return
        if self._blur_intensity > 0.0:
            self._render_frosted_bg(screen)
        if self._dirty or self._baked is None:
            self.bake()
        if self._baked is not None:
            alpha = getattr(self, "_alpha", 255)
            if alpha < 255:
                faded = self._baked.copy()
                faded.set_alpha(alpha)
                screen.blit(faded, self.rect.topleft)
            else:
                screen.blit(self._baked, self.rect.topleft)

    # --- legacy shim -----------------------------------------------------

    def add_outer_border(
        self,
        color: ColorSpec = (255, 0, 255),
        width: int = 2,
        radius: int = 6,
    ) -> Self:
        """Apply an outer border color, width, and corner radius to the Label."""
        self.border_color = color
        self.border_width = max(0, int(width))
        self.border_radius = max(0, int(radius))
        self.bake()
        self._dirty = True
        log.debug(f"[{type(self).__name__}] ({self.uid})   Added a border with thikness {width} in the color {color} with radius {radius}")
        return self

    def blur(
        self,
        intensity: float = 1.0,
        tint: ColorSpec = (20, 18, 35),
        tint_alpha: float | None = None,
        static: bool = False,
    ) -> Self:
        """Enable frosted-glass blur behind this widget."""
        self._blur_intensity = max(0.0, float(intensity))
        self._blur_tint = resolve_color(tint)
        self._blur_tint_alpha = (
            min(0.65, 0.25 * self._blur_intensity)
            if tint_alpha is None
            else float(tint_alpha)
        )
        self._blur_static = bool(static)
        self._cached_frosted_out = None
        self._dirty = True
        log.debug(f"[Window] ({self.uid})   Enabled {tint} blur with intesity {intensity} and alpha {tint_alpha} and static is {static}")
        return self

    def resize(self, size: SizeSpec) -> None:
        w, h = resolve_size(size)
        self.rect.width = max(1, w)
        self.rect.height = max(1, h)
        self._dirty = True
        self.bake()