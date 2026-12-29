from __future__ import annotations

from enum import Enum, auto
from numbers import Real
from typing import Annotated, Any, Sequence, Union, cast

import pygame as py
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, ValidationError

from spg.context import ctx
from spg.logger import log

SizeSpec = Union[tuple[int, int], list[int], str]
PosSpec = Union[tuple[int, int], list[int], str]
FullThemeDict = dict[str, dict[str, dict[str, Any]]]
ThemeSpec = dict[str, dict[str, Any]]

Uint8 = Annotated[int, Field(ge=0, le=255, strict=True)]
RGBSpec = tuple[Uint8, Uint8, Uint8]
RGBASpec = tuple[Uint8, Uint8, Uint8, Uint8]
ColorSpec = Union[RGBSpec, RGBASpec, Sequence[Uint8], str, py.Color]


class W(Enum):
    APP = auto()
    WINDOW = auto()
    EVENT = auto()
    YAML = auto()
    LABEL = auto()
    BUTTON = auto()
    IMAGE = auto()
    TEXT_BOX = auto()
    BAR = auto()
    LAYOUT = auto()
    HBOX = auto()
    VBOX = auto()
    CANVAS = auto()
    SIDEBAR = auto()
    SEARCH_BAR = auto()
    STATUS_HUD = auto()
    BAR_GRAPH = auto()
    VIDEO = auto()
    SURFACE = auto()
    TABS = auto()


# Anchors: name -> (xf, yf) fraction of leftover space.
_ANCHORS: dict[str, tuple[float, float]] = {
    "center": (0.5, 0.5),
    "top": (0.5, 0.0),
    "bottom": (0.5, 1.0),
    "left": (0.0, 0.5),
    "right": (1.0, 0.5),
    "top left": (0.0, 0.0),
    "top right": (1.0, 0.0),
    "bottom left": (0.0, 1.0),
    "bottom right": (1.0, 1.0),
}

_SIZE_PRESETS: dict[str, tuple[float, float]] = {
    "full": (1.0, 1.0),
    "half": (0.5, 0.5),
    "quarter": (0.25, 0.25),
}


def _coerce_pair(value: Any, name: str) -> tuple[int, int]:
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise TypeError(f"{name} must be a 2-tuple/list, got {value!r}")
    a, b = value
    if not isinstance(a, Real) or not isinstance(b, Real):
        raise TypeError(f"{name} must contain numbers, got {value!r}")
    return int(float(a)), int(float(b))


def _resolve_container(
    caller: str,
    screen: py.Surface | None,
    container: tuple[int, int] | list[int] | None,
) -> tuple[int, int]:
    if container is not None:
        return _coerce_pair(container, "container")
    if screen is not None:
        return screen.get_size()
    if ctx.has_app:
        return ctx.size
    raise RuntimeError(f"{caller} requires container, screen, or active App")


def resolve_pos(
    pos: PosSpec,
    widget_size: tuple[int, int] = (0, 0),
    screen: py.Surface | None = None,
    container: tuple[int, int] | list[int] | None = None,
) -> tuple[int, int]:
    if isinstance(pos, (tuple, list)):
        return _coerce_pair(pos, "pos")
    if not isinstance(pos, str):
        raise TypeError(f"pos must be str or tuple, got {type(pos).__name__}")

    key = pos.lower().strip()
    if key not in _ANCHORS:
        raise ValueError(f"unknown anchor {pos!r}. valid: {', '.join(_ANCHORS)}")

    cw, ch = _resolve_container("resolve_pos", screen, container)
    ww, wh = widget_size
    fx, fy = _ANCHORS[key]
    return int((cw - ww) * fx), int((ch - wh) * fy)


def resolve_size(
    size: SizeSpec,
    screen: py.Surface | None = None,
    container: tuple[int, int] | list[int] | None = None,
) -> tuple[int, int]:
    if isinstance(size, (tuple, list)):
        return _coerce_pair(size, "size")
    if not isinstance(size, str):
        raise TypeError(f"size must be str or tuple, got {type(size).__name__}")

    key = size.lower().strip()
    if key not in _SIZE_PRESETS:
        raise ValueError(
            f"unknown size preset {size!r}. valid: {', '.join(_SIZE_PRESETS)}"
        )

    cw, ch = _resolve_container("resolve_size", screen, container)
    fx, fy = _SIZE_PRESETS[key]
    return int(cw * fx), int(ch * fy)


def resolve_color(color: ColorSpec, fallback: ColorSpec | None = None) -> py.Color:
    if isinstance(color, py.Color):
        return color

    if isinstance(color, (tuple, list)):
        if len(color) not in (3, 4) or any(
            isinstance(c, bool) or not isinstance(c, int) or not (0 <= c <= 255)
            for c in color
        ):
            if fallback is not None:
                return resolve_color(fallback)
            raise ValueError(f"Invalid color sequence: {color!r}")
        return py.Color(*color)

    try:
        return py.Color(color)
    except (ValueError, TypeError) as exc:
        if fallback is not None:
            return resolve_color(fallback)
        raise ValueError(f"Invalid color specification: {color!r}") from exc

# --- Theme Validation Models ---

def _validate_color(v: Any) -> py.Color:
    return resolve_color(v)


ValidatedColor = Annotated[py.Color, BeforeValidator(_validate_color)]


class BaseStyle(BaseModel):
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
    bg_color: ValidatedColor
    text_color: ValidatedColor
    border_color: ValidatedColor


class InteractiveStyle(BaseStyle):
    hover_color: ValidatedColor


class FullBaseStyle(InteractiveStyle):
    accent_color: ValidatedColor


class TextBoxStyle(BaseStyle):
    placeholder_color: ValidatedColor


class SidebarStyle(BaseModel):
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
    bg_color: ValidatedColor
    handle_color: ValidatedColor
    handle_hover_color: ValidatedColor


class BarGraphStyle(BaseModel):
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
    bg_color: ValidatedColor
    bar_color: ValidatedColor
    text_color: ValidatedColor
    grid_color: ValidatedColor


class ImageStyle(BaseStyle):
    accent_color: ValidatedColor


class CanvasStyle(BaseModel):
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
    bg_color: ValidatedColor
    grid_color: ValidatedColor
    axis_color: ValidatedColor


class ThemeModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        arbitrary_types_allowed=True,
    )

    base: FullBaseStyle = Field(alias="_base")
    Label: BaseStyle
    Button: InteractiveStyle
    TextBox: TextBoxStyle
    SearchBar: BaseStyle
    Sidebar: SidebarStyle
    Bar: BaseStyle
    BarGraph: BarGraphStyle
    StatusHUD: BaseStyle
    FileDrop: InteractiveStyle
    Image: ImageStyle
    Canvas: CanvasStyle
    Tooltip: BaseStyle


def is_valid_color(val: object) -> bool:
    try:
        resolve_color(cast(ColorSpec, val))
        return True
    except (ValueError, TypeError):
        return False


def validate_theme_scheme(scheme: ThemeSpec) -> bool:
    try:
        ThemeModel.model_validate(scheme)
        return True
    except ValidationError as exc:
        log.error(f"Theme validation failed:\n{exc}")
        return False