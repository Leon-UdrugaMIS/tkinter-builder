"""Recent project path list."""

from __future__ import annotations

import json
from pathlib import Path


class RecentProjects:
    def __init__(self, path: str | Path | None = None, limit: int = 8) -> None:
        self.path = Path(path) if path else Path.home() / ".tkinter-studio" / "recent.json"
        self.limit = limit

    def load(self) -> list[str]:
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def add(self, path: str | Path) -> list[str]:
        value = str(Path(path))
        recent = [item for item in self.load() if item != value]
        recent.insert(0, value)
        recent = recent[:self.limit]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(recent, indent=2), encoding="utf-8")
        temporary.replace(self.path)
        return recent
