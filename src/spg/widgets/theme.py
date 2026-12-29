from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import yaml

import pygame as py

from spg.core.interwidgets import InterWidgets
from spg.core.renderable import Renderable
from spg.logger import log, log_created
from spg.widgettypes import ColorSpec, resolve_color, FullThemeDict, ThemeSpec, validate_theme_scheme
from pathlib import Path


THEMES: dict[str, dict[str, dict[str, Any]]] = {
    "cherry blossom": {
        "_base": {
            "bg_color": (255, 228, 236),
            "text_color": (61, 35, 46),
            "border_color": (251, 111, 146),
            "accent_color": (255, 133, 161),
            "hover_color": (255, 209, 224),
        },
        "Label": {
            "bg_color": (252, 162, 190),
            "text_color": (61, 35, 46),
            "border_color": (244, 151, 178),
        },
        "Button": {
            "bg_color": (255, 209, 224),
            "text_color": (61, 35, 46),
            "border_color": (251, 111, 146),
            "hover_color": (255, 179, 203),
        },
        "TextBox": {
            "bg_color": (255, 245, 248),
            "text_color": (61, 35, 46),
            "border_color": (244, 151, 178),
            "placeholder_color": (155, 110, 128),
        },
        "SearchBar": {
            "bg_color": (255, 245, 248),
            "text_color": (61, 35, 46),
            "border_color": (251, 111, 146),
        },
        "Sidebar": {
            "bg_color": (255, 228, 236),
            "handle_color": (251, 111, 146),
            "handle_hover_color": (230, 82, 120),
        },
        "Bar": {
            "bg_color": (255, 218, 230),
            "text_color": (61, 35, 46),
            "border_color": (244, 151, 178),
        },
        "BarGraph": {
            "bg_color": (255, 245, 248),
            "bar_color": (244, 151, 178),
            "text_color": (61, 35, 46),
            "grid_color": (181, 101, 118),
        },
        "StatusHUD": {
            "bg_color": (61, 35, 46),
            "text_color": (255, 228, 236),
            "border_color": (251, 111, 146),
        },
        "FileDrop": {
            "bg_color": (255, 240, 245),
            "text_color": (61, 35, 46),
            "border_color": (251, 111, 146),
            "hover_color": (255, 218, 230),
        },
        "Image": {
            "bg_color": (255, 228, 236),
            "text_color": (61, 35, 46),
            "border_color": (251, 111, 146),
            "accent_color": (255, 133, 161),
        },
        "Canvas": {
            "bg_color": (255, 250, 252),
            "grid_color": (244, 205, 218),
            "axis_color": (251, 111, 146),
        },
        "Tooltip": {
            "bg_color": (255, 228, 236),
            "text_color": (61, 35, 46),
            "border_color": (251, 111, 146),
        },
    },
    "midnight": {
        "_base": {
            "bg_color": (28, 31, 46),
            "text_color": (241, 245, 249),
            "border_color": (99, 102, 241),
            "accent_color": (129, 140, 248),
            "hover_color": (42, 47, 68),
        },
        "Label": {
            "bg_color": (28, 31, 46),
            "text_color": (241, 245, 249),
            "border_color": (63, 69, 99),
        },
        "Button": {
            "bg_color": (42, 47, 68),
            "text_color": (248, 250, 252),
            "border_color": (99, 102, 241),
            "hover_color": (67, 73, 104),
        },
        "TextBox": {
            "bg_color": (20, 22, 34),
            "text_color": (241, 245, 249),
            "border_color": (79, 86, 122),
            "placeholder_color": (130, 140, 165),
        },
        "SearchBar": {
            "bg_color": (20, 22, 34),
            "text_color": (241, 245, 249),
            "border_color": (99, 102, 241),
        },
        "Sidebar": {
            "bg_color": (22, 24, 36),
            "handle_color": (99, 102, 241),
            "handle_hover_color": (129, 140, 248),
        },
        "Bar": {
            "bg_color": (22, 24, 36),
            "text_color": (241, 245, 249),
            "border_color": (55, 60, 85),
        },
        "BarGraph": {
            "bg_color": (20, 22, 34),
            "bar_color": (99, 102, 241),
            "text_color": (241, 245, 249),
            "grid_color": (100, 116, 139),
        },
        "StatusHUD": {
            "bg_color": (15, 17, 26),
            "text_color": (226, 232, 240),
            "border_color": (99, 102, 241),
        },
        "FileDrop": {
            "bg_color": (24, 27, 40),
            "text_color": (226, 232, 240),
            "border_color": (99, 102, 241),
            "hover_color": (38, 43, 64),
        },
        "Image": {
            "bg_color": (28, 31, 46),
            "text_color": (241, 245, 249),
            "border_color": (99, 102, 241),
            "accent_color": (129, 140, 248),
        },
        "Canvas": {
            "bg_color": (18, 20, 30),
            "grid_color": (38, 43, 62),
            "axis_color": (99, 102, 241),
        },
        "Tooltip": {
            "bg_color": (20, 22, 34),
            "text_color": (241, 245, 249),
            "border_color": (99, 102, 241),
        },
    },
    "matcha": {
        "_base": {
            "bg_color": (235, 245, 236),
            "text_color": (30, 48, 36),
            "border_color": (76, 149, 108),
            "accent_color": (116, 184, 142),
            "hover_color": (214, 234, 217),
        },
        "Label": {
            "bg_color": (235, 245, 236),
            "text_color": (30, 48, 36),
            "border_color": (132, 185, 148),
        },
        "Button": {
            "bg_color": (214, 234, 217),
            "text_color": (30, 48, 36),
            "border_color": (76, 149, 108),
            "hover_color": (188, 219, 194),
        },
        "TextBox": {
            "bg_color": (246, 251, 246),
            "text_color": (30, 48, 36),
            "border_color": (116, 184, 142),
            "placeholder_color": (110, 142, 120),
        },
        "SearchBar": {
            "bg_color": (246, 251, 246),
            "text_color": (30, 48, 36),
            "border_color": (76, 149, 108),
        },
        "Sidebar": {
            "bg_color": (235, 245, 236),
            "handle_color": (76, 149, 108),
            "handle_hover_color": (56, 124, 86),
        },
        "Bar": {
            "bg_color": (224, 240, 226),
            "text_color": (30, 48, 36),
            "border_color": (116, 184, 142),
        },
        "BarGraph": {
            "bg_color": (246, 251, 246),
            "bar_color": (76, 149, 108),
            "text_color": (30, 48, 36),
            "grid_color": (110, 142, 120),
        },
        "StatusHUD": {
            "bg_color": (30, 48, 36),
            "text_color": (235, 245, 236),
            "border_color": (116, 184, 142),
        },
        "FileDrop": {
            "bg_color": (242, 249, 243),
            "text_color": (30, 48, 36),
            "border_color": (76, 149, 108),
            "hover_color": (218, 236, 221),
        },
        "Image": {
            "bg_color": (235, 245, 236),
            "text_color": (30, 48, 36),
            "border_color": (76, 149, 108),
            "accent_color": (116, 184, 142),
        },
        "Canvas": {
            "bg_color": (249, 253, 249),
            "grid_color": (214, 232, 217),
            "axis_color": (76, 149, 108),
        },
        "Tooltip": {
            "bg_color": (235, 245, 236),
            "text_color": (30, 48, 36),
            "border_color": (76, 149, 108),
        },
    },
    "ocean": {
        "_base": {
            "bg_color": (18, 36, 54),
            "text_color": (232, 246, 255),
            "border_color": (46, 196, 182),
            "accent_color": (72, 219, 206),
            "hover_color": (28, 54, 78),
        },
        "Label": {
            "bg_color": (18, 36, 54),
            "text_color": (232, 246, 255),
            "border_color": (42, 82, 114),
        },
        "Button": {
            "bg_color": (26, 52, 76),
            "text_color": (232, 246, 255),
            "border_color": (46, 196, 182),
            "hover_color": (38, 76, 108),
        },
        "TextBox": {
            "bg_color": (12, 26, 40),
            "text_color": (232, 246, 255),
            "border_color": (46, 196, 182),
            "placeholder_color": (120, 160, 188),
        },
        "SearchBar": {
            "bg_color": (12, 26, 40),
            "text_color": (232, 246, 255),
            "border_color": (46, 196, 182),
        },
        "Sidebar": {
            "bg_color": (14, 30, 46),
            "handle_color": (46, 196, 182),
            "handle_hover_color": (72, 219, 206),
        },
        "Bar": {
            "bg_color": (14, 30, 46),
            "text_color": (232, 246, 255),
            "border_color": (42, 82, 114),
        },
        "BarGraph": {
            "bg_color": (12, 26, 40),
            "bar_color": (46, 196, 182),
            "text_color": (232, 246, 255),
            "grid_color": (85, 130, 165),
        },
        "StatusHUD": {
            "bg_color": (10, 22, 34),
            "text_color": (210, 242, 255),
            "border_color": (46, 196, 182),
        },
        "FileDrop": {
            "bg_color": (16, 33, 50),
            "text_color": (232, 246, 255),
            "border_color": (46, 196, 182),
            "hover_color": (26, 52, 76),
        },
        "Image": {
            "bg_color": (18, 36, 54),
            "text_color": (232, 246, 255),
            "border_color": (46, 196, 182),
            "accent_color": (72, 219, 206),
        },
        "Canvas": {
            "bg_color": (12, 25, 38),
            "grid_color": (26, 50, 72),
            "axis_color": (46, 196, 182),
        },
        "Tooltip": {
            "bg_color": (14, 30, 46),
            "text_color": (232, 246, 255),
            "border_color": (46, 196, 182),
        },
    },
    "sunset": {
        "_base": {
            "bg_color": (255, 239, 226),
            "text_color": (59, 31, 30),
            "border_color": (244, 96, 54),
            "accent_color": (255, 138, 91),
            "hover_color": (255, 220, 198),
        },
        "Label": {
            "bg_color": (255, 239, 226),
            "text_color": (59, 31, 30),
            "border_color": (244, 140, 102),
        },
        "Button": {
            "bg_color": (255, 220, 198),
            "text_color": (59, 31, 30),
            "border_color": (244, 96, 54),
            "hover_color": (255, 196, 164),
        },
        "TextBox": {
            "bg_color": (255, 248, 242),
            "text_color": (59, 31, 30),
            "border_color": (244, 140, 102),
            "placeholder_color": (158, 112, 102),
        },
        "SearchBar": {
            "bg_color": (255, 248, 242),
            "text_color": (59, 31, 30),
            "border_color": (244, 96, 54),
        },
        "Sidebar": {
            "bg_color": (255, 239, 226),
            "handle_color": (244, 96, 54),
            "handle_hover_color": (220, 74, 36),
        },
        "Bar": {
            "bg_color": (255, 228, 210),
            "text_color": (59, 31, 30),
            "border_color": (244, 140, 102),
        },
        "BarGraph": {
            "bg_color": (255, 248, 242),
            "bar_color": (244, 96, 54),
            "text_color": (59, 31, 30),
            "grid_color": (180, 115, 98),
        },
        "StatusHUD": {
            "bg_color": (59, 31, 30),
            "text_color": (255, 239, 226),
            "border_color": (244, 96, 54),
        },
        "FileDrop": {
            "bg_color": (255, 244, 236),
            "text_color": (59, 31, 30),
            "border_color": (244, 96, 54),
            "hover_color": (255, 224, 204),
        },
        "Image": {
            "bg_color": (255, 239, 226),
            "text_color": (59, 31, 30),
            "border_color": (244, 96, 54),
            "accent_color": (255, 138, 91),
        },
        "Canvas": {
            "bg_color": (255, 251, 247),
            "grid_color": (244, 214, 196),
            "axis_color": (244, 96, 54),
        },
        "Tooltip": {
            "bg_color": (255, 239, 226),
            "text_color": (59, 31, 30),
            "border_color": (244, 96, 54),
        },
    },
}



