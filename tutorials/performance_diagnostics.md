# Performance and Diagnostics

## Runtime health

```python
from core.application import Application
from core.project import Project

application = Application()
application.start(Project())
print(application.runtime.diagnostics.snapshot())
```

Health states:

- `OK`
- `WARNING`
- `ERROR`
- `DISCONNECTED`

## Performance monitor

```python
sample = application.runtime.performance.sample(
    component_count=18,
    tag_count=12,
    active_connections=2,
)
print(sample)
```

Track:

- CPU percent
- Memory use
- UI update rate
- Tag update rate
- Event queue size
- I/O queue size
- Backend task count
- Active connections
- Component count
- Frame processing duration

## Watchdog

```python
application.runtime.watchdog.heartbeat()
print(application.runtime.watchdog.check())
```

The watchdog enters `TIMEOUT` if runtime heartbeat stops longer than the
configured timeout.

## Central event journal

```python
journal = application.runtime.event_journal
journal.record("runtime", "startup", project="Industrial HMI")
journal.record("alarm", "activated", alarm_id="temp-high")
journal.record("output", "sent", command_id="motor-start")
print(journal.query("alarm"))
```

The journal should record:

- Runtime startup/shutdown
- Login/logout
- Alarm transitions
- Output commands
- Configuration changes
- Connection changes
- Backend exceptions
- Workflow execution
- Maintenance events

## Diagnostics dashboard

Display active:

- Errors
- Warnings
- Connection failures
- Runtime faults
- Component errors
- Backend exceptions
- Watchdog alerts
- Performance warnings

## Maintenance

```python
from diagnostics.maintenance import MaintenanceManager, MaintenancePlan

maintenance = MaintenanceManager()
plan = MaintenancePlan("motor-1", "Inspect bearings", interval_hours=100)
plan.update_hours(100)
maintenance.add_plan(plan)
print(maintenance.due_plans())
```

Create work orders with equipment ID, description and assignee. Completion
should set a timestamp and status.

```python
order = maintenance.create_work_order(
    "wo-1",
    "motor-1",
    "Inspect bearings",
    assignee="maintenance",
)
maintenance.complete_work_order("wo-1")
```
