"""Safely gated optional serial and Modbus adapters."""

from __future__ import annotations

from core.protocol_adapter import ProtocolAdapter


class SerialAdapter(ProtocolAdapter):
    def __init__(self, connection, baud_rate: int = 9600, timeout: float = 1.0) -> None:
        super().__init__(connection)
        self.baud_rate = baud_rate
        self.timeout = timeout
        self._serial = None

    def connect(self) -> bool:
        try:
            import serial
        except ImportError:
            raise RuntimeError("PySerial is not installed")
        self._serial = serial.Serial(
            self.connection.host,
            baudrate=self.baud_rate,
            timeout=self.timeout,
        )
        return self._serial.is_open

    def disconnect(self) -> None:
        if self._serial is not None and self._serial.is_open:
            self._serial.close()

    def read(self, address: str) -> str:
        if self._serial is None or not self._serial.is_open:
            raise ConnectionError("Serial port is disconnected")
        line = self._serial.readline()
        return line.decode("utf-8", errors="replace").strip()

    def write(self, address: str, value: object) -> bool:
        if self._serial is None or not self._serial.is_open:
            raise ConnectionError("Serial port is disconnected")
        payload = f"{address}={value}\n".encode("utf-8")
        return self._serial.write(payload) == len(payload)


class ModbusTcpAdapter(ProtocolAdapter):
    def __init__(self, connection, unit_id: int = 1) -> None:
        super().__init__(connection)
        self.unit_id = unit_id
        self._client = None

    def connect(self) -> bool:
        try:
            from pymodbus.client import ModbusTcpClient
        except ImportError:
            raise RuntimeError("pymodbus is not installed")
        self._client = ModbusTcpClient(
            host=self.connection.host,
            port=self.connection.port or 502,
        )
        return self._client.connect()

    def disconnect(self) -> None:
        if self._client is not None:
            self._client.close()

    def read(self, address: str):
        if self._client is None:
            raise ConnectionError("Modbus is disconnected")
        try:
            register = int(address)
        except ValueError as exc:
            raise ValueError("Modbus address must be an integer register") from exc
        result = self._client.read_holding_registers(register, count=1, slave=self.unit_id)
        if result.isError():
            raise IOError(str(result))
        return result.registers[0]

    def write(self, address: str, value: object) -> bool:
        if self._client is None:
            raise ConnectionError("Modbus is disconnected")
        register = int(address)
        result = self._client.write_register(register, int(value), slave=self.unit_id)
        return not result.isError()
