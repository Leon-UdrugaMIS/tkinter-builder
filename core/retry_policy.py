"""Reusable bounded retry policy."""

from __future__ import annotations

import time
from typing import Callable, TypeVar


T = TypeVar("T")


class RetryPolicy:
    def __init__(self, attempts: int = 3, delay_seconds: float = 0.25) -> None:
        if attempts < 1:
            raise ValueError("Retry attempts must be at least 1")
        self.attempts = attempts
        self.delay_seconds = max(0.0, delay_seconds)

    def run(self, operation: Callable[[], T]) -> T:
        last_error: Exception | None = None
        for attempt in range(self.attempts):
            try:
                return operation()
            except Exception as exc:
                last_error = exc
                if attempt + 1 < self.attempts:
                    time.sleep(self.delay_seconds)
        assert last_error is not None
        raise last_error
