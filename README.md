<p align="center">
  <img src="spg-sakura-banner.png" alt="spg — Sakura Themed UI Library for Pygame" width="100%" />
</p>

<p align="center">
  <a href="#quickstart">Quickstart</a> •
  <a href="#widgets">Widgets &amp; Wiki</a> •
  <a href="#theming--api-conventions">Conventions</a> •
  <a href="#performance">Performance</a>
</p>

---

## Overview

**spg** is a lightweight, hardware-friendly UI and animation library built on top of **Pygame**, featuring dirty-rect rendering, composable widgets, per-widget `alpha` opacity, `@CFR` / Taichi-accelerated and a default Sakura color palette. It is designed for rapid prototyping of interactive applications, dashboards. it was created becouse raw pygame took too much time to implement simple UI elements like buttons, labels, and sliders.

---

## Quickstart

```python
import pygame as py
from spg import App
from spg.widgets.label import Label
from spg.widgets.button import Button

app = App(size=(800, 500), title="spg — Sakura Demo")

title = Label(
    "title_lbl",
    text="Hello, spg!",
    pos="center",
    size=(260, 54),
    bg_color=(255, 228, 236),
    text_color=(61, 35, 46),
    text_size=22,
    border_color=(251, 111, 146),
    border_radius=10,
)

btn = (
    Button(
        "action_btn",
        text="Bloom",
        pos=(340, 310),
        size=(120, 42),
        bg_color=(251, 111, 146),
        text_color=(255, 255, 255),
    )
    .rounded(8)
    .on_click(lambda: title.animator.flash())
)

app.add(title)
app.add(btn)
app.run()
```

---

## Widgets & Wiki

Each widget has its own dedicated Wiki page covering constructor arguments, properties, events, and examples:

| Widget | Module | Description | Docs |
| :--- | :--- | :--- | :--- |
| **Label** | `spg.widgets.label` | Text container with 4-corner `@CFR` gradients, frosted-glass blur, borders, and rounded corners | [Wiki →](../../wiki/Label) |
| **Button** | `spg.widgets.button` | Interactive button with click callbacks, hover hooks, and highlight states | [Wiki →](../../wiki/Button) |
| **Image** | `spg.widgets.image` | Raster & inline/file SVG renderer with automatic cherry-blossom missing-asset fallback | [Wiki →](../../wiki/Image) |
| **Canvas** | `spg.widgets.canvas` | 2D drawing surface with animated primitives (`Line`, `Rect`, `Circle`, `Polygon`, `MathTexWrite`) | [Wiki →](../../wiki/Canvas) |
| **Bar** | `spg.widgets.bar` | Horizontal or vertical container bar with left/center/right item alignment | [Wiki →](../../wiki/Bar) |
| **Sidebar** | `spg.widgets.sidebar` | Draggable & scroll-wheel scrollbar track with proportional handle sizing | [Wiki →](../../wiki/Sidebar) |
| **SearchBar** | `spg.widgets.search_bar` | Composite search input with dynamic dropdown result reflow | [Wiki →](../../wiki/SearchBar) |
| **BarGraph** | `spg.widgets.bar_graph` | Cached data chart with gridlines, RGBA bars, and optional value labels | [Wiki →](../../wiki/BarGraph) |
| **StatusHUD** | `spg.widgets.status_hud` | Live diagnostic overlay for FPS, widget count, frame time, and dirty rects | [Wiki →](../../wiki/StatusHUD) |
| **FileDrop** | `spg.widgets.DropFile` | Drag-and-drop file target with hover feedback and file path callbacks | [Wiki →](../../wiki/FileDrop) |

---

## Theming & API Conventions

* **Consistent Parameter Names:**
  * `bg_color` controls widget background fills across components.
  * `text_*` (`text_color`, `text_size`, `text_font`) groups all typography options.
  * `alpha` (`0–255`) controls per-widget opacity without mutating cached surfaces.
* **Sakura Palette:**
  * Soft Blossom Background: `#FFE4EC` / `(255, 228, 236)`
  * Petal Border & Accent: `#FB6F92` / `(251, 111, 146)`
  * Deep Plum Ink: `#3D232E` / `(61, 35, 46)`
* **Traceable Logging:** Every widget logs creation and state updates prefixed with `[uid]` for fast multi-widget debugging.

---

## Performance

* **Dirty-Rect Rendering:** Only widgets marked `_dirty` (or moving/animating) are re-composited each frame.
* **Surface Baking:** Static text, gradients, borders, and rounded-corner masks are baked once and cached until mutated.
* **`@CFR` Acceleration:** Compute-heavy pixel operations (such as bilinear multi-corner gradients) run through compiled `@CFR` kernels.