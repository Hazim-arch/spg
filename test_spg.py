import time
import pygame as py

from spg import App
from spg.widgets.layout import VBox, HBox
from spg.widgets.label import Label


class BenchApp(App):
    def __init__(self, rows: int = 25, cols: int = 40, animate: bool = False):
        t_start = time.perf_counter()
        super().__init__(size=(1920, 1080))
        self.target_fps = 144
        self.animate = animate
        self.buttons: list[Label] = []
        self._elapsed = 0.0
        self._fps_timer = 0.0
        self._frames = 0

        button_width = 19
        button_hight = 8
        print(button_hight)

        t0 = time.perf_counter()
        self.hbox = HBox("HBox", pos=(10, 10), spacing=2)
        vboxes: list[tuple[VBox, list[Label]]] = []
        for c in range(cols):
            vbox = VBox(f"{c}_VBox", pos=(10, 10), spacing=2)
            col_btns: list[Label] = []
            for r in range(rows):
                btn = Label(
                    f"btn_{r}_{c}",
                    text="",
                    size=(button_width, button_hight),
                    color=(0, 0, 0)
                )
                col_btns.append(btn)
                btn.animator.highlight_on_hover()
                self.buttons.append(btn)
            vboxes.append((vbox, col_btns))
        t_create = (time.perf_counter() - t0) * 1000

        t1 = time.perf_counter()
        created_vboxes: list[VBox] = []
        for vbox, col_btns in vboxes:
            vbox.add(col_btns)
            created_vboxes.append(vbox)
        self.hbox.add(created_vboxes)
        t_layout = (time.perf_counter() - t1) * 1000
        t2 = time.perf_counter()
        self.add(self.hbox)
        t_register = (time.perf_counter() - t2) * 1000

        total_ms = (time.perf_counter() - t_start) * 1000
        unused_anim = sum(1 for b in self.buttons if getattr(b, "_animator", None) is None)
        print(
            f"Built {len(self.buttons)} buttons in {total_ms:.1f} ms | "
            f"create={t_create:.1f} ms, layout={t_layout:.1f} ms, add={t_register:.1f} ms | "
            f"lazy_anim_unused={unused_anim}"
        )

    def update(self, dt: float) -> None:
        self._elapsed += dt
        self._fps_timer += dt
        self._frames += 1

        if self._fps_timer >= 1.0:
            fps = self._frames / self._fps_timer
            ms = (self._fps_timer / max(self._frames, 1)) * 1000
            py.display.set_caption(
                f"SPG Bench | {len(self.buttons)} btns | {fps:.1f} FPS ({ms:.1f} ms)"
            )
            self._fps_timer = 0.0
            self._frames = 0


if __name__ == "__main__":
    BenchApp(rows=100, cols=100, animate=False).run()