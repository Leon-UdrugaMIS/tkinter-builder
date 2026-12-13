"""Central append-only runtime event journal."""

from __future__ import annotations

import json
import time
from pathlib import Path


class EventJournal:
    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else None
        self.events: list[dict] = []

    def record(self, category: str, action: str, **details: object) -> dict:
        entry = {
            "timestamp": time.time(),
            "category": category,
            "action": action,
            **details,
        }
        self.events.append(entry)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry) + "\n")
        return entry

    def query(self, category: str | None = None) -> list[dict]:
        if category is None:
            return list(self.events)
        return [entry for entry in self.events if entry["category"] == category]
