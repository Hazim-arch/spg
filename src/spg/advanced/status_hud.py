from __future__ import annotations

from spg.context import ctx
from spg.logger import log_created, log
from spg.widgets.label import Label
from spg.widgets.layout import HBox
from spg.widgettypes import W, ColorSpec, PosSpec


class StatusHUD(HBox):
    widget_type = W.STATUS_HUD

    def __init__(
        self,
        uid: str = "status_hud",
        pos: PosSpec = (10, 10),
        spacing: int = 8,
        *,
        bg_color: ColorSpec = (20, 20, 20),
        text_color: ColorSpec = (230, 230, 230),
        text_size: int = 14,
        alpha: int = 230,
        show_ms: bool = True,
        show_mouse: bool = False,
        show_dirty: bool = False,
    ):
        super().__init__(uid, pos=pos, spacing=spacing)

        self._alpha = max(0, min(255, int(alpha)))
        self.show_ms = bool(show_ms)
        self.show_mouse = bool(show_mouse)
        self.show_dirty = bool(show_dirty)

        self._last_fps_text = ""
        self._last_count_text = ""
        self._last_ms_text = ""
        self._last_mouse_text = ""
        self._last_dirty_text = ""

        def _make_pill(suffix: str, initial: str, width: int) -> Label:
            lbl = Label(
                f"{uid}_{suffix}",
                initial,
                size=(width, max(20, text_size + 10)),
                pos=(0, 0),
                color=bg_color,
                text_color=text_color,
                text_size=text_size,
            )
            lbl._alpha = self._alpha
            return lbl

        self.fps = _make_pill("fps", "FPS: --", 105)
        self.count = _make_pill("count", "Widgets: --", 135)
        self.add(self.fps)
        self.add(self.count)

        self.ms: Label | None = None
        if self.show_ms:
            self.ms = _make_pill("ms", "Frame: --ms", 125)
            self.add(self.ms)

        self.mouse: Label | None = None
        if self.show_mouse:
            self.mouse = _make_pill("mouse", "Pos: --,--", 135)
            self.add(self.mouse)

        self.dirty: Label | None = None
        if self.show_dirty:
            self.dirty = _make_pill("dirty", "Dirty: --", 110)
            self.add(self.dirty)

        log_created(
            self,
            uid=uid,
            pos=pos,
            spacing=spacing,
            bg_color=bg_color,
            alpha=self._alpha,
        )

    @property
    def alpha(self) -> int:
        return self._alpha

    @alpha.setter
    def alpha(self, value: int) -> None:
        self._alpha = max(0, min(255, int(value)))
        for pill in (self.fps, self.count, self.ms, self.mouse, self.dirty):
            if pill is not None:
                pill._alpha = self._alpha
                pill._dirty = True
        self._dirty = True
        log.debug(f"[SideBar] ({self.uid})    Changed alpha to {value}")

    def _set_pill_text(self, pill: Label | None, prev: str, new: str) -> str:
        if pill is None or new == prev:
            return prev
        pill.text = new
        pill.bake()
        pill._dirty = True
        self._dirty = True
        return new

    def update(self, dt: float) -> None:
        super().update(dt)
        if not ctx.has_app:
            return
        app = ctx.app

        fps_val = int(round(app.clock.get_fps()))
        self._last_fps_text = self._set_pill_text(
            self.fps, self._last_fps_text, f"FPS: {fps_val}"
        )

        widgets = getattr(app, "widgets", ())
        self._last_count_text = self._set_pill_text(
            self.count, self._last_count_text, f"Widgets: {len(widgets)}"
        )

        if self.ms is not None:
            ms_val = dt * 1000.0
            self._last_ms_text = self._set_pill_text(
                self.ms, self._last_ms_text, f"Frame: {ms_val:.1f}ms"
            )

        if self.mouse is not None:
            mx, my = getattr(ctx, "mouse_pos", (0, 0)) if hasattr(ctx, "mouse_pos") else (0, 0)
            self._last_mouse_text = self._set_pill_text(
                self.mouse, self._last_mouse_text, f"Pos: {mx},{my}"
            )

        if self.dirty is not None:
            dirty_count = sum(1 for w in widgets if getattr(w, "_dirty", False))
            self._last_dirty_text = self._set_pill_text(
                self.dirty, self._last_dirty_text, f"Dirty: {dirty_count}"
            )