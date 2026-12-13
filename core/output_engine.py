"""Authorized, verified command execution engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from core.event_bus import EventBus


@dataclass
class OutputCommand:
    command_id: str
    display_name: str
    target: str
    transport: str = "simulator"
    payload_template: str = ""
    required_permission: str = "operator"
    confirmation_required: bool = False
    timeout_seconds: float = 5.0
    retry_count: int = 0
    dangerous: bool = False
    interlocks: list[str] = field(default_factory=list)
    feedback_tag: str | None = None
    state: str = "CREATED"


class OutputEngine:
    def __init__(self, event_bus: EventBus | None = None) -> None:
        self.event_bus = event_bus or EventBus()
        self.commands: dict[str, OutputCommand] = {}
        self._transports: dict[str, Callable[[str, str], bool]] = {}
        self.emergency_inhibit = False
        self._last_feedback: dict[str, object] = {}

    def register_command(self, command: OutputCommand) -> None:
        self.commands[command.command_id] = command

    def register_transport(self, name: str, handler: Callable[[str, str], bool]) -> None:
        self._transports[name] = handler

    def set_feedback(self, tag_id: str, value: object) -> None:
        self._last_feedback[tag_id] = value

    def execute(self, command_id: str, operator: str, permissions: set[str],
                station_permissions: set[str], operating_mode: str = "RUN",
                interlock_values: dict[str, object] | None = None,
                confirmed: bool = False) -> tuple[bool, str]:
        command = self.commands.get(command_id)
        if command is None:
            return False, "REJECTED: command is not configured"
        if self.emergency_inhibit:
            command.state = "REJECTED"
            return False, "REJECTED: emergency software inhibit active"
        if command.required_permission not in permissions:
            command.state = "REJECTED"
            return False, "REJECTED: operator permission denied"
        if command.required_permission not in station_permissions:
            command.state = "REJECTED"
            return False, "REJECTED: station permission denied"
        if operating_mode not in {"RUN", "MAINTENANCE"}:
            command.state = "REJECTED"
            return False, "REJECTED: operating mode denied"
        if command.confirmation_required and not confirmed:
            command.state = "WAITING_CONFIRMATION"
            return False, "WAITING_CONFIRMATION"

        command.state = "VALIDATING"
        values = interlock_values or {}
        for interlock in command.interlocks:
            value = values.get(interlock)
            if value is None or value is False:
                command.state = "REJECTED"
                return False, f"REJECTED: interlock {interlock} is not satisfied"

        transport = self._transports.get(command.transport)
        if transport is None:
            command.state = "FAILED"
            return False, "FAILED: output transport unavailable"

        command.state = "SENDING"
        try:
            sent = transport(command.target, command.payload_template)
        except Exception as exc:
            command.state = "FAILED"
            return False, f"FAILED: {exc}"
        if not sent:
            command.state = "FAILED"
            return False, "FAILED: transport rejected the command"

        command.state = "SENT"
        if command.feedback_tag:
            feedback = self._last_feedback.get(command.feedback_tag)
            if feedback is None:
                command.state = "TIMED_OUT"
                return False, "TIMED_OUT: feedback was not available"
            command.state = "VERIFIED"
        else:
            command.state = "ACKNOWLEDGED"
        self.event_bus.publish("output.executed", command_id=command_id, operator=operator)
        return True, command.state