def _default_scheme() -> FullThemeDict:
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
        scheme: FullThemeDict | None = None,
        active: str = "cherry blossom",
        animations: bool = True,
        theme_file: str = "",
    ) -> None:
        super().__init__(uid)
        self.VOLITILE = False
        self._scheme: FullThemeDict = _default_scheme() if scheme is None else scheme

        clean_file = theme_file.strip()
        if clean_file:
            self.VOLITILE = True
            path = Path(clean_file)
            if not path.is_file():
                log.error("Theme file %r not found", clean_file)
                raise FileNotFoundError(f"Theme file {clean_file!r} was not found")
            with path.open("r", encoding="utf-8") as file:
                data = yaml.safe_load(file)
            validate_theme_scheme(data)
            self._scheme = data

        self._active: str = active if active in self._scheme else next(iter(self._scheme), "cherry blossom")
        self.animations_enabled: bool = bool(animations)
        self.not_themed: list[Any] = []

        log_created(
            self,
            uid=uid,
            active=self._active,
            themes=list(self._scheme.keys()),
            animations=self.animations_enabled,
        )

    def except_widgets(self, widgets: Renderable | list[Renderable] | str | list[str]) -> None:
        """Makes a widget not change themes"""
        items = [widgets] if not isinstance(widgets, list) else widgets
        for widget in items:
            if widget not in self.not_themed:
                self.not_themed.append(widget)
    
    @property
    def volitile(self) -> bool:
        """Makes changes to the scheme perminent (to a file)"""
        return self.VOLITILE

    @volitile.setter
    def volitile(self, val: bool | str):
        if isinstance(val, bool):
            if val == False:
                self.VOLITILE = False
            else:
                log.warning("To enable volitle themes pass a file")
        elif ():
            pass

    @property
    def scheme(self) -> FullThemeDict:
        """Return the full theme dictionary: {theme_name: {widget_name: {attr: value}}}."""
        return self._scheme

    @scheme.setter
    def scheme(self, new_scheme: FullThemeDict) -> None:
        validate_theme_scheme(new_scheme)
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
            log.warning("[Theme] (%s)   Unknown theme %r; available: [%s]", self.uid, name, available)
            return self

        self._active = name
        self.sync_registry()
        log.debug("[Theme] (%s)   Active theme changed to %r", self.uid, name)

        from spg.context import ctx

        if ctx.has_app:
            app = ctx.app
            win = getattr(app, "window", None)
            if win is not None and hasattr(win, "bg"):
                target_bg = self.get_active_color(
                    "Window",
                    "bg_color",
                    fallback=self.get_active_color("_base", "bg_color"),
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

    def add(self, name: str, scheme: ThemeSpec):
        if validate_theme_scheme(scheme):
            self._scheme[name] = scheme
            log.debug(f"[Theme] ({self.uid})   Add {name}")
        else:
            log.error("Invalid Scheme expected: theme_name: {widget_name: {attr: (Uint8, Uint8, Uint8, Optional[Uint9])}}")
            raise ValueError("Invalid Scheme expected: theme_name: {widget_name: {attr: (Uint8, Uint8, Uint8, Optional[Uint9])}}")

    def remove(self, name: str, scheme: ThemeSpec):
        if validate_theme_scheme(scheme):
            self._scheme.pop(name)
            log.debug(f"[Theme] ({self.uid})   Removed {name}")
        else:
            log.error("Invalid Scheme expected: theme_name: {widget_name: {attr: (Uint8, Uint8, Uint8, Optional[Uint9])}}")
            raise ValueError("Invalid Scheme expected: theme_name: {widget_name: {attr: (Uint8, Uint8, Uint8, Optional[Uint9])}}")

    def get_widget_style(self, widget_name: str, theme_name: str | None = None) -> dict[str, Any]:
        """Return merged (_base + widget) style attributes for a widget under the target theme."""
        t_name = theme_name or self._active
        theme_map = self._scheme.get(t_name, {})
        merged: dict[str, Any] = dict(theme_map.get("_base", {}))
        merged.update(theme_map.get(widget_name, {}))
        return merged

    def get_color(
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

    def get_active_color(
        self,
        widget_name: str,
        attr: str = "bg_color",
        fallback: ColorSpec = (255, 228, 236),
    ) -> py.Color:
        """Resolve a themed color attribute to a pygame.Color."""
        style = self.get_widget_style(widget_name, theme_name=self._active)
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

    def save_json(self, path: str | Path, indent: int = 2) -> Path | None:
        """Write the theme scheme to a JSON file."""
        if self.VOLITILE:
            target = Path(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(self.to_json(indent=indent), encoding="utf-8")
            log.debug(f"[Theme] ({self.uid})   Saved theme JSON to {str(target)!r}")
            return target
        else:
            log.warning("Theme is not VOLITILE")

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