"""Filtered alarm dashboard view model."""

from __future__ import annotations

from alarms.alarm_engine import Alarm, AlarmEngine


class AlarmDashboard:
    def __init__(self, engine: AlarmEngine) -> None:
        self.engine = engine

    def active(self) -> list[Alarm]:
        return [alarm for alarm in self.engine.active_alarms()]

    def unacknowledged(self) -> list[Alarm]:
        return [
            alarm for alarm in self.engine._alarms.values()
            if alarm.state == "ACTIVE_UNACKNOWLEDGED"
        ]

    def acknowledged(self) -> list[Alarm]:
        return [
            alarm for alarm in self.engine._alarms.values()
            if alarm.state == "ACTIVE_ACKNOWLEDGED"
        ]

    def filter(self, priority: int | None = None, group: str | None = None,
               query: str | None = None) -> list[Alarm]:
        results = list(self.engine._alarms.values())
        if priority is not None:
            results = [alarm for alarm in results if alarm.priority == priority]
        if group:
            results = [alarm for alarm in results if alarm.group == group]
        if query:
            needle = query.lower()
            results = [
                alarm for alarm in results
                if needle in alarm.name.lower() or needle in alarm.message.lower()
            ]
        return results
