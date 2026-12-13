"""Central structured application logging."""

from __future__ import annotations

import json
import time
from pathlib import Path


class LoggingEngine:
    def __init__(self, log_path: str | Path | None = None) -> None:
        self.log_path = Path(log_path) if log_path else None
        self.entries: list[dict] = []

    def log(self, level: str, message: str, **details: object) -> dict:
        if level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError(f"Invalid log level: {level}")
        entry = {
            "timestamp": time.time(),
            "level": level,
            "message": message,
            **details,
        }
        self.entries.append(entry)
        if self.log_path:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry) + "\n")
        return entry

    def read_entries(self) -> list[dict]:
        return list(self.entries)
