# Runtime Lifecycle

## Controlled startup

The runtime follows a controlled startup sequence:

```text
Load project manifest
Validate project schema
Load runtime profile
Initialize logging
Initialize security
Initialize Tag Database
Initialize I/O connections
Initialize alarm management
Initialize output engine
Initialize workflows
Initialize state machines
Initialize component runtime
Initialize station manager
Show login
Running
```

## Start a project

```python
from core.application import Application
from core.project import Project

application = Application()
project = Project()
errors = application.start(project)

if errors:
    print("Startup failed:", errors)
else:
    print(application.runtime.phase)
```

## Verify startup

After startup, verify:

- Project validation returned no errors.
- Runtime phase is `RUNNING`.
- Tag Database contains project tags.
- Alarm definitions were loaded.
- Workflow definitions were registered.
- Diagnostics report runtime health.

```python
print(application.runtime.phase)
print(application.runtime.tags.list_tags())
print(application.runtime.diagnostics.snapshot())
```

## Runtime update loop

The application should periodically:

1. Update simulated or real I/O values.
2. Update Tag Database quality and timestamps.
3. Evaluate alarm conditions.
4. Update data bindings.
5. Update component properties.
6. Record history samples.
7. Sample performance counters.
8. Heartbeat the watchdog.

```python
updates = application.runtime.update_simulation()
print(updates)
application.runtime.watchdog.check()
```

## Alarm evaluation

Evaluate alarms from authoritative tag values:

```python
temperature = application.runtime.tags.read("TT100.Value")
application.runtime.alarms.evaluate(
    "alarm-high-temperature",
    temperature is not None and temperature > 70,
    value=temperature,
)
```

## Stop sequence

Shutdown should run in reverse dependency order:

```text
Stop accepting commands
Stop workflows
Stop scheduled tasks
Stop output processing
Disconnect I/O
Stop subscriptions
Close stations
Flush journals
Persist runtime state
Close databases
Exit
```

```python
application.stop()
print(application.runtime.phase)
```

Never close a database before all services writing to it have stopped.
