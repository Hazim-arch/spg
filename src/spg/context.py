from __future__ import annotations
from typing import TYPE_CHECKING, Optional, Any

if TYPE_CHECKING:
    import pygame as py
    from spg.app import App
    from spg.widgets.theme import Theme


class _Context:
    __slots__ = ("_app", "_frame_event", "_theme")

    def __init__(self):
        self._app: Optional["App"] = None
        self._frame_event: Optional["py.event.Event"] = None
        self._theme: Any = None

    @property
    def app(self) -> "App":
        if self._app is None:
            raise RuntimeError(
                "No SPG App yet. Create one with spg.App(title) before "
                "using ctx.app, ctx.window, or ctx.size."
            )
        return self._app

    @property
    def theme(self) -> "Theme":
        if self._app is not None:
            return self._app.theme
        if self._theme is None:
            from spg.widgets.theme import Theme
            self._theme = Theme()
        return self._theme
        
    @app.setter
    def app(self, value: "App") -> None:
        self._app = value
    
    @property
    def has_app(self) -> bool:
        return self._app is not None
    
    @property
    def window(self) -> "py.Surface":
        return self.app.window.screen

    @property
    def size(self) -> tuple[int, int]:
        return self.app.window.size

    def set_event(self, event: Optional["py.event.Event"]) -> None:
        self._frame_event = event

    @property
    def event(self) -> Optional["py.event.Event"]:
        return self._frame_event

ctx = _Context()