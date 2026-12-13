"""Thread-safe application event bus."""

from __future__ import annotations

import threading
from collections import defaultdict
from typing import Callable


class EventBus:
    def __init__(self) -> None:
        self._callbacks: dict[str, list[Callable[..., None]]] = defaultdict(list)
        self._lock = threading.RLock()

    def subscribe(self, event: str, callback: Callable[..., None]) -> Callable[[], None]:
        with self._lock:
            self._callbacks[event].append(callback)

        def unsubscribe() -> None:
            with self._lock:
                if callback in self._callbacks[event]:
                    self._callbacks[event].remove(callback)

        return unsubscribe

    def publish(self, event: str, **payload: object) -> None:
        with self._lock:
            callbacks = tuple(self._callbacks.get(event, []))
        for callback in callbacks:
            callback(**payload)
