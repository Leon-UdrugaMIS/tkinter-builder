"""Project model and JSON persistence."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import os
import tempfile
from typing import Any
from core.project_migrations import migrate_project


DEFAULT_COMPONENTS = [
    {
        "id": "header",
        "type": "Panel",
        "name": "Header",
        "x": 36,
        "y": 20,
        "w": 928,
        "h": 82,
        "props": {"bg": "#1e293b", "outline": "#334155", "text": "PLANT MONITORING"},
    },
    {
        "id": "title",
        "type": "Label",
        "name": "Application Title",
        "x": 64,
        "y": 44,
        "w": 290,
        "h": 34,
        "props": {"text": "PROCESS OVERVIEW", "text_color": "#f8fafc", "font_size": 18, "bold": True},
    },
    {
        "id": "live",
        "type": "Indicator",
        "name": "System Live",
        "x": 834,
        "y": 48,
        "w": 100,
        "h": 30,
        "props": {"text": "SYSTEM LIVE", "on_color": "#22c55e", "off_color": "#475569", "state": True},
    },
    {
        "id": "motor",
        "type": "Motor",
        "name": "Pump P-101",
        "x": 58,
        "y": 146,
        "w": 170,
        "h": 150,
        "props": {"text": "PUMP P-101", "state": True, "on_color": "#22c55e"},
    },
    {
        "id": "tank",
        "type": "Tank",
        "name": "Storage Tank",
        "x": 256,
        "y": 136,
        "w": 190,
        "h": 190,
        "props": {"text": "TK-100", "value": 68, "unit": "%"},
    },
    {
        "id": "gauge",
        "type": "Gauge",
        "name": "Temperature",
        "x": 492,
        "y": 134,
        "w": 220,
        "h": 194,
        "props": {"text": "TEMPERATURE", "value": 73, "unit": "°C", "min": 0, "max": 100},
    },
    {
        "id": "trend",
        "type": "Line Graph",
        "name": "Temperature Trend",
        "x": 742,
        "y": 136,
        "w": 222,
        "h": 192,
        "props": {"text": "24H TREND", "value": 73, "unit": "°C"},
    },
    {
        "id": "alarm",
        "type": "Annunciator",
        "name": "High Temperature",
        "x": 58,
        "y": 354,
        "w": 388,
        "h": 54,
        "props": {"text": "HIGH TEMPERATURE", "priority": "Warning", "active": True, "blink": True},
    },
    {
        "id": "status",
        "type": "Label",
        "name": "Footer Status",
        "x": 58,
        "y": 526,
        "w": 906,
        "h": 32,
        "props": {"text": "TAG DATABASE  •  4 SOURCES CONNECTED     |     LAST UPDATE  14:32:18", "text_color": "#94a3b8", "font_size": 11},
    },
]


class Project:
    def __init__(self) -> None:
        self.name = "Industrial HMI"
        self.width = 1000
        self.height = 600
        self.components = copy.deepcopy(DEFAULT_COMPONENTS)
        self.tags = {
            "TK100.Level": 68,
            "P101.Running": True,
            "TT100.Value": 73.4,
            "Alarm.HighTemp": True,
        }
        self.schema_version = 1
        self.screens = [{"name": "Main Screen", "components": copy.deepcopy(self.components)}]
        self.bindings = []
        self.alarms = [
            {
                "alarm_id": "alarm-high-temperature",
                "name": "High Temperature",
                "message": "Temperature exceeded configured limit",
                "source_tag": "TT100.Value",
                "priority": 2,
                "group": "Process",
                "enabled": True,
            }
        ]
        self.workflows = [
            {"workflow_id": "startup", "name": "Runtime Startup", "enabled": True, "nodes": []}
        ]
        self.layout_profiles = {
            "Compact": {"width": 800, "height": 600},
            "Tablet": {"width": 1024, "height": 768},
            "Desktop": {"width": 1440, "height": 900},
            "Large": {"width": 1920, "height": 1080},
        }
        self.events = []

    def snapshot(self) -> dict[str, Any]:
        return copy.deepcopy({
            "name": self.name,
            "width": self.width,
            "height": self.height,
            "components": self.components,
            "tags": self.tags,
            "schema_version": self.schema_version,
            "screens": self.screens,
            "bindings": self.bindings,
            "alarms": self.alarms,
            "workflows": self.workflows,
            "layout_profiles": self.layout_profiles,
            "events": self.events,
        })

    def restore(self, data: dict[str, Any]) -> None:
        self.name = data.get("name", "Untitled")
        self.width = int(data.get("width", 1000))
        self.height = int(data.get("height", 600))
        self.components = copy.deepcopy(data.get("components", []))
        self.tags = copy.deepcopy(data.get("tags", {}))
        self.schema_version = int(data.get("schema_version", 1))
        self.screens = copy.deepcopy(data.get("screens", [{"name": "Main Screen", "components": self.components}]))
        self.bindings = copy.deepcopy(data.get("bindings", []))
        self.alarms = copy.deepcopy(data.get("alarms", []))
        self.workflows = copy.deepcopy(data.get("workflows", []))
        self.layout_profiles = copy.deepcopy(data.get("layout_profiles", {
            "Compact": {"width": 800, "height": 600},
            "Tablet": {"width": 1024, "height": 768},
            "Desktop": {"width": 1440, "height": 900},
            "Large": {"width": 1920, "height": 1080},
        }))
        self.events = copy.deepcopy(data.get("events", []))

    def add_screen(self, name: str) -> dict[str, Any]:
        screen = {"name": name, "components": []}
        self.screens.append(screen)
        return screen

    def remove_screen(self, name: str) -> bool:
        if len(self.screens) <= 1:
            return False
        for index, screen in enumerate(self.screens):
            if screen.get("name") == name:
                del self.screens[index]
                return True
        return False

    def save(self, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.snapshot(), indent=2)
        fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent, text=True)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, target)
        except Exception:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass
            raise

    @classmethod
    def load(cls, path: str | Path) -> "Project":
        data = migrate_project(json.loads(Path(path).read_text(encoding="utf-8")))
        project = cls()
        project.restore(data)
        return project
