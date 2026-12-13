# Backend API

## Function Registry

Register Python callables and invoke them with checked Python signatures.

```python
from backend.function_registry import FunctionRegistry

registry = FunctionRegistry()
registry.register("start_motor", lambda speed: f"Starting at {speed}")
registry.call("start_motor", 1200)
```

## Tag Database

Use `TagDatabase.define`, `read`, `write`, and `set_quality` for authoritative runtime values.
Writes enforce read-only/system-only access and configured minimum/maximum ranges.

## Alarm Engine

Use `AlarmEngine.evaluate`, `acknowledge`, `silence`, `shelve`, `unshelve`, and `reset`.
Important state transitions are published through the event bus and retained in alarm journals.

## Output Engine

Commands must pass permission, station, operating mode, confirmation, interlock, and transport checks.
Stale or missing feedback and interlock values fail closed.

## Event Bus

```python
bus.subscribe("runtime.started", lambda **payload: print(payload))
bus.publish("runtime.started", project="Industrial HMI")
```

## Runtime Lifecycle

```python
from runtime.runtime_engine import RuntimeEngine

runtime = RuntimeEngine()
errors = runtime.start(project)
if not errors:
    runtime.stop()
```
