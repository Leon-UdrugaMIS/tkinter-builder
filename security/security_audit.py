"""Append-only security and operator audit journal."""

from __future__ import annotations

import time
from pathlib import Path
import json


class SecurityAudit:
    def __init__(self, log_path: str | Path | None = None) -> None:
        self.log_path = Path(log_path) if log_path else None

    def record(self, action: str, username: str = "system", **details: object) -> dict:
        entry = {
            "timestamp": time.time(),
            "action": action,
            "username": username,
            **details,
        }
        if self.log_path:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry) + "\n")
        return entry
