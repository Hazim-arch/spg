from __future__ import annotations

from typing import Any

from spg.logger import log, log_created
from spg.widgettypes import ColorSpec, PosSpec, SizeSpec, W
from spg.widgets.label import Label


class Typewriter(Label):
    widget_type: W = W.LABEL

    def __init__(
        self,
        uid: str = "Typewriter",
        full_text: str = "",
        size: SizeSpec = Label.DEFAULT_SIZE,
        pos: PosSpec = (0, 0),
        speed: float = 0.04,
        **kwargs: Any,
    ) -> None:
        log_created(Typewriter, uid=uid, speed=speed)
        super().__init__(uid, text="", size=size, pos=pos, **kwargs)
        self.full_text: str = "" if full_text is None else str(full_text)
        self.speed: float = max(0.0, float(speed))
        self.timer: float = 0.0
        self.char_index: int = 0
        self.is_finished: bool = len(self.full_text) == 0
        log.debug(f"[Typewriter] ({self.uid})    initialized chars={len(self.full_text)} speed={self.speed}")

    def reset(self, full_text: str | None = None) -> None:
        """Reset typing progress from character 0, optionally replacing `full_text`."""
        if full_text is not None:
            self.full_text = str(full_text)
        self.timer = 0.0
        self.char_index = 0
        self.is_finished = len(self.full_text) == 0
        self.text = ""
        self.bake()
        self._dirty = True
        log.debug(f"[Typewriter] ({self.uid})    reset chars={len(self.full_text)}")

    def finish(self) -> None:
        """Immediately reveal the full text."""
        self.char_index = len(self.full_text)
        self.is_finished = True
        self.text = self.full_text
        self.bake()
        self._dirty = True
        log.debug(f"[Typewriter] ({self.uid})    completed immediately")

    def update(self, dt: float) -> None:
        super().update(dt)
        if self.is_finished:
            return
        self.timer += max(0.0, float(dt))
        if self.speed <= 0.0:
            self.finish()
            return
        advanced = False
        while not self.is_finished and self.timer >= self.speed:
            self.timer -= self.speed
            self.char_index += 1
            advanced = True
            if self.char_index >= len(self.full_text):
                self.char_index = len(self.full_text)
                self.is_finished = True
        if advanced:
            self.text = self.full_text[: self.char_index]
            self.bake()
            self._dirty = True