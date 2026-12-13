"""Simple named state machine with guarded transitions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass
class Transition:
    source: str
    event: str
    destination: str
    guard: Callable[[], bool] | None = None


class StateMachine:
    def __init__(self, initial: str) -> None:
        self.initial = initial
        self.state = initial
        self.transitions: list[Transition] = []

    def add_transition(self, source: str, event: str, destination: str,
                       guard: Callable[[], bool] | None = None) -> None:
        self.transitions.append(Transition(source, event, destination, guard))

    def send(self, event: str) -> str:
        for transition in self.transitions:
            if transition.source == self.state and transition.event == event:
                if transition.guard is not None and not transition.guard():
                    raise PermissionError(f"Transition guard denied: {event}")
                self.state = transition.destination
                return self.state
        raise KeyError(f"No transition from {self.state} for event {event}")

    def reset(self) -> None:
        self.state = self.initial
