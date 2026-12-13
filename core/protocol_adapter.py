"""Extensible I/O protocol adapter interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class ConnectionInfo:
    name: str
    protocol: str
    host: str = ""
    port: int = 0
    state: str = "DISCONNECTED"
    last_error: str = ""


class ProtocolAdapter(ABC):
    def __init__(self, connection: ConnectionInfo) -> None:
        self.connection = connection

    @abstractmethod
    def connect(self) -> bool:
        """Connect to the configured endpoint."""

    @abstractmethod
    def disconnect(self) -> None:
        """Disconnect from the configured endpoint."""

    @abstractmethod
    def read(self, address: str) -> Any:
        """Read a value from an address."""

    @abstractmethod
    def write(self, address: str, value: Any) -> bool:
        """Write a value to an address."""
