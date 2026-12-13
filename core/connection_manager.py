"""Connection lifecycle and diagnostics."""

from __future__ import annotations

import time
from core.protocol_adapter import ConnectionInfo, ProtocolAdapter
from core.retry_policy import RetryPolicy


class ConnectionManager:
    def __init__(self, retry_attempts: int = 3) -> None:
        self.adapters: dict[str, ProtocolAdapter] = {}
        self.stats: dict[str, dict[str, object]] = {}
        self.retry_policy = RetryPolicy(retry_attempts)

    def register(self, adapter: ProtocolAdapter) -> None:
        info = adapter.connection
        self.adapters[info.name] = adapter
        self.stats[info.name] = {
            "message_count": 0,
            "error_count": 0,
            "reconnect_count": 0,
            "last_success": None,
            "last_error": "",
        }

    def connect(self, name: str) -> bool:
        adapter = self.adapters[name]
        adapter.connection.state = "CONNECTING"
        try:
            connected = adapter.connect()
            adapter.connection.state = "CONNECTED" if connected else "ERROR"
            if connected:
                self.stats[name]["last_success"] = time.time()
                self.stats[name]["reconnect_count"] = int(self.stats[name]["reconnect_count"]) + 1
            return connected
        except Exception as exc:
            adapter.connection.state = "ERROR"
            adapter.connection.last_error = str(exc)
            self.stats[name]["error_count"] = int(self.stats[name]["error_count"]) + 1
            self.stats[name]["last_error"] = str(exc)
            return False

    def disconnect(self, name: str) -> None:
        adapter = self.adapters[name]
        adapter.disconnect()
        adapter.connection.state = "DISCONNECTED"

    def read(self, name: str, address: str):
        adapter = self.adapters[name]
        try:
            value = self.retry_policy.run(lambda: adapter.read(address))
            self.stats[name]["message_count"] = int(self.stats[name]["message_count"]) + 1
            self.stats[name]["last_success"] = time.time()
            return value
        except Exception as exc:
            self.stats[name]["error_count"] = int(self.stats[name]["error_count"]) + 1
            adapter.connection.last_error = str(exc)
            return None

    def write(self, name: str, address: str, value: object) -> bool:
        adapter = self.adapters[name]
        try:
            sent = adapter.write(address, value)
            self.stats[name]["message_count"] = int(self.stats[name]["message_count"]) + 1
            if sent:
                self.stats[name]["last_success"] = time.time()
            return sent
        except Exception as exc:
            self.stats[name]["error_count"] = int(self.stats[name]["error_count"]) + 1
            adapter.connection.last_error = str(exc)
            return False
