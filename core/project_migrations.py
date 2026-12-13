"""Schema migration helpers for project files."""

from __future__ import annotations

import copy
from typing import Any


CURRENT_SCHEMA = 1


def migrate_project(data: dict[str, Any]) -> dict[str, Any]:
    migrated = copy.deepcopy(data)
    version = int(migrated.get("schema_version", 0))
    if version < 1:
        migrated.setdefault("name", "Untitled")
        migrated.setdefault("width", 1000)
        migrated.setdefault("height", 600)
        migrated.setdefault("components", [])
        migrated.setdefault("tags", {})
        migrated.setdefault("screens", [{"name": "Main Screen", "components": migrated["components"]}])
        migrated.setdefault("bindings", [])
        migrated.setdefault("alarms", [])
        migrated.setdefault("workflows", [])
        migrated.setdefault("layout_profiles", {
            "Compact": {"width": 800, "height": 600},
            "Tablet": {"width": 1024, "height": 768},
            "Desktop": {"width": 1440, "height": 900},
            "Large": {"width": 1920, "height": 1080},
        })
        migrated.setdefault("events", [])
    migrated["schema_version"] = CURRENT_SCHEMA
    return migrated
