"""Lightweight runtime performance sampling."""

from __future__ import annotations

import time
try:
    import psutil
except ImportError:
    psutil = None


class PerformanceMonitor:
    def __init__(self) -> None:
        self.started = time.monotonic()
        self.samples: list[dict] = []

    def sample(self, **extra: object) -> dict:
        process = psutil.Process() if psutil else None
        sample = {
            "timestamp": time.time(),
            "uptime_seconds": time.monotonic() - self.started,
            "cpu_percent": process.cpu_percent() if process else 0.0,
            "memory_mb": process.memory_info().rss / (1024 * 1024) if process else 0.0,
            **extra,
        }
        self.samples.append(sample)
        return sample

    def latest(self) -> dict | None:
        return self.samples[-1] if self.samples else None
