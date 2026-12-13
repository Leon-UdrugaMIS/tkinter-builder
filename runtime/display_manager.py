"""Monitor discovery abstraction and monitor assignment."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Monitor:
    monitor_id: str
    x: int
    y: int
    width: int
    height: int
    primary: bool = False


class DisplayManager:
    def __init__(self) -> None:
        self.monitors: dict[str, Monitor] = {}
        self.assignments: dict[str, str] = {}

    def add_monitor(self, monitor: Monitor) -> None:
        self.monitors[monitor.monitor_id] = monitor

    def assign_station(self, station_id: str, monitor_id: str) -> None:
        if monitor_id not in self.monitors:
            raise KeyError(f"Unknown monitor: {monitor_id}")
        self.assignments[station_id] = monitor_id

    def station_monitor(self, station_id: str) -> Monitor | None:
        monitor_id = self.assignments.get(station_id)
        return self.monitors.get(monitor_id) if monitor_id else None
