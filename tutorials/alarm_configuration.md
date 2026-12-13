# Alarms and Annunciators

```python
from alarms.alarm_engine import Alarm, AlarmEngine

alarms = AlarmEngine()
alarms.add_alarm(Alarm(
    "temp-high", "High Temperature", "Temperature exceeds limit",
    "plant.temperature", priority=2
))

alarms.evaluate("temp-high", True)
alarms.acknowledge("temp-high", "operator")
alarms.evaluate("temp-high", False)
alarms.reset("temp-high", "operator")
```
