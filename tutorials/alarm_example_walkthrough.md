# Alarm Example Walkthrough

This exercise uses `examples/alarm_system/project.tksp`.

## 1. Open the project

1. Choose **File > Open Project**.
2. Select `examples/alarm_system/project.tksp`.
3. Inspect the two annunciators:
   - High Temperature
   - Motor P-101 Fault
4. Inspect the Acknowledge and Silence buttons.

## 2. Preview runtime behavior

1. Choose **Project > Preview**.
2. Confirm both annunciators appear active.
3. Confirm the alarm screen remains readable.
4. Open **Tools > Alarm Dashboard**.

## 3. Activate an alarm

```python
from alarms.alarm_engine import Alarm, AlarmEngine

alarms = AlarmEngine()
alarms.add_alarm(Alarm(
    "temp-high",
    "High Temperature",
    "Temperature exceeds limit",
    "plant.temperature",
    priority=2,
))
alarms.evaluate("temp-high", True, value=95)
print(alarms.get_alarm("temp-high").state)
```

Expected state:

```text
ACTIVE_UNACKNOWLEDGED
```

## 4. Acknowledge and silence

```python
alarms.acknowledge("temp-high", "operator")
print(alarms.get_alarm("temp-high").state)
```

Expected state:

```text
ACTIVE_ACKNOWLEDGED
```

Silence is separate from acknowledgement. Silence stops sound while visual
indication remains according to alarm state.

## 5. Return and reset

```python
alarms.evaluate("temp-high", False)
print(alarms.get_alarm("temp-high").state)
alarms.reset("temp-high", "operator")
print(alarms.get_alarm("temp-high").state)
```

Expected progression:

```text
RETURNED_TO_NORMAL
NORMAL
```

## 6. Verify the lifecycle

Review alarm journal entries for:

- Activated
- Acknowledged
- Returned to normal
- Reset
