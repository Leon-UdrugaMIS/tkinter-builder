"""In-memory and persistent tag history."""

from __future__ import annotations

import time
from collections import defaultdict, deque


class DataHistory:
    def __init__(self, capacity: int = 5000) -> None:
        self.capacity = capacity
        self._samples: dict[str, deque] = defaultdict(
            lambda: deque(maxlen=self.capacity)
        )

    def append(self, tag_id: str, value: object, quality: str = "GOOD",
               timestamp: float | None = None) -> None:
        self._samples[tag_id].append({
            "timestamp": timestamp if timestamp is not None else time.time(),
            "value": value,
            "quality": quality,
        })

    def query(self, tag_id: str, start: float | None = None,
              end: float | None = None) -> list[dict]:
        samples = list(self._samples.get(tag_id, []))
        if start is not None:
            samples = [item for item in samples if item["timestamp"] >= start]
        if end is not None:
            samples = [item for item in samples if item["timestamp"] <= end]
        return samples

    def latest(self, tag_id: str) -> dict | None:
        samples = self._samples.get(tag_id)
        return samples[-1] if samples else None
