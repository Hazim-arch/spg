from __future__ import annotations

import os
from typing import Any, Callable, Iterable, overload

import pygame as py

from spg.context import ctx
from spg.core.interwidgets import InterWidgets
from spg.core.renderable import Renderable
from spg.logger import set_debug, log, log_created, set_logging
from spg.widgettypes import SizeSpec
from spg.widgets.theme import Theme
from spg.widgets.window import Window
from spg.widgets.state import StateMachine

type WidgetType = Renderable | InterWidgets


class App:
    def __init__(
        self,
        title: str = "SPG",
        logging: bool = False,
        debug: bool = False,
        size: SizeSpec = (800, 600),
        theme: Theme | None = None,
    ) -> None:
        """Creates a the main loop helper funcitons and all the other stuff."""
        log_created(App, title=title, size=size, debug=debug)

        os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "hide"
        ctx.app = self
        if theme is not None:
            self.theme = theme
        elif getattr(ctx, "_theme", None) is not None:
            self.theme = ctx._theme
        else:
            self.theme = Theme()
        ctx._theme = self.theme

        self.window = Window("window", title, size=size)
        py.scrap.init()
        self._widgets: list[Renderable] = []
        self._by_uid: dict[str, Any] = {}
        self.clock = self.window.clock
        self.target_fps = 60
        self.state: StateMachine | None = None
        self._windows: list[Window] = []
        self._full_screen_dirty: bool = False
        self._last_window_bg: py.Color = py.Color(self.window.bg)

        if not logging:
            set_logging(False)
        else:
            set_logging(True)
        if debug:
            set_debug()

        self.delayed_tasks: list[dict[str, Any]] = []

    def invalidate_screen(self) -> None:
        """Request a full-window repaint and display flip on the next frame."""
        self._full_screen_dirty = True

    # --- registry --------------------------------------------------------

    @staticmethod
    def _children_of(widget: WidgetType | Window) -> Iterable[WidgetType | Window]:
        kids = getattr(widget, "children", None)
        if callable(kids):
            res = kids()
            if isinstance(res, Iterable):
                yield from res
        elif isinstance(kids, (list, tuple)):
            yield from kids

        items = getattr(widget, "items", None)
        if isinstance(items, list):
            for entry in items:
                if isinstance(entry, dict) and "widget" in entry:
                    yield entry["widget"]
                elif isinstance(entry, Renderable):
                    yield entry

    def _walk(self, root: WidgetType | Window) -> Iterable[WidgetType | Window]:
        seen = {id(root)}
        stack = [root]
        while stack:
            w = stack.pop()
            yield w
            for child in self._children_of(w):
                if id(child) in seen:
                    continue
                seen.add(id(child))
                stack.append(child)

    def _register(self, root: WidgetType | Window) -> None:
        for w in self._walk(root):
            uid = getattr(w, "uid", None)
            if uid is None:
                continue
            existing = self._by_uid.get(uid)
            if existing is not None and existing is not w:
                raise ValueError(
                    f"Duplicate widget uid {uid!r}: "
                    f"{type(existing).__name__} vs {type(w).__name__}"
                )
            self._by_uid[uid] = w

    def add(self, widget: Renderable) -> None:
        """Draws and adds its uid to the Window."""
        if widget not in self._widgets:
            self._widgets.append(widget)
        self._register(widget)
        widget._dirty = True
        log.info(f"[App] ({self.window.uid})    Added <{type(widget).__name__}: {widget.uid}>")

    def remove(self, widget: Renderable) -> None:
        """Deletes its visuals and removes its uid from the Window."""
        if widget in self._widgets:
            self._widgets.remove(widget)
            self._full_screen_dirty = True
            log.info(f"[App] ({self.window.uid})    Deleted <{type(widget).__name__}: {widget.uid}>")

            for w in self._walk(widget):
                uid = getattr(w, "uid", None)
                if uid is not None:
                    self._by_uid.pop(uid, None)

    def register(self, widget: WidgetType) -> None:
        """Register by uid without making it visible."""
        self._register(widget)
        log.debug(f"[App] ({self.window.uid})    Registered <{type(widget).__name__}: {widget.uid}>")

    @overload
    def get(self, uid: str) -> WidgetType: ...

    @overload
    def get[T: WidgetType](self, uid: str, cls: type[T]) -> T: ...

    def get(self, uid: str, cls: type[Any] | None = None) -> Any:
        """Get an object (Renderable or InterWidget) by its UID."""
        try:
            widget = self._by_uid[uid]
        except KeyError:
            raise KeyError(f"No widget found with uid {uid!r}") from None

        if cls is not None and not isinstance(widget, cls):
            raise TypeError(
                f"Widget {uid!r} is {type(widget).__name__}, expected {cls.__name__}"
            )
        return widget

    @property
    def widgets(self) -> list[Renderable]:
        return self._widgets

    # --- lifecycle -------------------------------------------------------

    def _repaint_full(self) -> None:
        self.window.fill()
        self.draw()
        for w in self._widgets:
            if not getattr(w, "visible", True):
                continue
            self._blit_widget(w, self.window.screen)
            w.draw_overlay(self.window.screen)
        self.window.flip()
        self.collect_dirty_rects(self._widgets, clear_dirty=True)
        self._full_screen_dirty = False
        self._last_window_bg = py.Color(self.window.bg)

    def _blit_widget(self, w: Any, screen: py.Surface) -> None:
        """Draw a widget, honoring w._alpha even if w.draw() overrides."""
        alpha = getattr(w, "_alpha", 255)
        surf = getattr(w, "surface", None)
        if alpha >= 255 or surf is None:
            w.draw(screen)
            return

        cache = getattr(w, "_alpha_surf_cache", None)
        key = (id(surf), surf.get_size(), alpha)
        if cache is None or cache[0] != key:
            faded = surf.copy()
            faded.set_alpha(alpha)
            cache = (key, faded)
            w._alpha_surf_cache = cache

        w.surface = cache[1]
        try:
            w.draw(screen)
        finally:
            w.surface = surf

    def run(self) -> None:
        if self.state is not None and hasattr(self.state, "start"):
            self.state.start()

        self.resize(self.window.size)
        self._repaint_full()

        while self.window.running:
            dt = self.clock.tick(self.target_fps) / 1000.0

            resized_to: tuple[int, int] | None = None
            for event in py.event.get():
                if event.type == py.QUIT:
                    self.window.running = False
                    continue
                if event.type == py.VIDEORESIZE:
                    resized_to = (event.w, event.h)
                    continue

                ctx.set_event(event)
                for w in self._widgets:
                    w.handle_event(event)
                self.events(event)

            if resized_to is not None:
                self.resize(resized_to)
                self._full_screen_dirty = True

            for task in self.delayed_tasks[:]:
                task["time_left"] -= dt
                if task["time_left"] <= 0:
                    self.delayed_tasks.remove(task)
                    if task["callback"]:
                        try:
                            task["callback"]()
                        except Exception as e:
                            log.error(f"[App] ({self.window.uid})    wait callback error: {e}")

            if hasattr(self.window, "animator") and hasattr(self.window.animator, "update"):
                self.window.animator.update(dt)

            curr_bg = py.Color(self.window.bg)
            if curr_bg != self._last_window_bg:
                self._full_screen_dirty = True

            pre_dirty_rects = [
                py.Rect(w.rect)
                for w in self._widgets
                if getattr(w, "_dirty", False) and getattr(w, "rect", None) is not None
            ]

            for w in self._widgets:
                w.update(dt)
            self.update(dt)
            dirty_rects = self.collect_dirty_rects(
                self._widgets,
                extra_rects=pre_dirty_rects,
                clear_dirty=True,
            )

            if self._full_screen_dirty or resized_to is not None:
                self._repaint_full()
            elif dirty_rects:
                for r in dirty_rects:
                    self.window.screen.fill(self.window.bg, r)
                self.draw()
                for w in self._widgets:
                    if not getattr(w, "visible", True):
                        continue
                    w_rect = getattr(w, "rect", None)
                    if w_rect is None or any(w_rect.colliderect(r) for r in dirty_rects):
                        self._blit_widget(w, self.window.screen)
                        w.draw_overlay(self.window.screen)
                self.present_dirty(dirty_rects)
                self._last_window_bg = curr_bg

        log.info("App closed")

    # --- hooks (override in subclass) ------------------------------------

    def events(self, ev: py.event.EventType) -> None:
        """Called once per frame, after events are dispatched to widgets."""

    def draw(self) -> None:
        """Called once per frame, after widget draw, before flip."""

    def resize(self, size: tuple[int, int]) -> None:
        """Called with the new (w, h) when the window is resized."""

    def update(self, dt: float) -> None:
        """Called with delta time every frame."""

    def wait(self, seconds: float, callback: Callable[[], Any]) -> None:
        """Non-blocking delay. Runs callback after 'seconds' without freezing the app."""
        self.delayed_tasks.append({
            "time_left": seconds,
            "callback": callback,
        })
        log.debug(f"[App] ({self.window.uid})    Added task (wait) {callback.__name__} that will be executed in the next {seconds}s")

    def rotate_widget(self, widget: Renderable, angle: float) -> None:
        """Rotates a widget's surface by a specified angle while preserving its center position."""
        if not hasattr(widget, "surface") or widget.surface is None:
            return

        center_pos = widget.rect.center
        widget.surface = py.transform.rotate(widget.surface, angle)
        widget.rect = widget.surface.get_rect(center=center_pos)
        widget._dirty = True
        log.debug(f"[App] ({self.window.uid})    rotated <{type(widget).__name__}: {widget.uid}> by {angle} degrees")

    def collect_dirty_rects(
        self,
        widgets: Iterable[Any] | None = None,
        extra_rects: Iterable[py.Rect] = (),
        *,
        clear_dirty: bool = True,
    ) -> list[py.Rect]:
        """Collects clipped, non-empty rects from widgets (and any extra rects).

        Also picks up the previous on-screen rect when a widget moved, so
        moving widgets don't leave ghosts, and unions in each active
        animation's render_rect() so overlays drawn outside the widget
        rect get presented too.
        """
        target_widgets = self._widgets if widgets is None else widgets
        screen_rect = self.window.screen.get_rect()
        dirty: list[py.Rect] = []

        def _emit(r: Any) -> None:
            if r is None:
                return
            clipped = py.Rect(r).clip(screen_rect)
            if clipped.width > 0 and clipped.height > 0:
                dirty.append(clipped)

        for w in target_widgets:
            rect = getattr(w, "rect", None)
            if rect is None:
                continue

            is_dirty = bool(getattr(w, "_dirty", False))
            prev = getattr(w, "_last_drawn_rect", None)
            moved = prev is not None and prev != rect

            if is_dirty or moved:
                _emit(rect)
                if moved:
                    _emit(prev)

            animator = getattr(w, "_animator", None)
            if animator is not None:
                for a in getattr(animator, "_active", ()):
                    rr = getattr(a, "render_rect", None)
                    if rr is None:
                        continue
                    extra = rr()
                    if extra is not None:
                        _emit(extra)

            if clear_dirty and hasattr(w, "_dirty"):
                w._dirty = False
            w._last_drawn_rect = py.Rect(rect)

        for r in extra_rects:
            _emit(r)

        return dirty

    def present_dirty(self, dirty_rects: list[py.Rect]) -> None:
        """Updates only the given dirty rects if non-empty."""
        if dirty_rects:
            py.display.update(dirty_rects)