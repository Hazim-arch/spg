from __future__ import annotations
from typing import Optional, Callable

import pygame as py

from spg.core.renderable import Renderable
from spg.widgets.label import Label
from spg.widgets.text_box import TextBox
from spg.widgettypes import (
    W,
    resolve_pos,
    resolve_size,
    PosSpec,
    SizeSpec,
    ColorSpec,
)
from spg.logger import log, log_created
from spg.context import ctx


class SearchBar(Renderable):
    widget_type = W.SEARCH_BAR

    # Cherry blossom palette defaults
    BLOSSOM_BG: tuple[int, int, int] = (255, 228, 236)
    BLOSSOM_TEXT: tuple[int, int, int] = (61, 35, 46)
    BLOSSOM_BORDER: tuple[int, int, int] = (244, 151, 178)

    def __init__(
        self,
        uid: str,
        pos: PosSpec = (0, 0),
        size: SizeSpec = (300, 40),
        placeholder: str = "Search...",
        bg_color: ColorSpec = BLOSSOM_BG,
        text_color: ColorSpec = BLOSSOM_TEXT,
        text_font: py.font.Font | None = None,
        on_search: Optional[Callable[[str], None]] = None,
        *,
        alpha: int = 255,
        border_color: ColorSpec | None = BLOSSOM_BORDER,
        border_radius: int = 8,
        spacing: int = 4,
        input_padding: int = 5,
    ):
        """Creates a search bar with search options."""
        self.uid = uid
        w, h = resolve_size(size)
        x, y = resolve_pos(pos, (w, h))
        super().__init__(uid, py.Rect(x, y, w, h))

        self.on_search = on_search if callable(on_search) else None
        self.results: list[Renderable] = []
        self.show_results = False
        self._spacing = max(0, int(spacing))
        self._input_padding = max(0, int(input_padding))
        self._alpha: int = max(0, min(255, int(alpha)))

        pad2 = self._input_padding * 2
        self.bg = Label(
            f"{uid}_bg",
            "",
            size=(w, h),
            pos=(x, y),
            color=bg_color,
            border_color=border_color,
            border_radius=border_radius,
        )
        self.input = TextBox(
            f"{uid}_input",
            text="",
            pos=(x + self._input_padding, y + self._input_padding),
            size=(max(1, w - pad2), max(1, h - pad2)),
            font=text_font,
            text_color=text_color,
            placeholder=placeholder,
            on_submit=self._submit,
        )
        self._sync_child_alpha()

        log_created(
            self,
            uid=uid,
            pos=pos,
            size=size,
            bg_color=bg_color,
            alpha=self._alpha,
        )

    @property
    def alpha(self) -> int:
        return self._alpha

    @alpha.setter
    def alpha(self, value: int) -> None:
        self._alpha = max(0, min(255, int(value)))
        self._sync_child_alpha()
        self._dirty = True
        log.debug(f"[SearchBar] ({self.uid})    Changed alpha to {value}")

    def _sync_child_alpha(self) -> None:
        self.bg._alpha = self._alpha
        self.input._alpha = self._alpha
        for r in self.results:
            r._alpha = self._alpha

    # --- results ---------------------------------------------------------

    def add_result(self, widget: TextBox | Label):
        """Adds a result widget to the search bar."""
        log.debug(f"[SearchBar] ({self.uid})    Added result {widget.text}")
        widget._alpha = self._alpha
        self.results.append(widget)
        self._reflow()
        if ctx.has_app:
            ctx.app.register(widget)
        self._dirty = True
        return widget

    def clear_results(self) -> None:
        """Clears all result widgets."""
        log.debug(f"[SearchBar] ({self.uid})    Cleared results")
        self.results.clear()
        self._dirty = True

    def set_results_visible(self, visible: bool) -> None:
        """Sets visibility of result widgets."""
        log.debug(f"[SearchBar] ({self.uid})    Changed visiblity {visible}")
        self.show_results = bool(visible)
        for r in self.results:
            r._dirty = True
        self._dirty = True

    def _reflow(self) -> None:
        y = self.rect.bottom + self._spacing
        for r in self.results:
            r.rect.x = self.rect.x
            r.rect.y = y
            r._dirty = True
            y += r.rect.height + self._spacing

    def _submit(self, text: str) -> None:
        log.debug(f"[SearchBar] ({self.uid})    Submited query {text}")
        if self.on_search is not None:
            self.on_search(text)

    # --- App walk hook ---------------------------------------------------

    @property
    def children(self):
        """Returns background, input, and result widgets."""
        return [self.bg, self.input, *self.results]

    # --- lifecycle -------------------------------------------------------

    def handle_event(self, event) -> None:
        super().handle_event(event)
        if not self.enabled or not self.visible:
            return
        self.input.handle_event(event)
        if self.show_results:
            for r in self.results:
                r.handle_event(event)

    def update(self, dt: float) -> None:
        super().update(dt)
        self.input.update(dt)
        if self.show_results:
            for r in self.results:
                r.update(dt)

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        if not self.visible:
            return
        super().draw(screen)
        self.bg.draw(screen)
        self.input.draw(screen)
        if self.show_results:
            for r in self.results:
                if getattr(r, "visible", True):
                    r.draw(screen)

    def draw_overlay(self, screen: py.Surface) -> None:
        super().draw_overlay(screen)
        self.input.draw_overlay(screen)
        if self.show_results:
            for r in self.results:
                if getattr(r, "visible", True):
                    r.draw_overlay(screen)

    def resize(self, size):
        w, h = resolve_size(size) if isinstance(size, str) else (max(1, int(size[0])), max(1, int(size[1])))
        self.rect.width, self.rect.height = w, h
        self.bg.rect = py.Rect(self.rect.x, self.rect.y, w, h)
        self.bg.bake()
        self.bg._dirty = True

        pad2 = self._input_padding * 2
        self.input.rect.x = self.rect.x + self._input_padding
        self.input.rect.y = self.rect.y + self._input_padding
        self.input.rect.width = max(1, w - pad2)
        self.input.rect.height = max(1, h - pad2)
        self.input.bake()
        self.input._dirty = True

        self._reflow()
        self._dirty = True