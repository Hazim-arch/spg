from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from spg.widgets.chatbot import ChatBot, GoogleProvider, OllamaProvider, OpenRouterProvider
from spg.context import ctx
from spg.core.renderable import Renderable
from spg.logger import log
from spg.app import App


def _resolve_uid(widget: str | Renderable) -> str | None:
    if isinstance(widget, Renderable):
        return widget.uid
    if isinstance(widget, str) and widget:
        return widget
    return None


def exists(widget: str | Renderable) -> bool:
    """Return True if a widget (by UID or Renderable instance) is registered in the active app."""
    if not ctx.has_app:
        return False
    widget_uid = _resolve_uid(widget)
    if widget_uid is None:
        return False
    try:
        ctx.app.get(widget_uid)
        return True
    except KeyError:
        return False


def drawn(widget: str | Renderable) -> bool:
    """Return True if the widget exists and is currently in ctx.app.widgets."""
    if not ctx.has_app or not exists(widget):
        return False
    target_widget = widget if isinstance(widget, Renderable) else ctx.app.get(widget)
    return target_widget in ctx.app.widgets


def build_chain_from_file(path: str = ".API.txt", system_prompt: str = "") -> ChatBot:
    """Read an API config file (or environment fallback) and build a ChatBot provider chain."""
    cfg: dict[str, str] = {
        "gemini_key": os.environ.get("GEMINI_API_KEY", ""),
        "gemini_model": "gemini-2.5-flash",
        "ollama_host": "http://localhost:11434",
        "ollama_model": "llama3.2-vision",
        "openrouter_key": os.environ.get("OPENROUTER_API_KEY", ""),
        "openrouter_model": "deepseek/deepseek-chat:free",
    }

    p = Path(path)
    if p.exists():
        raw = p.read_text(encoding="utf-8").strip()
        if "=" in raw:
            for line in raw.splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#") or "=" not in stripped:
                    continue
                k, v = stripped.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k == "GEMINI_API_KEY":
                    cfg["gemini_key"] = v
                elif k == "GEMINI_MODEL":
                    cfg["gemini_model"] = v
                elif k == "OLLAMA_HOST":
                    cfg["ollama_host"] = v
                elif k == "OLLAMA_MODEL":
                    cfg["ollama_model"] = v
                elif k == "OPENROUTER_KEY":
                    cfg["openrouter_key"] = v
                elif k == "OPENROUTER_MODEL":
                    cfg["openrouter_model"] = v
        elif raw:
            cfg["gemini_key"] = raw

    providers: list[Any] = []

    if cfg["gemini_key"]:
        providers.append(GoogleProvider(cfg["gemini_model"], cfg["gemini_key"]))

    if cfg["openrouter_key"]:
        providers.append(OpenRouterProvider(cfg["openrouter_model"], cfg["openrouter_key"]))

    providers.append(
        OllamaProvider(
            model=cfg["ollama_model"],
            base_url=cfg["ollama_host"],
        )
    )

    log.debug(f"[ChatBot (Helper)]    Built ChatBot chain wiht {len(providers)} from {path}")
    return ChatBot(providers, system_prompt)


def run(SPG_app: App | type[Any]) -> None:
    """Instantiate and run an SPG application class."""
    app = SPG_app
    app.run()