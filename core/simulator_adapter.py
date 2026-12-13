"""Built-in in-memory protocol adapter."""

from __future__ import annotations

from core.protocol_adapter import ProtocolAdapter
from core.io_simulator import IOSimulator


class SimulatorAdapter(ProtocolAdapter):
    def __init__(self, connection, kind: str = "constant", minimum: float = 0,
                 maximum: float = 100, interval: float = 1.0) -> None:
        super().__init__(connection)
        self.simulator = IOSimulator(kind, minimum, maximum, interval)
        self.values: dict[str, object] = {}

    def connect(self) -> bool:
        return True

    def disconnect(self) -> None:
        return None

    def read(self, address: str):
        if address not in self.values:
            self.values[address] = self.simulator.value()
        return self.values[address]

    def write(self, address: str, value: object) -> bool:
        self.values[address] = value
        return True
