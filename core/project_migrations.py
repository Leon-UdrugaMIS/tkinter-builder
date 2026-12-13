"""Schema migration helpers for project files."""

from __future__ import annotations

import copy
from typing import Any


CURRENT_SCHEMA = 2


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
        version = 1
    if version < 2:
        screens = migrated.get("screens", [])
        if isinstance(screens, list):
            used_ids = {
                screen.get("screen_id")
                for screen in screens
                if isinstance(screen, dict)
                and isinstance(screen.get("screen_id"), str)
                and screen.get("screen_id").strip()
            }
            for index, screen in enumerate(screens, start=1):
                if not isinstance(screen, dict):
                    continue
                screen_id = screen.get("screen_id")
                if not isinstance(screen_id, str) or not screen_id.strip():
                    screen_id = f"screen-legacy-{index}"
                    while screen_id in used_ids:
                        screen_id += "-copy"
                    screen["screen_id"] = screen_id
                    used_ids.add(screen_id)
                screen.setdefault("parent_id", None)
    migrated["schema_version"] = CURRENT_SCHEMA
    return migrated
