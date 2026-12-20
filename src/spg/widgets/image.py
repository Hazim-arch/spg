from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
import re
from typing import Any
import xml.etree.ElementTree as ET

import pygame as py
from pygame import gfxdraw

from spg.context import ctx
from spg.core.renderable import Renderable
from spg.logger import log, log_created
from spg.widgettypes import ColorSpec, PosSpec, SizeSpec, W, resolve_color, resolve_pos, resolve_size


def _parse_svg_text_color(raw: str | None, theme_text_color: py.Color | None) -> py.Color | None:
    if not raw or raw.strip().lower() == "none":
        return None
    val = raw.strip()
    if val == "currentColor":
        return theme_text_color if theme_text_color is not None else py.Color(255, 255, 255)
    if val.startswith("#"):
        hex_str = val.lstrip("#")
        if len(hex_str) == 3:
            hex_str = "".join(c * 2 for c in hex_str)
        try:
            return py.Color(f"#{hex_str}")
        except ValueError:
            return theme_text_color
    try:
        return py.Color(val)
    except ValueError:
        return theme_text_color


def parse_svg(source: str | Path) -> dict[str, Any]:
    """Parse an SVG file path or raw XML string into viewBox and shape descriptors."""
    raw_str = str(source)
    path = Path(source) if not raw_str.lstrip().startswith("<") else None
    xml_text = path.read_text(encoding="utf-8") if (path and path.exists()) else raw_str
    root = ET.fromstring(xml_text)

    vb_raw = root.attrib.get("viewBox")
    if vb_raw:
        parts = [float(x) for x in re.split(r"[\\s,]+", vb_raw.strip()) if x]
        if len(parts) == 4:
            vb = (parts[0], parts[1], parts[2], parts[3])
        else:
            vb = (0.0, 0.0, 24.0, 24.0)
    else:
        w = float(re.sub(r"[^\\d.]", "", root.attrib.get("width", "24")) or 24)
        h = float(re.sub(r"[^\\d.]", "", root.attrib.get("height", "24")) or 24)
        vb = (0.0, 0.0, max(1.0, w), max(1.0, h))

    shapes: list[dict[str, Any]] = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag in ("line", "rect", "circle", "ellipse", "polygon", "polyline"):
            shapes.append({"type": tag, "attrib": dict(elem.attrib)})

    return {"viewBox": vb, "shapes": shapes}


