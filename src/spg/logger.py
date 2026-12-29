from typing import Any
import logging
import os
import sys

_COLORS = {
    "DEBUG": "\033[38;5;208m",
    "INFO":  "\033[1;32m",
    "WARNING":  "\033[1;33m",
    "ERROR": "\033[1;31m",
    "RESET": "\033[0m",
}

_SAVED_HANDLER_LEVELS: dict[int, int] = {}


def set_logging(enabled: bool) -> None:
    """Enable or disable SPG console and file logging."""
    if not enabled:
        for h in log.handlers:
            hid = id(h)
            if hid not in _SAVED_HANDLER_LEVELS:
                _SAVED_HANDLER_LEVELS[hid] = h.level
            h.setLevel(logging.CRITICAL + 10)
        log.disabled = True
    else:
        log.disabled = False
        for h in log.handlers:
            hid = id(h)
            if hid in _SAVED_HANDLER_LEVELS:
                h.setLevel(_SAVED_HANDLER_LEVELS.pop(hid))

_DEV_MODE = os.environ.get("SPG_LOG", "").lower() in ("1", "true", "dev", "debug")


class _SpgFormatter(logging.Formatter):
    def __init__(self, dev_mode: bool = False):
        super().__init__()
        self.dev_mode = dev_mode

    def format(self, record: logging.LogRecord) -> str:
        c = _COLORS.get(record.levelname, _COLORS["RESET"])
        msg = record.getMessage()
        if self.dev_mode:
            return f"{c}[{record.levelname}]{_COLORS['RESET']} {msg}"
        return f"{c}SPG{_COLORS['RESET']} {msg}"

log = logging.getLogger("spg")
log.setLevel(logging.DEBUG)
log.propagate = False

if not log.handlers:
    _ch = logging.StreamHandler(sys.stdout)
    _ch.setLevel(logging.DEBUG if _DEV_MODE else logging.INFO)
    _ch.setFormatter(_SpgFormatter(dev_mode=_DEV_MODE))
    _ch.name = "spg_console"
    log.addHandler(_ch)

    _fh = logging.FileHandler("spg.log", mode="w", encoding="utf-8")
    _fh.setLevel(logging.DEBUG)
    _fh.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(filename)s:%(lineno)d  %(message)s"
    ))
    log.addHandler(_fh)

def set_debug(enable=True):
    if enable == True:
        for h in log.handlers:
            if getattr(h, "name", "") == "spg_console":
                h.setLevel(logging.DEBUG)
                h.setFormatter(_SpgFormatter(dev_mode=True))

    elif enable == False:
        for h in log.handlers:
            if getattr(h, "name", "") == "spg_console":
                h.setLevel(logging.INFO)
                h.setFormatter(_SpgFormatter(dev_mode=False))

def set_warning(enable=True):
    if enable == True:
        for h in log.handlers:
            if getattr(h, "name", "") == "spg_console":
                h.setLevel(logging.WARNING)
                h.setFormatter(_SpgFormatter(dev_mode=True))

    elif enable == False:
        for h in log.handlers:
            if getattr(h, "name", "") == "spg_console":
                h.setLevel(logging.WARNING)
                h.setFormatter(_SpgFormatter(dev_mode=False))


def log_created(target: str | Any, *args, **kwargs) -> None:
    if not log.isEnabledFor(logging.INFO) and not log.isEnabledFor(logging.DEBUG):
        return

    cls_name = target if isinstance(target, str) else (
        target.__name__ if isinstance(target, type) else type(target).__name__
    )

    if log.isEnabledFor(logging.DEBUG) or log.isEnabledFor(logging.INFO):
        if not args and not kwargs and not isinstance(target, (str, type)) and hasattr(target, "__dict__"):
            kwargs = {k: v for k, v in vars(target).items() if not k.startswith("_")}
        parts = [repr(a) for a in args] + [f"{k}={v!r}" for k, v in kwargs.items()]
        log.info("[Logger]   Created %s with properties: {%s}", cls_name, ", ".join(parts))