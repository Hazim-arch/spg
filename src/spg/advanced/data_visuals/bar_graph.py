from __future__ import annotations

import pygame as py

from spg.core.renderable import Renderable
from spg.widgettypes import (
    W,
    resolve_pos,
    resolve_size,
    resolve_color,
    SizeSpec,
    PosSpec,
    ColorSpec,
)
from spg.logger import log_created, log
from spg.context import ctx


class BarGraph(Renderable):
    widget_type = W.BAR_GRAPH

    def __init__(
        self,
        uid: str = "BarGraph",
        size: SizeSpec = "half",
        pos: PosSpec = "center",
        bg_color: ColorSpec | None = None,
        padding: int = 12,
        text_size: int = 14,
        max_val: float = 100.0,
        grid_color: ColorSpec | None = None,
        text_color: ColorSpec | None = None,
        *,
        alpha: int = 255,
        border_color: ColorSpec | None = (244, 151, 178),
        border_width: int = 1,
        border_radius: int = 8,
        bar_radius: int = 4,
        bar_gap: int | None = None,
        grid_steps: int = 4,
        show_values: bool = False,
        text_font: py.font.Font | None = None,
    ):
        """Creates a Bar Graph."""
        self.uid = uid
        self._size_spec: SizeSpec = size
        self._pos_spec: PosSpec = pos

        w, h = resolve_size(size)
        x, y = resolve_pos(pos, (w, h))
        super().__init__(uid, py.Rect(x, y, w, h))

        self._bg_from_theme = bg_color is None
        if bg_color == None:
            self.bg_color = ctx.theme.get_active_color("BarGraph", fallback=(242, 184, 200))
        else:
            self.bg_color = resolve_color(bg_color)

        self._grid_from_theme = grid_color is None
        self.grid_color = ctx.theme.get_active_color("BarGraph", "grid_color", (242, 184, 200)) if grid_color is None else grid_color
        self._text_from_theme = text_color is None
        self.text_color = ctx.theme.get_active_color("BarGraph", "text_color", (242, 184, 200)) if text_color is None else text_color
        self._border_from_theme = border_color is not None
        self.border_color = ctx.theme.get_active_color("BarGraph", "border_color", (242, 184, 200)) if border_color is not None else None
        self.border_width = max(0, int(border_width))
        self.border_radius = max(0, int(border_radius))
        self.bar_radius = max(0, int(bar_radius))
        self.padding = max(0, int(padding))
        self.bar_gap = bar_gap
        self.grid_steps = max(1, int(grid_steps))
        self.show_values = bool(show_values)
        self.text_size = int(text_size)
        self.font: py.font.Font = text_font or py.font.SysFont("Arial", self.text_size)
        self.max_val = float(max_val)
        self._alpha: int = max(0, min(255, int(alpha)))

        self.bars: dict[str, dict] = {}
        self._cached_surf: py.Surface | None = None
        self._needs_bake = True

        log_created(
            self,
            uid=uid,
            size=size,
            pos=pos,
            bg_color=bg_color,
            alpha=self._alpha,
            max_val=max_val,
        )
        self.current_active = ctx.theme.active

    @property
    def alpha(self) -> int:
        return self._alpha

    @alpha.setter
    def alpha(self, value: int) -> None:
        self._alpha = max(0, min(255, int(value)))
        self._dirty = True
        log.debug(f"[BarGraph] ({self.uid})    Changed alpha to {value}")

    def _mark_dirty(self) -> None:
        self._needs_bake = True
        self._dirty = True

    # --- data ------------------------------------------------------------

    def add(
        self,
        label: str,
        value: float,
        color: ColorSpec | None = None,
        placement: str = "bottom",
    ) -> None:
        """Adds or updates a bar entry."""
        log.debug(f"[BarGraph] ({self.uid})    Added label {str} with value {value} in the color {color} at the {placement}")
        self.bars[str(label)] = {
            "value": float(value),
            "color": resolve_color(color) if color is not None else ctx.theme.get_active_color("BarGraph", "bar_color", (244, 151, 178)),
            "placement": placement,
        }
        self._mark_dirty()

    def set_data(self, data: dict) -> None:
        """Replaces current bar data."""
        log.debug(f"[BarGraph] ({self.uid})    Changed data to {data}")
        self.bars = {}
        for k, v in data.items():
            if isinstance(v, dict):
                self.add(
                    k,
                    v.get("value", 0.0),
                    v.get("color", ctx.theme.get_active_color("BarGraph", "bar_color", (244, 151, 178))),
                    v.get("placement", "bottom"),
                )
            else:
                self.add(k, v, ctx.theme.get_active_color("BarGraph", "bar_color", (244, 151, 178)), "bottom")
        self._mark_dirty()

    def clear_data(self) -> None:
        """Clears all bars."""
        log.debug(f"[BarGraph] ({self.uid})    Cleared data")
        self.bars.clear()
        self._mark_dirty()

    # --- size / position -------------------------------------------------

    def set_size(self, size: SizeSpec) -> None:
        """Sets widget size."""
        log.debug(f"[BarGraph] ({self.uid})    Changed size to {size}")
        self._size_spec = size
        w, h = resolve_size(size)
        self.rect.width, self.rect.height = max(1, int(w)), max(1, int(h))
        self._reflow_pos()
        self._mark_dirty()

    def set_pos(self, pos: PosSpec) -> None:
        """Sets widget position."""
        log.debug(f"[BarGraph] ({self.uid})    Changed position to {pos}")
        self._pos_spec = pos
        self._reflow_pos()
        self._dirty = True

    def _reflow_pos(self) -> None:
        if isinstance(self._pos_spec, str):
            x, y = resolve_pos(self._pos_spec, self.size)
            self.rect.x, self.rect.y = x, y

    def resize(self, size):
        if isinstance(self._size_spec, str):
            w, h = resolve_size(self._size_spec)
        else:
            w, h = size
        self.rect.width, self.rect.height = max(1, int(w)), max(1, int(h))
        self._reflow_pos()
        self._mark_dirty()

    # --- rendering -------------------------------------------------------

    def _bake(self) -> py.Surface:
        w, h = max(1, self.rect.width), max(1, self.rect.height)
        surf = py.Surface((w, h), py.SRCALPHA)

        bg = py.Color(self.bg_color)
        py.draw.rect(surf, bg, surf.get_rect(), border_radius=self.border_radius)

        if not self.bars:
            if self.border_color and self.border_width > 0:
                py.draw.rect(
                    surf,
                    py.Color(self.border_color),
                    surf.get_rect(),
                    width=self.border_width,
                    border_radius=self.border_radius,
                )
            return surf

        scale_max = self.max_val if self.max_val > 0 else 100.0
        n = len(self.bars)
        p = self.padding
        gap = p if self.bar_gap is None else max(0, int(self.bar_gap))
        label_h = max(18, self.font.get_height() + 4)
        top_pad = max(p, self.font.get_height() + 4) if self.show_values else p
        y_axis_w = 42

        avail_w = max(1, w - p - y_axis_w - (gap * max(0, n - 1)))
        bar_w = max(6, avail_w // max(1, n))
        avail_h = max(1, h - top_pad - p - label_h)

        start_x = p + y_axis_w
        end_x = max(start_x + 1, w - p)
        base_y = h - p - label_h

        for step in range(self.grid_steps + 1):
            ratio = step / self.grid_steps
            val_at_step = scale_max * ratio
            line_y = base_y - int(avail_h * ratio)

            py.draw.line(surf, py.Color(self.grid_color), (start_x, line_y), (end_x, line_y), 1)
            lbl_txt = self.font.render(f"{int(round(val_at_step))}", True, py.Color(self.text_color))
            lbl_rect = lbl_txt.get_rect(right=start_x - 6, centery=line_y)
            surf.blit(lbl_txt, lbl_rect)

        for i, (label, data) in enumerate(self.bars.items()):
            value = data["value"]
            color = py.Color(data["color"])

            clamped_val = max(0.0, min(value, scale_max))
            bar_h = int((clamped_val / scale_max) * avail_h)

            bx = start_x + i * (bar_w + gap)
            by = base_y - bar_h

            if bar_h > 0:
                eff_radius = min(self.bar_radius, bar_w // 2, bar_h // 2)
                py.draw.rect(
                    surf,
                    color,
                    py.Rect(bx, by, bar_w, bar_h),
                    border_radius=eff_radius,
                )

            if self.show_values:
                val_str = f"{value:g}"
                val_txt = self.font.render(val_str, True, py.Color(self.text_color))
                val_rect = val_txt.get_rect(centerx=bx + bar_w // 2, bottom=by - 2)
                surf.blit(val_txt, val_rect)

            txt = self.font.render(str(label), True, py.Color(self.text_color))
            txt_rect = txt.get_rect(centerx=bx + bar_w // 2, top=base_y + 3)
            surf.blit(txt, txt_rect)

        if self.border_color and self.border_width > 0:
            py.draw.rect(
                surf,
                py.Color(self.border_color),
                surf.get_rect(),
                width=self.border_width,
                border_radius=self.border_radius,
            )

        return surf

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        if not self.visible:
            return
        if self._needs_bake or self._cached_surf is None:
            self._cached_surf = self._bake()
            self._needs_bake = False

        out = self._cached_surf
        if self._alpha < 255:
            out = out.copy()
            out.set_alpha(self._alpha)
        screen.blit(out, self.rect.topleft)

    def update(self, dt: float):
        theme = getattr(ctx, "theme", None)
        active = getattr(theme, "active", None)
        if active is not None and active != self.current_active:
            self.current_active = active
            if self._bg_from_theme:
                self.bg_color = ctx.theme.get_active_color("BarGraph", fallback=(242, 184, 200))
            if self._grid_from_theme:
                self.grid_color = ctx.theme.get_active_color("BarGraph", "grid_color", (242, 184, 200))
            if self._text_from_theme:
                self.text_color = ctx.theme.get_active_color("BarGraph", "text_color", (242, 184, 200))
            if self._border_from_theme:
                self.border_color = ctx.theme.get_active_color("BarGraph", "border_color", (242, 184, 200))
            for bar in self.bars.values():
                if bar.get("from_theme"):
                    bar["color"] = ctx.theme.get_active_color("BarGraph", "bar_color", (244, 151, 178))
            self._mark_dirty()