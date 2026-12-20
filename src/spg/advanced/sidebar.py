from __future__ import annotations

import pygame as py

from spg.widgets.bar import Bar
from spg.widgettypes import (
    W,
    SizeSpec,
    PosSpec,
    ColorSpec,
    resolve_size,
    resolve_color,
)
from spg.logger import log_created, log
from spg.context import ctx


class Sidebar(Bar):
    widget_type = W.SIDEBAR
    THICKNESS = 20
    HANDLE_MIN = 20

    def __init__(
        self,
        uid: str,
        pos: PosSpec = (0, 0),
        size: SizeSpec = (THICKNESS, 300),
        bg_color: ColorSpec = (30, 30, 40),
        handle_color: ColorSpec = (100, 100, 120),
        handle_radius: int = 6,
        *,
        alpha: int = 255,
        handle_hover_color: ColorSpec | None = None,
    ):
        self.uid = uid
        super().__init__(uid, size=size, pos=pos, bg_color=bg_color)

        resolved_handle = resolve_color(handle_color)
        self.handle_color = (resolved_handle[0], resolved_handle[1], resolved_handle[2])
        if handle_hover_color is not None:
            resolved_hover = resolve_color(handle_hover_color)
            self.handle_hover_color: tuple[int, int, int] | None = (
                resolved_hover[0],
                resolved_hover[1],
                resolved_hover[2],
            )
        else:
            self.handle_hover_color = None

        self.handle_radius = max(0, int(handle_radius))
        self._alpha: int = max(0, min(255, int(alpha)))

        self.content_height = self.rect.height
        self.scroll_ratio = 0.0
        self._dragging = False
        self._drag_offset = 0
        self.handle_rect = py.Rect(
            self.rect.x,
            self.rect.y,
            self.rect.width,
            max(self.HANDLE_MIN, int(self.content_height * 0.2)),
        )
        self._recompute_handle()

        log_created(
            self,
            uid=uid,
            pos=pos,
            size=size,
            bg_color=bg_color,
            handle_color=handle_color,
            alpha=self._alpha,
        )

    @property
    def alpha(self) -> int:
        return self._alpha

    @alpha.setter
    def alpha(self, value: int) -> None:
        self._alpha = max(0, min(255, int(value)))
        self._dirty = True
        log.debug(f"[SideBar] (self.uid)    Changed alpha to {value}")

    # --- public ----------------------------------------------------------

    def attach_content(self, content_height: int) -> None:
        """Tell the sidebar how tall its scrollable content is."""
        self.content_height = max(int(content_height), self.viewport_height)
        self._recompute_handle()
        self._dirty = True
        log.debug(f"[SideBar] (self.uid)    Attached Content Height {content_height}")

    def set_scroll_ratio(self, ratio: float) -> None:
        """Set scroll progress in [0.0, 1.0]."""
        self.scroll_ratio = max(0.0, min(1.0, float(ratio)))
        self._sync_handle_y()
        self._dirty = True
        log.debug(f"[SideBar] (self.uid)    Changed scrool ratio to {ratio}")

    @property
    def viewport_height(self) -> int:
        return self.rect.height

    @property
    def scroll_y(self) -> int:
        return int(
            self.scroll_ratio * max(0, self.content_height - self.viewport_height)
        )

    # --- internals -------------------------------------------------------

    def _recompute_handle(self) -> None:
        self.handle_rect.x = self.rect.x
        self.handle_rect.width = self.rect.width
        if self.content_height <= self.viewport_height:
            self.handle_rect.height = self.rect.height
            self.scroll_ratio = 0.0
        else:
            ratio = self.viewport_height / self.content_height
            self.handle_rect.height = max(
                self.HANDLE_MIN, min(self.rect.height, int(self.rect.height * ratio))
            )
        self._sync_handle_y()

    def _sync_handle_y(self) -> None:
        track = self.rect.height - self.handle_rect.height
        if track <= 0:
            self.handle_rect.y = self.rect.y
            return
        self.handle_rect.y = self.rect.y + int(self.scroll_ratio * track)

    def _clamp_and_ratio(self) -> None:
        top = self.rect.y
        bottom = self.rect.bottom - self.handle_rect.height
        self.handle_rect.y = max(top, min(self.handle_rect.y, bottom))
        track = self.rect.height - self.handle_rect.height
        if track > 0:
            self.scroll_ratio = (self.handle_rect.y - self.rect.y) / track
        else:
            self.scroll_ratio = 0.0

    # --- lifecycle -------------------------------------------------------

    def handle_event(self, event) -> None:
        if not self.enabled or not self.visible:
            return
        if event.type == py.MOUSEBUTTONDOWN and event.button == 1:
            if self.handle_rect.collidepoint(event.pos):
                self._dragging = True
                self._drag_offset = event.pos[1] - self.handle_rect.y
                self._dirty = True
            elif self.rect.collidepoint(event.pos):
                self.handle_rect.centery = event.pos[1]
                self._clamp_and_ratio()
                self._dirty = True
        elif event.type == py.MOUSEBUTTONUP and event.button == 1:
            if self._dragging:
                self._dragging = False
                self._dirty = True
        elif event.type == py.MOUSEMOTION and self._dragging:
            self.handle_rect.y = event.pos[1] - self._drag_offset
            self._clamp_and_ratio()
            self._dirty = True
        elif event.type == py.MOUSEWHEEL:
            pointer = getattr(event, "pos", None) or py.mouse.get_pos()
            if self.rect.collidepoint(pointer):
                self.scroll_ratio -= event.y * 0.05
                self.scroll_ratio = max(0.0, min(1.0, self.scroll_ratio))
                self._sync_handle_y()
                self._dirty = True

    def resize(self, size: SizeSpec) -> None:
        _w, h = resolve_size(size)
        self.rect.height = max(1, int(h))
        self.rect.width = self.THICKNESS
        self._recompute_handle()
        if hasattr(self, "_reposition"):
            self._reposition()
        if hasattr(self, "bake"):
            self.bake()
        self._dirty = True

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        if not self.visible:
            return

        active_handle = self.handle_color
        if self.handle_hover_color is not None and (
            self._dragging or self.handle_rect.collidepoint(py.mouse.get_pos())
        ):
            active_handle = self.handle_hover_color

        if self._alpha < 255:
            overlay = py.Surface((self.rect.width, self.rect.height), py.SRCALPHA)
            prev_alpha = getattr(self, "_alpha", 255)
            self._alpha = 255
            try:
                super().draw(overlay)
            finally:
                self._alpha = prev_alpha
            local_handle = self.handle_rect.move(-self.rect.x, -self.rect.y)
            py.draw.rect(
                overlay,
                (*active_handle, 255),
                local_handle,
                border_radius=self.handle_radius,
            )
            overlay.set_alpha(self._alpha)
            screen.blit(overlay, self.rect.topleft)
            return

        super().draw(screen)
        py.draw.rect(
            screen,
            active_handle,
            self.handle_rect,
            border_radius=self.handle_radius,
        )

    def draw_overlay(self, screen: py.Surface) -> None:
        super().draw_overlay(screen)