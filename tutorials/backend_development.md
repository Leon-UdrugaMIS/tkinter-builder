# Backend Programming

Backend functions run outside the visual designer and are invoked through a
registered API.

## Register a function

Backend functions can be registered with `FunctionRegistry`:

```python
from backend.function_registry import FunctionRegistry

registry = FunctionRegistry()

def start_motor(speed: float) -> str:
    return f"Motor requested at {speed} RPM"

registry.register("start_motor", start_motor)
print(registry.call("start_motor", 1200))
```

The registry validates Python function arguments through `inspect.signature`.

## Assign it to an event

1. Select a component.
2. Open the **Events** panel.
3. Select an event such as `Click`.
4. Enter `start_motor` as the backend function name.
5. Save the project.

Event assignments are stored in the project and must use registered function
names. Project JSON does not execute source code directly.

## Validate parameters

```python
def set_speed(speed: float) -> str:
    if speed < 0 or speed > 3000:
        raise ValueError("Speed outside allowed range")
    return f"Requested {speed} RPM"

registry.register("set_speed", set_speed)
```

Invalid backend parameters raise errors instead of silently continuing.

## Safe background work

Tkinter UI updates must not be performed directly from worker threads.
Perform background work separately, then publish an event or return data to the
Tkinter thread.
