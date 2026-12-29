from __future__ import annotations

import pygame as py

from spg.context import ctx
from spg.logger import log, log_created
from spg.widgettypes import ColorSpec, SizeSpec, W, resolve_color, resolve_size
from spg.core.animation import Animator


class Window:
    widget_type: W = W.WINDOW

    def __init__(
        self,
        uid: str = "Window",
        title: str = "SPG Window",
        size: SizeSpec = (800, 600),
        bg: ColorSpec | None = None,
    ) -> None:
        """Create the main Pygame display window and initialize its backdrop."""

        self.uid: str = uid
        if not py.get_init():
            py.init()
        py.display.set_caption(title)

        w, h = resolve_size(size)
        w, h = max(1, int(w)), max(1, int(h))
        self._screen: py.Surface = py.display.set_mode((w, h), py.RESIZABLE)
        self._clock: py.time.Clock = py.time.Clock()

        if bg is None:
            self._bg: py.Color = ctx.theme.get_active_color("Window", "bg_color", fallback=ctx.theme.get_active_color("_base", "bg_color"))
        else:
            self._bg = resolve_color(bg)

        self.running: bool = True
        self._screen.fill(self._bg)
        self._dirty: bool = True
        self.animator = Animator(self)
        log_created(Window, uid=uid, title=title, size=(w, h), bg=self._bg)
    # --- access ----------------------------------------------------------

    @property
    def size(self) -> tuple[int, int]:
        return self._screen.get_size()

    @size.setter
    def size(self, value: SizeSpec):
        py.display.set_mode(resolve_size(value))

    @property
    def width(self) -> int:
        return self._screen.get_width()

    @width.setter
    def width(self, value: int):
        py.display.set_mode((value, self.height))

    @property
    def height(self) -> int:
        return self._screen.get_height()

    @height.setter
    def height(self, value: int):
        py.display.set_mode((self.width, value))

    @property
    def screen(self) -> py.Surface:
        return self._screen

    @property
    def clock(self) -> py.time.Clock:
        return self._clock

    @property
    def title(self) -> str:
        return py.display.get_caption()[0] or ""

    @title.setter
    def title(self, value: str) -> None:
        log.debug(f"[Window] ({self.uid})    Changed title to {value!r}")
        py.display.set_caption(value)

    @property
    def bg(self) -> py.Color:
        return self._bg

    @bg.setter
    def bg(self, color: ColorSpec) -> None:
        resolved = resolve_color(color)
        self._bg = resolved
        if hasattr(self, "_screen") and self._screen is not None:
            self._screen.fill(self._bg)
        log.debug(f"[Window] ({self.uid})    Changed bg to {self._bg}")
        self._dirty = True

    # --- lifecycle -------------------------------------------------------

    def fill(self, color: ColorSpec | None = None) -> None:
        if color is None:
            self._screen.fill(self._bg)
        else:
            self._screen.fill(resolve_color(color))
        self._dirty = True

    def flip(self) -> None:
        py.display.flip()

    def close(self) -> None:
        log.debug(f"[Window] ({self.uid})    Closed")
        self.running = False
        py.quit()