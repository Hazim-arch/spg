from __future__ import annotations

from typing import Any

from spg.core.interwidgets import InterWidgets
from spg.logger import log, log_created
from spg.widgettypes import W


class SGroup(InterWidgets):
    widget_type: W = W.LAYOUT

    def __init__(self, uid: str = "sgroup", widgets: list[Any] | tuple[Any, ...] = ()) -> None:
        super().__init__(uid)
        log_created(SGroup)
        self.widgets: list[Any] = list(widgets)

    @property
    def children(self) -> list[Any]:
        return list(self.widgets)

    def add(self, widget: Any) -> None:
        """Append a widget to the group if not already present."""
        if widget not in self.widgets:
            self.widgets.append(widget)
            log.debug(f"[SGroup] (self.uid)    Added {widget}")

    def remove(self, widget: Any) -> None:
        """Remove a widget from the group if present."""
        if widget in self.widgets:
            self.widgets.remove(widget)
            log.debug(f"[SGroup] (self.uid)    Removed {widget}")

    def move(self, dx: int, dy: int) -> None:
        """Shift all widgets with a `rect` by `(dx, dy)` and mark them dirty."""
        step_x, step_y = int(dx), int(dy)
        for widget in self.widgets:
            rect = getattr(widget, "rect", None)
            if rect is not None:
                rect.x += step_x
                rect.y += step_y
                if hasattr(widget, "_dirty"):
                    widget._dirty = True

    def animated_move(self, target_center: tuple[int, int], duration: float = 0.6) -> None:
        """Animate all widgets as a rigid group so the first widget's center reaches `target_center`."""
        if not self.widgets:
            return

        anchor = self.widgets[0]
        anchor_rect = getattr(anchor, "rect", None)
        if anchor_rect is None:
            return

        current_center = anchor_rect.center
        dx = int(target_center[0]) - current_center[0]
        dy = int(target_center[1]) - current_center[1]
        anim_duration = max(0.0, float(duration))

        for widget in self.widgets:
            animator = getattr(widget, "animator", None)
            rect = getattr(widget, "rect", None)
            if animator is not None and rect is not None:
                current_topleft = rect.topleft
                new_topleft = (current_topleft[0] + dx, current_topleft[1] + dy)
                animator.move_to(new_topleft, anim_duration)