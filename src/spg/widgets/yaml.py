from __future__ import annotations

import os
from typing import Any

import yaml as _yaml

from spg.core.interwidgets import InterWidgets
from spg.logger import log, log_created
from spg.widgettypes import W


class YAML(InterWidgets):
    widget_type: W = W.YAML

    def __init__(self, uid: str = "yaml", filepath: str = "YAML.yaml") -> None:
        log_created(YAML)
        self.filepath: str = filepath
        super().__init__(uid)
        
    # --- read / write whole file ----------------------------------------

    def load(self, default: dict[str, Any] | None = None) -> dict[str, Any]:
        """Load YAML file into a dict, creating it with defaults if missing."""
        fallback: dict[str, Any] = dict(default) if default is not None else {}
        if not os.path.exists(self.filepath):
            log.warning(f"[YAML] ({self.uid})   MISING FILE WRITING TO YAML.yaml")
            self.save(fallback)
            return fallback
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                data = _yaml.safe_load(f)
            if data is None:
                return fallback
            if not isinstance(data, dict):
                log.warning(f"[YAML] ({self.uid})   TOP LEVEL IS {type(data).__name__} USING DEFLAT")
                return fallback
            return data
        except Exception as e:
            log.warning(f"[YAML] ({self.uid})   FAILED TO LOAD")
            return fallback

    def save(self, data: dict[str, Any]) -> bool:
        """Persist a dict to the YAML file, creating parent directories if needed."""
        try:
            parent_dir = os.path.dirname(os.path.abspath(self.filepath))
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
            with open(self.filepath, "w", encoding="utf-8") as f:
                _yaml.dump(data, f, default_flow_style=False, sort_keys=False)
            return True
        except Exception as e:
            log.warning(f"[YAML] ({self.uid})   SAVE FAILED")
            return False

    # --- entry helpers ---------------------------------------------------

    def get(self, entry: str, default: Any = None) -> Any:
        """Retrieve a slash-delimited entry value (e.g. 'ui/theme') or default."""
        keys, _ = self._parse(entry)
        if keys is None:
            return default
        data = self._read()
        if data is None:
            return default
        node: Any = data
        for k in keys:
            if isinstance(node, dict) and k in node:
                node = node[k]
            else:
                return default
        log.debug(f"[YAML] ({self.uid})   Got {entry} (default is {default})")
        return node

    def add(self, entry: str) -> bool:
        """Set a slash-delimited entry using 'path/to/key=value' syntax and save."""
        keys, raw = self._parse(entry)
        if keys is None:
            return False
        if raw is None:
            log.warning(f"[YAML] ({self.uid})   MISSING value= SECTION")
            return False
        data = self._read()
        if data is None:
            return False

        node: dict[str, Any] = data
        for k in keys[:-1]:
            child = node.get(k)
            if child is None:
                child = {}
                node[k] = child
            elif not isinstance(child, dict):
                log.warning(f"[YAML] ({self.uid})   {k} IS A VALUE")
                return False
            node = child

        last = keys[-1]
        if isinstance(node.get(last), dict):
            log.warning(f"[YAML] ({self.uid})   {last} IS A SECTION")
            return False
        node[last] = self._parse_value(raw)
        log.debug(f"[YAML] ({self.uid})   Added {entry}")
        return self.save(data)

    def remove(self, entry: str) -> bool:
        """Remove a leaf entry ('path/to/key' or 'path/to/key=expected_value') and save."""
        keys, raw = self._parse(entry)
        if keys is None:
            return False
        data = self._read()
        if data is None:
            return False
        node: Any = data
        for k in keys[:-1]:
            if not isinstance(node, dict):
                return False
            node = node.get(k)
        if not isinstance(node, dict):
            return False
        last = keys[-1]
        if last not in node:
            return False
        if raw is not None and node[last] != self._parse_value(raw):
            log.warning(f"[YAML] ({self.uid})   MISS MATCH VALUE {entry}")
            return False
        del node[last]
        log.debug(f"[YAML] ({self.uid})   Removed item {entry}")
        return self.save(data)

    @property
    def data(self) -> dict[str, Any]:
        """Return the current YAML contents as a dict."""
        loaded = self._read()
        return loaded if isinstance(loaded, dict) else {}

    # --- internals -------------------------------------------------------

    @staticmethod
    def _parse(entry: str) -> tuple[list[str] | None, str | None]:
        path, sep, raw = entry.partition("=")
        path = path.strip()
        if not path:
            log.warning(f"[YAML]   {entry} HAS NO PATH")
            return None, None
        keys = [k.strip() for k in path.split("/") if k.strip()]
        if not keys:
            return None, None
        return keys, (raw.strip() if sep else None)

    @staticmethod
    def _parse_value(raw: str) -> Any:
        try:
            v = _yaml.safe_load(raw)
        except _yaml.YAMLError:
            return raw
        return raw if v is None and raw != "" else v

    def _read(self) -> dict[str, Any] | None:
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                data = _yaml.safe_load(f)
        except FileNotFoundError:
            return {}
        except Exception as e:
            log.warning(f"[YAML] ({self.uid})   FAILED TO READ")
            return None
        if data is None:
            return {}
        if not isinstance(data, dict):
            return None
        return data