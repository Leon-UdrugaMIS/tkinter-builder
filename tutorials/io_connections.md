# I/O and Hardware

The I/O simulator does not communicate with real equipment.

```python
from core.io_simulator import IOSimulator

temperature = IOSimulator("sine", minimum=20, maximum=90, interval=2)
print(temperature.value())
```

Supported simulation types are constant, random, sine, ramp, triangle, square and boolean.
