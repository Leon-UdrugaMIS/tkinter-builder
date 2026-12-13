# Output Control

The Output Engine is the only supported route for external equipment commands.

## Create a command

```python
from core.output_engine import OutputCommand, OutputEngine

outputs = OutputEngine()
outputs.register_transport("simulator", lambda target, payload: True)
outputs.register_command(OutputCommand(
    command_id="motor-start",
    display_name="Start Motor",
    target="plant.motor1",
    transport="simulator",
    required_permission="operator",
    confirmation_required=True,
    interlocks=["motor.ready"],
))
```

## Execute through authorization

```python
success, state = outputs.execute(
    "motor-start",
    operator="engineer",
    permissions={"operator"},
    station_permissions={"operator"},
    operating_mode="RUN",
    interlock_values={"motor.ready": True},
    confirmed=True,
)
print(success, state)
```

Components must not publish arbitrary hardware commands. All equipment changes must pass through `OutputEngine`.

Every command rechecks operator permission, station permission, operating mode, confirmation and interlocks.
A stale or missing interlock fails closed.

The `emergency_inhibit` property blocks configured commands. It is software protection only and is not a replacement for a physical emergency stop or safety PLC.

## Feedback verification

Set `feedback_tag` when the output requires physical confirmation. An absent or
stale feedback value must not be reported as verified.

```python
outputs.set_feedback("motor.running", True)
```

## Command lifecycle

Commands progress through validation, queueing, sending, acknowledgement and
verification. Failure states include `REJECTED`, `FAILED`, `CANCELLED` and
`TIMED_OUT`.
