from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pygame as py

from spg.core.interwidgets import InterWidgets
from spg.core.renderable import Renderable
from spg.logger import log, log_created
from spg.widgettypes import THEMES, ColorSpec, resolve_color

SchemeDict = dict[str, dict[str, dict[str, Any]]]


def _default_scheme() -> SchemeDict:
    """Return a deep copy of the built-in THEMES registry so each Theme instance can mutate safely."""
    return {
        theme_name: {
            widget_name: dict(props)
            for widget_name, props in widgets.items()
        }
        for theme_name, widgets in THEMES.items()
    }


class Theme(InterWidgets):
    """InterWidget that manages theme schemes, active theme switching, JSON I/O, live styling, and animations."""

    def __init__(
        self,
        uid: str = "theme",
        scheme: SchemeDict | None = None,
        active: str = "cherry blossom",
        animations: bool = True,
    ) -> None:
        super().__init__(uid)
        self._scheme: SchemeDict = _default_scheme() if scheme is None else scheme
        self._active: str = active if active in self._scheme else next(iter(self._scheme), "cherry blossom")
        self.animations_enabled: bool = bool(animations)
        self.not_themed = []

        log_created(
            self,
            uid=uid,
            active=self._active,
            themes=list(self._scheme.keys()),
            animations=self.animations_enabled,
        )

    def expect_widgets(self, widgets: Renderable | list[Renderable] | str | list[str]) -> None:
        items = [widgets] if not isinstance(widgets, list) else widgets
        for widget in items:
            if widget not in self.not_themed:
                self.not_themed.append(widget)
    
    @property
    def scheme(self) -> SchemeDict:
        """Return the full theme dictionary: {theme_name: {widget_name: {attr: value}}}."""
        return self._scheme

    @scheme.setter
    def scheme(self, new_scheme: SchemeDict) -> None:
        self._scheme = new_scheme
        if self._active not in self._scheme and self._scheme:
            self._active = next(iter(self._scheme))
        log.debug(f"[Theme] ({self.uid})   Replaced theme scheme with keys {list(new_scheme.keys())}")

    @property
    def active(self) -> str:
        """Return the active theme name."""
        return self._active

    def set_active(self, name: str, duration: float = 0.2, *, animate: bool = True) -> "Theme":
        """Switch the active theme by name and refresh Window and registered widgets."""
        if name not in self._scheme:
            available = ", ".join(self._scheme.keys())
            log.warning(f"[Theme] ({self.uid})   Unknown theme {name!r}; available: [{available}]")
            return self
        self._active = name
        self.sync_registry()
        log.debug(f"[Theme] ({self.uid})   Active theme changed to {name!r}")

        from spg.context import ctx

        if ctx.has_app:
            app = ctx.app
            win = getattr(app, "window", None)
            if win is not None and hasattr(win, "bg"):
                target_bg = self.color(
                    "Window",
                    "bg_color",
                    fallback=self.color("_base", "bg_color", theme_name=name),
                    theme_name=name,
                )
                win_anim = getattr(win, "animator", None)
                if (
                    animate
                    and self.animations_enabled
                    and duration > 0
                    and win_anim is not None
                    and hasattr(win_anim, "change_color")):

                    win_anim.change_color("bg", (target_bg.r, target_bg.g, target_bg.b), duration)
                else:
                    win.bg = target_bg

            for widget in getattr(app, "widgets", ()):
                uid = getattr(widget, "uid", None)
                if widget in self.not_themed or (uid is not None and uid in self.not_themed):
                    continue
                self.apply_to(widget, theme_name=name, animate=animate, duration=duration)
        return self

    def sync_registry(self) -> None:
        """Keep spg.widgettypes.THEMES aligned with this Theme instance."""
        THEMES.clear()
        for t_name, widgets in self._scheme.items():
            THEMES[t_name] = {
                w_name: dict(props)
                for w_name, props in widgets.items()
            }
        log.debug(f"[Theme] ({self.uid})   Synced {len(THEMES)} themes into widgettypes.THEMES")

    def register_theme(self, name: str, palette: dict[str, dict[str, Any]], *, set_as_active: bool = False) -> "Theme":
        """Add or update a named theme inside the scheme. Chainable."""
        self._scheme[name] = {w_name: dict(props) for w_name, props in palette.items()}
        log.debug(f"[Theme] ({self.uid})   Registered theme {name!r} with widgets={list(palette.keys())}")
        if set_as_active:
            self.set_active(name)
        return self

    def get_widget_style(self, widget_name: str, theme_name: str | None = None) -> dict[str, Any]:
        """Return merged (_base + widget) style attributes for a widget under the target theme."""
        t_name = theme_name or self._active
        theme_map = self._scheme.get(t_name, {})
        merged: dict[str, Any] = dict(theme_map.get("_base", {}))
        merged.update(theme_map.get(widget_name, {}))
        return merged

    def color(
        self,
        widget_name: str,
        attr: str = "bg_color",
        fallback: ColorSpec = (255, 228, 236),
        theme_name: str | None = None,
    ) -> py.Color:
        """Resolve a themed color attribute to a pygame.Color."""
        style = self.get_widget_style(widget_name, theme_name=theme_name)
        raw = style.get(attr, fallback)
        return resolve_color(raw)

    # --- Theme Application & JSON I/O --------------------------------------

    def apply_to(
        self,
        widget: Any,
        theme_name: str | None = None,
        *,
        animate: bool = True,
        duration: float = 0.25,
    ) -> Any:
        """Apply matching theme attributes (bg_color, text_color, border_color) to an existing widget."""
        widget_cls_name = type(widget).__name__
        style = self.get_widget_style(widget_cls_name, theme_name=theme_name)
        if not style:
            return widget

        animator = getattr(widget, "animator", None)
        should_animate = (
            animate
            and self.animations_enabled
            and duration > 0
            and animator is not None
            and hasattr(animator, "change_color")
        )

        changed = False
        for key in ("bg_color", "text_color", "border_color"):
            if key in style and hasattr(widget, key):
                val = style[key]
                if should_animate:
                    resolved = resolve_color(val)
                    rgb = (resolved.r, resolved.g, resolved.b)
                    if animator is not None:
                        animator.change_color(key, rgb, duration)
                else:
                    setattr(widget, key, val)
                changed = True

        if changed:
            if not should_animate:
                if hasattr(widget, "bake") and callable(widget.bake):
                    widget.bake()
            if hasattr(widget, "_dirty"):
                widget._dirty = True
            log.debug(f"[Theme] ({self.uid})   Applied theme {theme_name or self._active!r} to widget uid={getattr(widget, 'uid', '?')!r}")
        return widget

    def to_json(self, indent: int = 2) -> str:
        """Serialize the theme scheme to a JSON string."""
        return json.dumps(self._scheme, indent=indent, default=list)

    def save_json(self, path: str | Path, indent: int = 2) -> Path:
        """Write the theme scheme to a JSON file."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.to_json(indent=indent), encoding="utf-8")
        log.debug(f"[Theme] ({self.uid})   Saved theme JSON to {str(target)!r}")
        return target

    @classmethod
    def from_json(
        cls,
        path: str | Path,
        uid: str = "theme",
        active: str = "cherry blossom",
        animations: bool = True,
    ) -> "Theme":
        """Load a Theme instance from a JSON file."""
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        instance = cls(uid=uid, scheme=raw, active=active, animations=animations)
        log.debug(f"[Theme] ({instance.uid})   Loaded theme JSON from {str(path)!r}")
        return instance