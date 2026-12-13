"""Authoritative tag database and quality-aware tag values."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any


VALID_QUALITY = {"GOOD", "UNCERTAIN", "BAD", "STALE", "DISCONNECTED"}
VALID_ACCESS = {"READ_ONLY", "READ_WRITE", "SYSTEM_ONLY"}


@dataclass
class Tag:
    tag_id: str
    display_name: str = ""
    data_type: str = "float"
    description: str = ""
    unit: str = ""
    default_value: Any = None
    minimum: float | None = None
    maximum: float | None = None
    access: str = "READ_WRITE"
    source: str = "manual"
    quality: str = "GOOD"
    timestamp: float = field(default_factory=time.time)
    enabled: bool = True
    archived: bool = False
    value: Any = None

    def __post_init__(self) -> None:
        if self.value is None:
            self.value = self.default_value


class TagDatabase:
    def __init__(self) -> None:
        self._tags: dict[str, Tag] = {}
        self._lock = threading.RLock()

    def define(self, tag: Tag) -> Tag:
        if tag.access not in VALID_ACCESS:
            raise ValueError(f"Invalid tag access: {tag.access}")
        if tag.quality not in VALID_QUALITY:
            raise ValueError(f"Invalid tag quality: {tag.quality}")
        with self._lock:
            self._tags[tag.tag_id] = tag
        return tag

    def get_tag(self, tag_id: str) -> Tag | None:
        with self._lock:
            return self._tags.get(tag_id)

    def read(self, tag_id: str) -> Any:
        tag = self.get_tag(tag_id)
        if tag is None:
            raise KeyError(f"Unknown tag: {tag_id}")
        if not tag.enabled or tag.archived:
            return None
        if tag.quality in {"BAD", "STALE", "DISCONNECTED"}:
            return None
        return tag.value

    def write(self, tag_id: str, value: Any, operator: str = "system") -> bool:
        with self._lock:
            tag = self._tags.get(tag_id)
            if tag is None:
                raise KeyError(f"Unknown tag: {tag_id}")
            if not tag.enabled or tag.archived:
                return False
            if tag.access not in {"READ_WRITE", "SYSTEM_ONLY"}:
                raise PermissionError(f"Tag {tag_id} is read-only")
            if tag.access == "SYSTEM_ONLY" and operator != "system":
                raise PermissionError(f"Tag {tag_id} is system-only")
            if isinstance(value, (int, float)):
                if tag.minimum is not None and value < tag.minimum:
                    raise ValueError(f"Value below minimum for {tag_id}")
                if tag.maximum is not None and value > tag.maximum:
                    raise ValueError(f"Value above maximum for {tag_id}")
            tag.value = value
            tag.quality = "GOOD"
            tag.timestamp = time.time()
            return True

    def set_quality(self, tag_id: str, quality: str) -> None:
        if quality not in VALID_QUALITY:
            raise ValueError(f"Invalid tag quality: {quality}")
        tag = self.get_tag(tag_id)
        if tag is None:
            raise KeyError(f"Unknown tag: {tag_id}")
        tag.quality = quality
        tag.timestamp = time.time()

    def archive(self, tag_id: str) -> None:
        tag = self.get_tag(tag_id)
        if tag is not None:
            tag.archived = True

    def list_tags(self) -> list[Tag]:
        with self._lock:
            return sorted(self._tags.values(), key=lambda item: item.tag_id)

    def search(self, query: str = "", tag_type: str | None = None,
               include_archived: bool = False) -> list[Tag]:
        needle = query.lower().strip()
        results = []
        with self._lock:
            for tag in self._tags.values():
                if not include_archived and tag.archived:
                    continue
                if needle and needle not in f"{tag.tag_id} {tag.display_name} {tag.description}".lower():
                    continue
                if tag_type and tag.data_type != tag_type:
                    continue
                results.append(tag)
        return sorted(results, key=lambda item: item.tag_id)
