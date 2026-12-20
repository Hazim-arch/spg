from __future__ import annotations

from typing import Any

import pygame as py
from pyvidplayer2 import Video

from spg.context import ctx
from spg.core.renderable import Renderable
from spg.logger import log, log_created
from spg.widgettypes import PosSpec, SizeSpec, W, resolve_pos, resolve_size


class VideoPlayer(Renderable):
    widget_type: W = W.VIDEO
    DEFAULT_SIZE: tuple[int, int] = (320, 240)

    def __init__(
        self,
        uid: str,
        video_path: str = "",
        size: SizeSpec = DEFAULT_SIZE,
        pos: PosSpec = (0, 0),
        *,
        loop: bool = False,
        volume: float = 1.0,
    ) -> None:
        log_created(VideoPlayer)
        self.video_path: str = video_path
        self.loop: bool = bool(loop)
        self.volume: float = float(volume)
        self.video: Video | None = None

        w, h = resolve_size(size)
        x, y = resolve_pos(pos, (w, h))
        super().__init__(uid, py.Rect(x, y, w, h))

        if self.video_path:
            self._load_video(self.video_path)

    def _load_video(self, path: str) -> None:
        if self.video is not None:
            self.video.close()
            self.video = None
        if not path:
            return
        video = Video(path)
        video.resize((self.rect.width, self.rect.height))
        video.set_volume(self.volume)
        if self.loop and not video.active:
            video.restart()
        self.video = video
        self._dirty = True

    # --- Playback Controls -----------------------------------------------

    def play(self) -> None:
        """Resume video playback."""
        if self.video is not None:
            self.video.resume()
            log.debug(f"[VideoPlayer] ({self.uid})   Resumed")

    def pause(self) -> None:
        """Pause video playback."""
        if self.video is not None:
            self.video.pause()
            log.debug(f"[VideoPlayer] ({self.uid})   Paused")

    def toggle_pause(self) -> None:
        """Toggle between paused and playing states."""
        if self.video is not None:
            self.video.toggle_pause()

    def stop(self) -> None:
        """Stop video playback."""
        if self.video is not None:
            self.video.stop()
            log.debug(f"[VideoPlayer] ({self.uid})   Stopped")

    # --- Lifecycle Hooks Override ----------------------------------------

    def update(self, dt: float) -> None:
        """Advance video playback and loop if configured."""
        super().update(dt)
        if self.video is not None and self.visible:
            self.video.update()
            if self.loop and self.is_ended:
                self.video.restart()
                self._dirty = True
            elif getattr(self.video, "active", False):
                self._dirty = True

    def draw(self, screen: py.Surface | None = None) -> None:
        """Draw the current video frame onto the target surface."""
        if screen is None:
            screen = ctx.window
        if self.visible and self.video is not None:
            self.video.draw(screen, self.rect.topleft)

    def resize(self, size: SizeSpec) -> None:
        """Resize the video player and underlying video surface."""
        w, h = resolve_size(size)
        w, h = max(1, w), max(1, h)
        self.rect.width, self.rect.height = w, h
        if self.video is not None:
            self.video.resize((w, h))
        self._dirty = True

    def close(self) -> None:
        """Release video resources."""
        if self.video is not None:
            self.video.close()
            self.video = None
            log.debug(f"[VideoPlayer] ({self.uid})   Closed")

    def handle_event(self, event: py.event.Event) -> None:
        """Handle keyboard shortcuts (Space to pause/resume, R to restart)."""
        if event.type == py.KEYDOWN:
            if event.key == py.K_SPACE:
                self.toggle_pause()
            elif event.key == py.K_r and self.video is not None:
                self.video.restart()
                self._dirty = True

    # --- Properties ------------------------------------------------------

    @property
    def video_filepath(self) -> str:
        return self.video_path

    @video_filepath.setter
    def video_filepath(self, new_path: str) -> None:
        self.video_path = new_path
        self._load_video(new_path)
        log.debug(f"[VideoPlayer] ({self.uid})   Changed file path to {new_path}")

    @property
    def video_volume(self) -> float:
        return self.volume

    @video_volume.setter
    def video_volume(self, new_volume: Any) -> None:
        self.volume = float(new_volume)
        if self.video is not None:
            self.video.set_volume(self.volume)
            log.debug(f"[VideoPlayer] ({self.uid})   Changed volume to {new_volume}")

    @property
    def is_ended(self) -> bool:
        if self.video is not None:
            return not self.video.active
        return False