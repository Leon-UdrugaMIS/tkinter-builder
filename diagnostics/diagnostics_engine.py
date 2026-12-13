"""Central system health and event diagnostics."""

from __future__ import annotations

import time
from dataclasses import dataclass

from core.event_bus import EventBus


@dataclass
class Health:
    name: str
    state: str = "OK"
    message: str = ""
    updated_at: float = 0.0


class DiagnosticsEngine:
    def __init__(self, event_bus: EventBus | None = None) -> None:
        self.event_bus = event_bus or EventBus()
        self.health: dict[str, Health] = {}
        self.events: list[dict] = []

    def record(self, name: str, state: str = "OK", message: str = "") -> None:
        if state not in {"OK", "WARNING", "ERROR", "DISCONNECTED"}:
            raise ValueError(f"Invalid health state: {state}")
        item = Health(name, state, message, time.time())
        self.health[name] = item
        event = {"timestamp": item.updated_at, "name": name, "state": state, "message": message}
        self.events.append(event)
        self.event_bus.publish("diagnostics.changed", name=name, state=state)

    def snapshot(self) -> dict[str, dict]:
        return {
            name: {"state": item.state, "message": item.message, "updated_at": item.updated_at}
            for name, item in sorted(self.health.items())
        }
