"""Authoritative alarm lifecycle engine."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Iterable

from core.event_bus import EventBus


@dataclass
class Alarm:
    alarm_id: str
    name: str
    message: str
    source_tag: str
    priority: int = 3
    group: str = "General"
    enabled: bool = True
    latched: bool = True
    state: str = "NORMAL"
    shelved_until: float | None = None
    journal: list[dict] = field(default_factory=list)


class AlarmEngine:
    def __init__(self, event_bus: EventBus | None = None) -> None:
        self.event_bus = event_bus or EventBus()
        self._alarms: dict[str, Alarm] = {}
        self.history: list[dict] = []

    def add_alarm(self, alarm: Alarm) -> None:
        if alarm.priority not in range(1, 5):
            raise ValueError("Alarm priority must be from 1 to 4")
        self._alarms[alarm.alarm_id] = alarm

    def evaluate(self, alarm_id: str, active: bool, value: object = None) -> str:
        alarm = self._alarms.get(alarm_id)
        if alarm is None:
            raise KeyError(f"Unknown alarm: {alarm_id}")
        if not alarm.enabled or (alarm.shelved_until and time.time() < alarm.shelved_until):
            return alarm.state

        if active and alarm.state in {"NORMAL", "RETURNED_TO_NORMAL"}:
            self._transition(alarm, "ACTIVE_UNACKNOWLEDGED", "activated", value)
        elif not active and alarm.state.startswith("ACTIVE"):
            self._transition(alarm, "RETURNED_TO_NORMAL", "returned to normal", value)
        elif not active and alarm.state == "RETURNED_TO_NORMAL":
            self._transition(alarm, "NORMAL", "reset", value)
        return alarm.state

    def acknowledge(self, alarm_id: str, operator: str = "unknown") -> bool:
        alarm = self._alarms.get(alarm_id)
        if alarm is None:
            return False
        if alarm.state == "ACTIVE_UNACKNOWLEDGED":
            self._transition(alarm, "ACTIVE_ACKNOWLEDGED", "acknowledged", operator=operator)
            return True
        return False

    def silence(self, alarm_id: str, operator: str = "unknown") -> bool:
        alarm = self._alarms.get(alarm_id)
        if alarm is None:
            return False
        self._transition(alarm, alarm.state, "silenced", operator=operator)
        return True

    def shelve(self, alarm_id: str, duration_seconds: float, operator: str = "unknown") -> bool:
        alarm = self._alarms.get(alarm_id)
        if alarm is None:
            return False
        alarm.shelved_until = time.time() + max(0, duration_seconds)
        self._transition(alarm, "SHELVED", "shelved", operator=operator)
        return True

    def unshelve(self, alarm_id: str, operator: str = "unknown") -> bool:
        alarm = self._alarms.get(alarm_id)
        if alarm is None:
            return False
        alarm.shelved_until = None
        self._transition(alarm, "NORMAL", "unshelved", operator=operator)
        return True

    def reset(self, alarm_id: str, operator: str = "unknown") -> bool:
        alarm = self._alarms.get(alarm_id)
        if alarm is None:
            return False
        if alarm.state == "RETURNED_TO_NORMAL":
            self._transition(alarm, "NORMAL", "reset", operator=operator)
            return True
        return False

    def active_alarms(self) -> list[Alarm]:
        return [alarm for alarm in self._alarms.values() if alarm.state.startswith("ACTIVE")]

    def get_alarm(self, alarm_id: str) -> Alarm | None:
        return self._alarms.get(alarm_id)

    def _transition(self, alarm: Alarm, state: str, action: str,
                    value: object = None, operator: str = "") -> None:
        previous = alarm.state
        alarm.state = state
        entry = {
            "timestamp": time.time(),
            "alarm_id": alarm.alarm_id,
            "previous": previous,
            "state": state,
            "action": action,
            "value": value,
            "operator": operator,
        }
        alarm.journal.append(entry)
        self.history.append(entry)
        self.event_bus.publish("alarm.changed", alarm_id=alarm.alarm_id, state=state)
