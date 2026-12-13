"""Simulation signal generator for I/O testing."""

from __future__ import annotations

import math
import random
import time


class IOSimulator:
    def __init__(self, kind: str = "constant", minimum: float = 0, maximum: float = 100,
                 interval: float = 1.0) -> None:
        if kind not in {"constant", "random", "sine", "ramp", "triangle", "square", "boolean"}:
            raise ValueError(f"Unsupported simulator type: {kind}")
        self.kind = kind
        self.minimum = minimum
        self.maximum = maximum
        self.interval = interval
        self.started = time.time()
        self.constant = minimum

    def value(self) -> float | bool:
        elapsed = time.time() - self.started
        if self.kind == "constant":
            return self.constant
        if self.kind == "random":
            return random.uniform(self.minimum, self.maximum)
        if self.kind == "sine":
            fraction = (math.sin(elapsed) + 1) / 2
            return self.minimum + fraction * (self.maximum - self.minimum)
        if self.kind == "ramp":
            cycle = elapsed % max(self.interval, 0.001)
            return self.minimum + (cycle / max(self.interval, 0.001)) * (self.maximum - self.minimum)
        if self.kind == "triangle":
            period = max(self.interval * 2, 0.001)
            phase = (elapsed % period) / period
            fraction = phase * 2 if phase <= 0.5 else (1 - phase) * 2
            return self.minimum + fraction * (self.maximum - self.minimum)
        if self.kind == "square":
            fraction = 1 if int(elapsed / max(self.interval, 0.001)) % 2 == 0 else 0
            return self.minimum if fraction == 0 else self.maximum
        if self.kind == "boolean":
            return int(elapsed / max(self.interval, 0.001)) % 2 == 0
        raise RuntimeError("Invalid simulator state")
