# Backend Programming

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
