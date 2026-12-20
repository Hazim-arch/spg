from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

import pygame as py
from pygame import gfxdraw

try:
    import cairosvg
except ImportError:
    cairosvg = None

from spg.context import ctx
from spg.logger import log, log_created
from spg.widgettypes import ColorSpec, PosSpec, SizeSpec, W, resolve_color, resolve_pos, resolve_size

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from spg.core.renderable import Renderable as _BaseImage
else:
    try:
        from spg.widgets.image import Image as _BaseImage
    except ImportError:
        from spg.core.renderable import Renderable as _BaseImage

def _parse_svg_color(raw: str | None, theme_color: py.Color | None) -> py.Color | None:
    if not raw or raw.strip().lower() == "none":
        return None
    val = raw.strip()
    if val == "currentColor":
        return theme_color if theme_color is not None else py.Color(255, 255, 255)
    if val.startswith("#"):
        hex_str = val.lstrip("#")
        if len(hex_str) == 3:
            hex_str = "".join(c * 2 for c in hex_str)
        try:
            return py.Color(f"#{hex_str}")
        except ValueError:
            return theme_color
    try:
        return py.Color(val)
    except ValueError:
        return theme_color


def parse_svg(source: str | Path) -> dict[str, Any]:
    """
    Parses an SVG file path or raw XML string into a structured dictionary
    usable by both SVGImage (process=True) and the PRISM Whiteboard.
    """
    raw_str = str(source)
    path = Path(source) if not raw_str.lstrip().startswith("<") else None
    xml_text = path.read_text(encoding="utf-8") if (path and path.exists()) else raw_str
    root = ET.fromstring(xml_text)

    vb_raw = root.attrib.get("viewBox")
    if vb_raw:
        parts = [float(x) for x in re.split(r"[\\s,]+", vb_raw.strip()) if x]
        vb = (parts[0], parts[1], parts[2], parts[3]) if len(parts) == 4 else (0.0, 0.0, 24.0, 24.0)
    else:
        w = float(re.sub(r"[^\\d.]", "", root.attrib.get("width", "24")) or 24)
        h = float(re.sub(r"[^\\d.]", "", root.attrib.get("height", "24")) or 24)
        vb = (0.0, 0.0, max(1.0, w), max(1.0, h))

    shapes: list[dict[str, Any]] = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag in ("line", "rect", "circle", "ellipse", "polygon", "polyline"):
            shapes.append({
                "type": tag,
                "attrib": dict(elem.attrib),
            })

    return {"viewBox": vb, "shapes": shapes, "xml": xml_text}


