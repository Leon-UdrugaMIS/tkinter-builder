# I/O and Hardware

Use I/O only through connection adapters. Components must not publish raw
equipment payloads.

## Simulator

The I/O simulator does not communicate with real equipment.

```python
from core.io_simulator import IOSimulator

temperature = IOSimulator("sine", minimum=20, maximum=90, interval=2)
print(temperature.value())
```

Supported simulation types are constant, random, sine, ramp, triangle, square and boolean.

## Register a simulator connection

```python
from core.connection_manager import ConnectionManager
from core.protocol_adapter import ConnectionInfo
from core.simulator_adapter import SimulatorAdapter

connections = ConnectionManager(retry_attempts=3)
adapter = SimulatorAdapter(
    ConnectionInfo("PLC-Simulation", "Simulator"),
    kind="sine",
    minimum=20,
    maximum=90,
)
connections.register(adapter)

print(connections.connect("PLC-Simulation"))
print(connections.read("PLC-Simulation", "motor-temperature"))
```

## HTTP/HTTPS

```python
from core.http_adapter import HttpAdapter
from core.protocol_adapter import ConnectionInfo

http = HttpAdapter(
    ConnectionInfo("API", "HTTP", "http://127.0.0.1:8080"),
    timeout=5,
)
http.connect()
print(http.read("api/temperature"))
print(http.write("api/setpoint", {"value": 75}))
```

Secrets must be supplied through environment variables or a secret store. Do not
put credentials in `.tksp` JSON.

## MQTT-style local transport

```python
from core.mqtt_adapter import LocalMqttBroker, MqttAdapter
from core.protocol_adapter import ConnectionInfo

broker = LocalMqttBroker()
mqtt = MqttAdapter(ConnectionInfo("MQTT-Local", "MQTT"), broker)
mqtt.connect()
messages = []
mqtt.subscribe("plant/status", lambda topic, value: messages.append(value))
mqtt.write("plant/status", "running")
print(messages)
```

## Optional hardware dependencies

- Serial requires `pyserial`.
- Modbus TCP requires `pymodbus`.
- Missing dependencies fail explicitly instead of attempting a real unsafe write.

## Verify connection health

Open **Tools > Connection Health**. Check:

- State
- Error count
- Message count
- Last successful update
- Last error
