# Alarms and Annunciators

This tutorial creates an alarm, activates it, acknowledges it and confirms
return-to-normal behavior.

## 1. Define the alarm

Open the alarm project example or create an alarm configuration:

```python
from alarms.alarm_engine import Alarm, AlarmEngine

alarms = AlarmEngine()
alarms.add_alarm(Alarm(
    alarm_id="temp-high",
    name="High Temperature",
    message="Temperature exceeds limit",
    source_tag="plant.temperature",
    priority=2,
    group="Process",
))
```

Priority values are:

- `1`: Critical
- `2`: High
- `3`: Medium
- `4`: Low

## 2. Activate and acknowledge

```python
alarms.evaluate("temp-high", True, value=95)
print(alarms.get_alarm("temp-high").state)

alarms.acknowledge("temp-high", "operator")
print(alarms.get_alarm("temp-high").state)
```

The states should progress from `ACTIVE_UNACKNOWLEDGED` to
`ACTIVE_ACKNOWLEDGED`.

## 3. Return to normal and reset

```python
alarms.evaluate("temp-high", False)
print(alarms.get_alarm("temp-high").state)

alarms.reset("temp-high", "operator")
print(alarms.get_alarm("temp-high").state)
```

The alarm should move to `RETURNED_TO_NORMAL` and then `NORMAL`.

## 4. Silence and shelve

```python
alarms.silence("temp-high", "operator")
alarms.shelve("temp-high", duration_seconds=300, operator="engineer")
alarms.unshelve("temp-high", "engineer")
```

Silencing affects annunciator sound behavior. Shelving must use an explicit
operator identity and duration.

## 5. Inspect the journal

```python
for entry in alarms.history:
    print(entry["alarm_id"], entry["action"], entry["timestamp"])
```

Keep the journal to verify activation, acknowledgement, return-to-normal and
reset transitions.

## Next

- Open [examples/alarm_system/project.tksp](../examples/alarm_system/project.tksp).
- Open **Tools > Alarm Dashboard**.
- Use [Testing](testing.md) to verify alarm behavior.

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
