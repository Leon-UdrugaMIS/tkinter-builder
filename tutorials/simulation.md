# Simulation

Runtime Preview and the simulator let you test without real hardware.

## Tag simulator

```python
from core.application import Application
from core.project import Project

application = Application()
errors = application.start(Project())
updates = application.runtime.update_simulation()
print(updates)
application.stop()
```

## Inject quality states

```python
runtime = application.runtime
runtime.tags.set_quality("TT100.Value", "BAD")
print(runtime.tags.read("TT100.Value"))
```

BAD, STALE and DISCONNECTED values must not become valid live measurements.

## Inject alarm conditions

```python
runtime.alarms.evaluate("alarm-high-temperature", True, value=95)
runtime.alarms.acknowledge("alarm-high-temperature", "operator")
```

## Simulated outputs

Register only a simulator transport for test runs. Do not register a real MQTT,
Modbus or HTTP output transport in a simulation-only environment.

## Test reports

```python
from core.test_engine import TestEngine, TestCase

engine = TestEngine()
engine.add_case(TestCase("alarm", "Alarm activation",
                        action=lambda: True, expected=True))
report = engine.run()
print(report.passed, report.failed)
```

Runtime Preview is an independent Tkinter window that mirrors the project canvas.
Use tag values and simulator values without opening real hardware transports.
Simulation must not accidentally send real commands.
