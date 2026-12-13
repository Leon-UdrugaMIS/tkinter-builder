"""Persistent alarm journal and state snapshot."""

from __future__ import annotations

import json
import time
from pathlib import Path


class AlarmStorage:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def append(self, entry: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        record = {"timestamp": time.time(), **entry}
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")

    def read_entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        entries = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                entries.append(json.loads(line))
        return entries
