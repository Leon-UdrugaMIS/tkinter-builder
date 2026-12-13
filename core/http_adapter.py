"""HTTP/HTTPS protocol adapter using the Python standard library."""

from __future__ import annotations

import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from core.protocol_adapter import ProtocolAdapter


class HttpAdapter(ProtocolAdapter):
    def __init__(self, connection, timeout: float = 5.0,
                 headers: dict[str, str] | None = None) -> None:
        super().__init__(connection)
        self.timeout = timeout
        self.headers = dict(headers or {})
        self.connected = False

    def connect(self) -> bool:
        host = self.connection.host.strip()
        if not host:
            return False
        self.connected = True
        return True

    def disconnect(self) -> None:
        self.connected = False

    def _url(self, address: str) -> str:
        address = address.strip("/")
        host = self.connection.host.rstrip("/")
        return f"{host}/{address}" if address else host

    def read(self, address: str):
        if not self.connected:
            raise ConnectionError("HTTP adapter is disconnected")
        request = Request(
            self._url(address),
            method="GET",
            headers={"Accept": "application/json", **self.headers},
        )
        with urlopen(request, timeout=self.timeout) as response:
            payload = response.read().decode("utf-8")
        try:
            return json.loads(payload)
        except json.JSONDecodeError:
            return payload

    def write(self, address: str, value: object) -> bool:
        if not self.connected:
            raise ConnectionError("HTTP adapter is disconnected")
        payload = json.dumps(value).encode("utf-8")
        request = Request(
            self._url(address),
            data=payload,
            method="PUT",
            headers={"Content-Type": "application/json", **self.headers},
        )
        with urlopen(request, timeout=self.timeout) as response:
            return 200 <= response.status < 300