class SVGImage(_BaseImage):
    widget_type: W = W.IMAGE
    DEFAULT_SIZE: tuple[int, int] = (24, 24)

    def __init__(
        self,
        uid: str,
        source: str | Path,
        size: SizeSpec = DEFAULT_SIZE,
        pos: PosSpec = (0, 0),
        *,
        process: bool = True,
        color: ColorSpec | None = None,
    ) -> None:
        log_created(SVGImage, uid=uid, source=source, size=size, pos=pos, process=process, color=color)
        self.process: bool = bool(process)
        self._color: py.Color = resolve_color(color) if color is not None else py.Color(255, 255, 255)
        self.surface: py.Surface | None = None
        self._source: str | Path = source
        self.parsed: dict[str, Any] = {"viewBox": (0.0, 0.0, 24.0, 24.0), "shapes": [], "xml": ""}
        self.shapes: list[dict[str, Any]] = []

        w, h = resolve_size(size)
        x, y = resolve_pos(pos, (w, h))

        try:
            super().__init__(uid, py.Rect(x, y, w, h))
        except TypeError:
            super().__init__(uid, py.Rect(x, y, w, h))

        self.source = source
        log.debug(f"[SVGImage] ({self.uid})    initialized process={self.process} size=({w}, {h})")

    # --- Theme & Geometry Properties (compatible with Settings.bind) -------

    @property
    def color(self) -> py.Color:
        return self._color

    @color.setter
    def color(self, value: ColorSpec) -> None:
        self._color = resolve_color(value)
        self.bake()
        self._dirty = True
        log.debug(f"[SVGImage] ({self.uid})    color updated to {self._color}")

    text_color = color  # Alias for Settings bindings

    @property
    def source(self) -> str | Path:
        return self._source

    @source.setter
    def source(self, value: str | Path) -> None:
        self._source = value
        try:
            self.parsed = parse_svg(value)
            self.shapes = self.parsed["shapes"]
        except Exception as e:
            log.warning(f"[SVGImage] ({self.uid})    failed to parse {value!r}: {e}")
            self.parsed = {"viewBox": (0.0, 0.0, 24.0, 24.0), "shapes": [], "xml": ""}
            self.shapes = []
        self.bake()
        self._dirty = True
        log.debug(f"[SVGImage] ({self.uid})    source updated")

    def resize(self, size: SizeSpec) -> None:
        w, h = resolve_size(size)
        self.rect.width = max(1, w)
        self.rect.height = max(1, h)
        self.bake()
        self._dirty = True
        log.debug(f"[SVGImage] ({self.uid})    resized to ({self.rect.width}, {self.rect.height})")

    # --- Rendering Backends ------------------------------------------------

    def bake(self) -> None:
        w, h = max(1, int(self.rect.width)), max(1, int(self.rect.height))
        if self.process:
            self.surface = self._render_pygame(w, h)
        else:
            self.surface = self._render_cairosvg(w, h)
        self._dirty = False

    def _render_pygame(self, w: int, h: int) -> py.Surface:
        """Native Pygame vector renderer using parsed XML primitives."""
        surf = py.Surface((w, h), py.SRCALPHA)
        min_x, min_y, vb_w, vb_h = self.parsed["viewBox"]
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

            fill_col = _parse_svg_color(attr.get("fill"), self._color)
            if "fill" not in attr and "stroke" not in attr:
                fill_col = self._color

            stroke_col = _parse_svg_color(attr.get("stroke"), self._color)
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
                rx = tx(float(attr.get("x", 0)))
                ry = ty(float(attr.get("y", 0)))
                rw = float(attr.get("width", 0)) * sx
                rh = float(attr.get("height", 0)) * sy
                r_obj = py.Rect(round(rx), round(ry), round(rw), round(rh))
                if fill_col:
                    py.draw.rect(surf, fill_col, r_obj)
                if stroke_col:
                    py.draw.rect(surf, stroke_col, r_obj, stroke_w)

            elif tag == "circle":
                cx = round(tx(float(attr.get("cx", 0))))
                cy = round(ty(float(attr.get("cy", 0))))
                r = round(float(attr.get("r", 0)) * s_avg)
                if r > 0:
                    if fill_col:
                        gfxdraw.aacircle(surf, cx, cy, r, fill_col)
                        gfxdraw.filled_circle(surf, cx, cy, r, fill_col)
                    if stroke_col:
                        if stroke_w == 1:
                            gfxdraw.aacircle(surf, cx, cy, r, stroke_col)
                        else:
                            py.draw.circle(surf, stroke_col, (cx, cy), r, stroke_w)

            elif tag == "ellipse":
                cx = round(tx(float(attr.get("cx", 0))))
                cy = round(ty(float(attr.get("cy", 0))))
                rx_val = round(float(attr.get("rx", 0)) * sx)
                ry_val = round(float(attr.get("ry", 0)) * sy)
                if rx_val > 0 and ry_val > 0:
                    if fill_col:
                        gfxdraw.aaellipse(surf, cx, cy, rx_val, ry_val, fill_col)
                        gfxdraw.filled_ellipse(surf, cx, cy, rx_val, ry_val, fill_col)
                    if stroke_col:
                        gfxdraw.aaellipse(surf, cx, cy, rx_val, ry_val, stroke_col)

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
                        if stroke_w == 1:
                            py.draw.aalines(surf, stroke_col, closed, pts)
                        else:
                            py.draw.lines(surf, stroke_col, closed, pts, stroke_w)

        return surf

    def _render_cairosvg(self, w: int, h: int) -> py.Surface:
        """Converts SVG to PNG in memory via cairosvg (supports complex <path> tags)."""
        if cairosvg is None:
            log.warning(f"[SVGImage] ({self.uid})    cairosvg not installed; falling back to process=True")
            return self._render_pygame(w, h)

        xml_text = self.parsed["xml"]
        if not xml_text:
            return py.Surface((w, h), py.SRCALPHA)

        hex_c = f"#{self._color.r:02x}{self._color.g:02x}{self._color.b:02x}"
        xml_text = xml_text.replace("currentColor", hex_c)

        png_bytes = cairosvg.svg2png(
            bytestring=xml_text.encode("utf-8"),
            output_width=w,
            output_height=h,
        )
        if png_bytes is not None:
            return py.image.load(io.BytesIO(png_bytes)).convert_alpha()
        return py.Surface((w, h), py.SRCALPHA)

    def draw(self, screen: py.Surface | None = None) -> None:
        if screen is None:
            screen = ctx.window
        if not getattr(self, "_visible", True):
            return
        if self._dirty or self.surface is None:
            self.bake()
        if self.surface is not None:
            screen.blit(self.surface, self.rect.topleft)