class Image(Renderable):
    widget_type: W = W.IMAGE

    def __init__(
        self,
        uid: str,
        path: str | Path,
        size: SizeSpec | None = None,
        pos: PosSpec = (0, 0),
        *,
        smooth: bool = True,
        callback: Callable[[], Any] | None = None,
        text_color: ColorSpec | None = None,
    ) -> None:
        log_created(Image)
        self.path: str | Path = path
        self.callback: Callable[[], Any] | None = callback if callable(callback) else None
        self.smooth: bool = bool(smooth)
        self._text_color: py.Color = resolve_color(text_color) if text_color is not None else py.Color(255, 255, 255)

        self._raw_svg: str | None = None
        self._original: py.Surface | None = None
        self.surface: py.Surface | None = None
        self.shapes: list[dict[str, Any]] = []
        self.viewBox: tuple[float, float, float, float] = (0.0, 0.0, 24.0, 24.0)

        resolved_size: tuple[int, int] | None = resolve_size(size) if size is not None else None
        path_str = str(path).strip()

        if path_str.startswith("<svg") or "<svg" in path_str:
            self._raw_svg = path_str
        elif Path(path).suffix.lower() == ".svg":
            try:
                self._raw_svg = Path(path).read_text(encoding="utf-8")
            except Exception as e:
                log.debug(f"[Image] ({self.uid})   PATH {self.path} CAN'T BE READ")
                self._raw_svg = path_str
        else:
            try:
                self._original = py.image.load(path_str).convert_alpha()
            except (py.error, FileNotFoundError, OSError) as e:
                log.debug(f"[Image] ({self.uid})   PATH {self.path} CAN'T BE READ")
                self._load_fallback(resolved_size)

        if self._raw_svg:
            try:
                parsed = parse_svg(self._raw_svg)
                self.shapes = parsed["shapes"]
                self.viewBox = parsed["viewBox"]
            except Exception as e:
                log.debug(f"[Image] ({self.uid})   FAILED TO PARSE")

        if resolved_size is not None:
            w, h = resolved_size
        elif self._original is not None:
            w, h = self._original.get_size()
        else:
            w, h = 24, 24

        w, h = max(1, int(w)), max(1, int(h))
        x, y = resolve_pos(pos, (w, h))
        super().__init__(uid, py.Rect(x, y, w, h))
        self._rescale()

    def _load_fallback(self, size: tuple[int, int] | None) -> None:
        w, h = size if size is not None else (40, 40)
        w, h = max(1, int(w)), max(1, int(h))
        self._original = py.Surface((w, h), py.SRCALPHA)
        py.draw.rect(self._original, (180, 60, 60), (0, 0, w, h))
        py.draw.line(self._original, (255, 255, 255), (0, 0), (w, h), 2)
        py.draw.line(self._original, (255, 255, 255), (w, 0), (0, h), 2)

    @property
    def text_color(self) -> py.Color:
        return self._text_color

    @text_color.setter
    def text_color(self, value: ColorSpec) -> None:
        self._text_color = resolve_color(value)
        if self._raw_svg:
            self._rescale()
            self._dirty = True
        log.debug(f"[Image] ({self.uid})   Changed text color to {value}")

    def _rescale(self) -> None:
        w, h = max(1, int(self.rect.width)), max(1, int(self.rect.height))

        if self._raw_svg:
            surf = py.Surface((w, h), py.SRCALPHA)
            min_x, min_y, vb_w, vb_h = self.viewBox
            sx = w / vb_w if vb_w else 1.0
            sy = h / vb_h if vb_h else 1.0
            s_avg = (sx + sy) * 0.5

            def tx(val: float) -> float:
                return (val - min_x) * sx

            def ty(val: float) -> float:
                return (val - min_y) * sy

            for item in self.shapes:
                tag = item["type"]
                attr = item["attrib"]
                fill_col = _parse_svg_text_color(attr.get("fill"), self._text_color)
                if "fill" not in attr and "stroke" not in attr:
                    fill_col = self._text_color
                stroke_col = _parse_svg_text_color(attr.get("stroke"), self._text_color)
                stroke_w = max(1, round(float(attr.get("stroke-width", 1)) * s_avg))

                if tag == "line":
                    p1 = (tx(float(attr.get("x1", 0))), ty(float(attr.get("y1", 0))))
                    p2 = (tx(float(attr.get("x2", 0))), ty(float(attr.get("y2", 0))))
                    if stroke_col:
                        if stroke_w == 1:
                            py.draw.aaline(surf, stroke_col, p1, p2)
                        else:
                            py.draw.line(surf, stroke_col, p1, p2, stroke_w)
                elif tag == "rect":
                    rx, ry = tx(float(attr.get("x", 0))), ty(float(attr.get("y", 0)))
                    rw, rh = float(attr.get("width", 0)) * sx, float(attr.get("height", 0)) * sy
                    r_obj = py.Rect(round(rx), round(ry), round(rw), round(rh))
                    if fill_col:
                        py.draw.rect(surf, fill_col, r_obj)
                    if stroke_col:
                        py.draw.rect(surf, stroke_col, r_obj, stroke_w)
                elif tag == "circle":
                    cx, cy = round(tx(float(attr.get("cx", 0)))), round(ty(float(attr.get("cy", 0))))
                    r = round(float(attr.get("r", 0)) * s_avg)
                    if r > 0:
                        if fill_col:
                            gfxdraw.aacircle(surf, cx, cy, r, fill_col)
                            gfxdraw.filled_circle(surf, cx, cy, r, fill_col)
                        if stroke_col:
                            py.draw.circle(surf, stroke_col, (cx, cy), r, stroke_w)
                elif tag in ("polygon", "polyline"):
                    raw_pts = re.split(r"\\s+", attr.get("points", "").strip())
                    pts: list[tuple[float, float]] = []
                    for pair in raw_pts:
                        if "," in pair:
                            px, py_val = pair.split(",", 1)
                            pts.append((tx(float(px)), ty(float(py_val))))
                    if len(pts) >= 2:
                        closed = tag == "polygon"
                        if closed and fill_col and len(pts) >= 3:
                            int_pts = [(round(x), round(y)) for x, y in pts]
                            gfxdraw.aapolygon(surf, int_pts, fill_col)
                            gfxdraw.filled_polygon(surf, int_pts, fill_col)
                        if stroke_col:
                            py.draw.lines(surf, stroke_col, closed, pts, stroke_w)
            self.surface = surf
        else:
            fn = py.transform.smoothscale if self.smooth else py.transform.scale
            if self._original is not None:
                self.surface = fn(self._original, (w, h))

        self._dirty = False

    def resize(self, size: SizeSpec) -> None:
        w, h = resolve_size(size)
        self.rect.width = max(1, w)
        self.rect.height = max(1, h)
        self._rescale()
        self._dirty = True

    def handle_event(self, event: py.event.Event) -> None:
        if not getattr(self, "enabled", True):
            return
        if (
            event.type == py.MOUSEBUTTONDOWN
            and event.button == 1
            and hasattr(event, "pos")
            and self.rect.collidepoint(event.pos)
            and self.callback is not None
        ):
            log.debug(f"[Image] ({self.uid})   Pressed")
            self.callback()

    def draw(self, screen: py.Surface | None = None) -> None:
        if screen is None:
            screen = ctx.window
        if not getattr(self, "_visible", True):
            return
        if self._dirty or self.surface is None:
            self._rescale()
        if self.surface is not None:
            apply_corners = getattr(self, "apply_rounded_corners", None)
            final_surf = apply_corners(self.surface) if callable(apply_corners) else self.surface
            if isinstance(final_surf, py.Surface):
                screen.blit(final_surf, self.rect.topleft)