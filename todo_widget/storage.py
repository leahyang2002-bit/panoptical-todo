from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DEFAULT_STATE: dict[str, Any] = {
    "window": {
        "x": 120,
        "y": 120,
        "expanded_x": 120,
        "expanded_y": 120,
        "expanded_width": 430,
        "expanded_height": 780,
        "collapsed": False,
    },
    "tasks": [],
}


class JsonStorage:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return self._copy_default()

        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return self._copy_default()

        state = self._copy_default()
        if isinstance(payload, dict):
            state["window"].update(payload.get("window", {}))
            state["tasks"] = payload.get("tasks", [])
        return state

    def save(self, state: dict[str, Any]) -> None:
        temp_path = self.path.with_suffix(".tmp")
        temp_path.write_text(
            json.dumps(state, indent=2, ensure_ascii=True),
            encoding="utf-8",
        )
        temp_path.replace(self.path)

    @staticmethod
    def _copy_default() -> dict[str, Any]:
        return {
            "window": dict(DEFAULT_STATE["window"]),
            "tasks": list(DEFAULT_STATE["tasks"]),
        }
