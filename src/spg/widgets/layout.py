from __future__ import annotations

import pygame as py

from spg.context import ctx
from spg.core.renderable import Renderable
from spg.logger import log, log_created
from typing import Iterable
from spg.widgettypes import PosSpec, W, resolve_pos


class _Box(Renderable):
    widget_type: W = W.LAYOUT

    def __init__(
        self,
        uid: str = "FlexBox",
        pos: PosSpec = (0, 0),
        spacing: int = 10,
    ) -> None:
        self._spacing: int = max(0, int(spacing))
        x, y = resolve_pos(pos)
        super().__init__(uid, py.Rect(x, y, 0, 0))
        self.children: list[Renderable] = []
        log_created(type(self).__name__, uid=uid, pos=pos, spacing=spacing)

    def add(self, child: Renderable | Iterable[Renderable]) -> None:
        if isinstance(child, Renderable):
            if child not in self.children:
                self.children.append(child)
                self.reposition()
                self._dirty = True
                log.debug(f"[{type(self).__name__}] ({self.uid})   Added {child}")
        elif isinstance(child, Iterable):
            added = False
            for w in child:
                if isinstance(w, Renderable) and w not in self.children:
                    self.children.append(w)
                    added = True
            if added:
                self.reposition()
                self._dirty = True
                log.debug(f"[{type(self).__name__}] ({self.uid})   Added batch of {len(self.children)} children")

    def remove(self, child: Renderable) -> None:
        if child in self.children:
            self.children.remove(child)
            self.reposition()
            self._dirty = True
            log.debug(f"[{type(self).__name__}] ({self.uid})   Removed {child}")

    def reposition(self) -> None:
        pass

    @property
    def spacing(self) -> int:
        return self._spacing

    @spacing.setter
    def spacing(self, v: int) -> None:
        self._spacing = max(0, int(v))
        self.reposition()
        self._dirty = True

    def handle_event(self, event: py.event.Event) -> None:
        for c in self.children:
            c.handle_event(event)

    def update(self, dt: float) -> None:
        super().update(dt)
        for c in self.children:
            c.update(dt)

    def draw(self, screen: py.Surface | None = None) -> None:
        if screen is None:
            screen = ctx.window
        if not getattr(self, "_visible", True):
            return
        for c in self.children:
            if getattr(c, "_visible", True):
                c.draw(screen)

    def draw_overlay(self, screen: py.Surface) -> None:
        super().draw_overlay(screen)
        for c in self.children:
            if getattr(c, "_visible", True):
                c.draw_overlay(screen)

    @property
    def pos(self) -> tuple[int, int]:
        return (self.rect.x, self.rect.y)

    @pos.setter
    def pos(self, v: PosSpec) -> None:
        x, y = resolve_pos(v)
        self.rect.x, self.rect.y = x, y
        self._dirty = True
        self.reposition()
        log.debug(f"[{type(self).__name__}] ({self.uid})   Changed position to {v}")

class HBox(_Box):
    widget_type: W = W.HBOX

    def reposition(self) -> None:
        x: int = self.rect.x
        y: int = self.rect.y
        max_height: int = 0
        total_width: int = 0

        for c in self.children:
            c.rect.x = x
            c.rect.y = y
            if hasattr(c, "_dirty"):
                c._dirty = True
            if isinstance(c, _Box):
                if hasattr(c, "reposition") and callable(c.reposition):
                    c.reposition()
            step = c.rect.width + self.spacing
            x += step
            total_width += step
            if c.rect.height > max_height:
                max_height = c.rect.height

        self.rect.width = max(0, total_width - self.spacing) if self.children else 0
        self.rect.height = max_height
        
class VBox(_Box):
    widget_type: W = W.VBOX

    def reposition(self) -> None:
        x: int = self.rect.x
        y: int = self.rect.y
        max_width: int = 0
        total_height: int = 0

        for c in self.children:
            c.rect.x = x
            c.rect.y = y
            if hasattr(c, "_dirty"):
                c._dirty = True
            step = c.rect.height + self.spacing
            y += step
            total_height += step
            if c.rect.width > max_width:
                max_width = c.rect.width

        self.rect.width = max_width
        self.rect.height = max(0, total_height - self.spacing) if self.children else 0