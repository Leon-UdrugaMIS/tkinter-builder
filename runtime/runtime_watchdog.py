"""Detect runtime freezes and stale tag values."""

from __future__ import annotations

import time


class RuntimeWatchdog:
    def __init__(self, timeout_seconds: float = 5.0) -> None:
        self.timeout_seconds = timeout_seconds
        self.last_heartbeat = time.monotonic()
        self.state = "OK"

    def heartbeat(self) -> None:
        self.last_heartbeat = time.monotonic()
        self.state = "OK"

    def check(self) -> str:
        if time.monotonic() - self.last_heartbeat > self.timeout_seconds:
            self.state = "TIMEOUT"
        return self.state
