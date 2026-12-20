from __future__ import annotations
from enum import Enum, auto

from numbers import Real
from spg.context import ctx
from typing import Union, Any, cast
import pygame as py

# ---------------------------------------------------------------------------
# Built-in Theme Registry (keyed by theme name -> widget class name -> props)
# ---------------------------------------------------------------------------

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

_ACTIVE_THEME: str = "cherry blossom"


def set_theme(name: str) -> None:
    """Switch the active library theme (e.g. 'cherry blossom', 'midnight', 'matcha', 'ocean', 'sunset')."""
    global _ACTIVE_THEME
    key = name.strip().lower()
    if key not in THEMES:
        available = ", ".join(sorted(THEMES.keys()))
        raise KeyError(f"Unknown theme {name!r}. Available themes: {available}")
    _ACTIVE_THEME = key


def get_theme() -> str:
    """Return the currently active theme name."""
    return _ACTIVE_THEME


def get_widget_theme(widget_name: str, theme_name: str | None = None) -> dict[str, Any]:
    """Return merged theme properties (_base + widget overrides) for a widget class name."""
    t_name = (theme_name or _ACTIVE_THEME).strip().lower()
    theme = THEMES.get(t_name, THEMES["cherry blossom"])
    merged = dict(theme.get("_base", {}))
    merged.update(theme.get(widget_name, {}))
    return merged


def theme_color(widget_name: str, prop: str, fallback: tuple[int, int, int] = (255, 255, 255)) -> py.Color:
    """Look up a themed color property for a widget, falling back to _base or fallback."""
    style = get_widget_theme(widget_name)
    raw = style.get(prop, fallback)
    return py.Color(*raw)

SizeSpec = Union[tuple[int, int], list[int], str]
PosSpec = Union[tuple[int, int], list[int], str]
ColorSpec = Union[tuple[int, int, int], tuple[int, int, int, int], str, py.Color]

class W(Enum):
    APP = auto(); WINDOW = auto(); EVENT = auto(); YAML = auto()
    LABEL = auto(); BUTTON = auto(); IMAGE = auto(); TEXT_BOX = auto()
    BAR = auto(); LAYOUT = auto(); HBOX = auto(); VBOX = auto()
    CANVAS = auto(); SIDEBAR = auto(); SEARCH_BAR = auto(); STATUS_HUD = auto()
    BAR_GRAPH = auto(); VIDEO = auto(); SURFACE = auto(); TABS = auto()


# Anchors: name -> (xf, yf) fraction of leftover space.
_ANCHORS = {
    "center":       (0.5, 0.5),
    "top":          (0.5, 0.0),
    "bottom":       (0.5, 1.0),
    "left":         (0.0, 0.5),
    "right":        (1.0, 0.5),
    "top left":     (0.0, 0.0),
    "top right":    (1.0, 0.0),
    "bottom left":  (0.0, 1.0),
    "bottom right": (1.0, 1.0),
}

def _coerce_pair(value, name: str) -> tuple[int, int]:
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise TypeError(f"{name} must be a 2-tuple/list, got {value!r}")
    a, b = value
    if not isinstance(a, Real) or not isinstance(b, Real):
        raise TypeError(f"{name} must contain numbers, got {value!r}")
    a, b = float(a), float(b)
    return int(a), int(b)

def resolve_pos(pos, widget_size=(0, 0), screen: "py.Surface | None" = None, container=None) -> tuple[int, int]:
    if isinstance(pos, (tuple, list)):
        return _coerce_pair(pos, "pos")
    if not isinstance(pos, str):
        raise TypeError(f"pos must be str or tuple, got {type(pos).__name__}")

    key = pos.lower().strip()
    if key not in _ANCHORS:
        raise ValueError(
            f"unknown anchor {pos!r}. valid: {', '.join(_ANCHORS)}"
        )
    if container is None:
        if screen is not None:
            container = screen.get_size()
        elif ctx.has_app:
            container = ctx.size
        else:
            raise RuntimeError("resolve_pos requires container, screen, or active App")
    cw, ch = container
    ww, wh = widget_size
    leftover_x, leftover_y = cw - ww, ch - wh
    fx, fy = _ANCHORS[key]
    return int(leftover_x * fx), int(leftover_y * fy)

_SIZE_PRESETS = {
    "full":    (1.0, 1.0),
    "half":    (0.5, 0.5),
    "quarter": (0.25, 0.25),
}


def resolve_size(size, screen: "py.Surface | None" = None, container=None) -> tuple[int, int]:
    if isinstance(size, (tuple, list)):
        return _coerce_pair(size, "size")
    if not isinstance(size, str):
        raise TypeError(f"size must be str or tuple, got {type(size).__name__}")

    key = size.lower().strip()
    if key not in _SIZE_PRESETS:
        raise ValueError(
            f"unknown size preset {size!r}. valid: {', '.join(_SIZE_PRESETS)}"
        )
    if container is None:
        if screen is not None:
            container = screen.get_size()
        elif ctx.has_app:
            container = ctx.size
        else:
            raise RuntimeError("resolve_size requires container, screen, or active App")
    cw, ch = container
    fx, fy = _SIZE_PRESETS[key]
    return int(cw * fx), int(ch * fy)

def resolve_color(color, fallback: ColorSpec | None = None) -> py.Color:
    if isinstance(color, py.Color):
        return color

    try:
        return py.Color(color)
    except (ValueError, TypeError) as exc:
        if fallback is not None:
            return py.Color(fallback)
        raise ValueError(f"Invalid color specification: {color!r}") from exc
    
def validate_uid(uid, taken: set) -> None:
    """Raise if uid is empty or already registered."""
    if not uid or not isinstance(uid, (str, int)):
        raise TypeError(f"uid must be a non-empty str or int, got {uid!r}")
    if uid in taken:
        raise ValueError(f"duplicate uid {uid!r}")


def resolve_theme_color(
    widget_key: str,
    fallback: ColorSpec,
    attr: str = "bg_color",
) -> ColorSpec:
    if not ctx.has_app:
        return fallback
    theme = getattr(ctx.app, "theme", None)
    color_fn = getattr(theme, "color", None)
    if not callable(color_fn):
        return fallback
    active = getattr(theme, "active", None)
    try:
        if active is not None:
            resolved = color_fn(widget_key, attr=attr, theme_name=active)
        else:
            resolved = color_fn(widget_key, attr=attr)
    except TypeError:
        try:
            resolved = color_fn(widget_key, attr)
        except Exception:
            return fallback
    except Exception:
        return fallback
    if resolved is None:
        return fallback
    return cast(ColorSpec, resolved)