"""Runtime tag simulation using named signal profiles."""

from __future__ import annotations

from core.io_simulator import IOSimulator
from data.tag_database import TagDatabase


class TagSimulator:
    def __init__(self, tags: TagDatabase) -> None:
        self.tags = tags
        self._profiles: dict[str, IOSimulator] = {}

    def add_profile(self, tag_id: str, kind: str = "sine",
                    minimum: float = 0, maximum: float = 100,
                    interval: float = 1.0) -> None:
        self._profiles[tag_id] = IOSimulator(kind, minimum, maximum, interval)

    def update(self) -> dict[str, object]:
        updates: dict[str, object] = {}
        for tag_id, profile in self._profiles.items():
            if self.tags.get_tag(tag_id) is None:
                continue
            value = profile.value()
            self.tags.write(tag_id, value)
            updates[tag_id] = value
        return updates
