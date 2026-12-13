"""Component event definitions and assignments."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


SUPPORTED_EVENTS = (
    "Click", "Double Click", "Change", "Submit", "Focus", "Blur",
    "Enter", "Leave", "Right Click", "Keyboard Shortcut", "Long Press",
    "Timer", "Variable Changed", "Tag Changed", "Alarm Activated",
    "Alarm Resolved", "Output Completed", "Connection Lost",
    "Connection Restored", "Screen Opened", "Screen Closed",
    "Operator Login", "Operator Logout", "Custom",
)


@dataclass
class ComponentEvent:
    event_name: str
    function_name: str = ""
    parameters: dict[str, Any] = field(default_factory=dict)
    condition: str = ""
    debounce_ms: int = 0
    throttle_ms: int = 0
    execution_mode: str = "synchronous"
    error_handling: str = "log"
    permission: str = ""

    def validate(self) -> list[str]:
        errors = []
        if self.event_name not in SUPPORTED_EVENTS:
            errors.append(f"Unsupported event: {self.event_name}")
        if self.debounce_ms < 0 or self.throttle_ms < 0:
            errors.append("Event timing values cannot be negative")
        if self.execution_mode not in {"synchronous", "threaded", "queued"}:
            errors.append(f"Unsupported execution mode: {self.execution_mode}")
        return errors
