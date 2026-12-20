from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pygame as py

from spg.logger import log
from spg.widgets.label import Label
from spg.widgettypes import ColorSpec, PosSpec, SizeSpec, W


class Button(Label):
    widget_type: W = W.BUTTON

    def __init__(
        self,
        uid: str = "button",
        text: str = "Click Me",
        callback: Callable[[], Any] | None = None,
        size: SizeSpec = (120, 50),
        pos: PosSpec = (100, 100),
        **kwargs: Any,
    ) -> None:
        self.uid: str = uid
        super().__init__(uid, text=text, size=size, pos=pos, **kwargs)

        self.callback: Callable[[], Any] | None = callback
        self._pressed: bool = False

        # Initialize highlighting attributes so they exist before .highlight() is called
        self.highlighting: bool = False
        self.highlighting_color: ColorSpec | None = None
        self._default_bg_color: ColorSpec | None = self.bg_color

    def handle_event(self, event: py.event.Event) -> None:
        if not self.enabled:
            return

        if event.type == py.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self._pressed = True
                if self.highlighting and self.highlighting_color is not None:
                    self._default_bg_color = self.bg_color
                    self.bg_color = self.highlighting_color

                if self.callback is not None:
                    log.debug(f"[Button] ({self.uid})   Pressed")
                    self.callback()

        elif event.type == py.MOUSEBUTTONUP and event.button == 1:
            if self._pressed:
                self._pressed = False
                if self.highlighting and self.bg_color != self._default_bg_color:
                    self.bg_color = self._default_bg_color