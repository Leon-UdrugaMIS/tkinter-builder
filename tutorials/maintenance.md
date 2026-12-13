# Diagnostics and Maintenance

## Performance monitor

```python
from diagnostics.performance_monitor import PerformanceMonitor

monitor = PerformanceMonitor()
sample = monitor.sample(component_count=18, tag_count=12)
print(sample)
```

## Central event journal

```python
from diagnostics.event_journal import EventJournal

journal = EventJournal("logs/events.jsonl")
journal.record("runtime", "startup", project="Industrial HMI")
journal.record("alarm", "activated", alarm_id="temp-high")
print(journal.query("alarm"))
```

## Maintenance plan

```python
from diagnostics.maintenance import MaintenanceManager, MaintenancePlan

maintenance = MaintenanceManager()
plan = MaintenancePlan("motor-1", "Inspect bearings", interval_hours=100)
plan.update_hours(100)
maintenance.add_plan(plan)
print(maintenance.due_plans())
```

## Work order

```python
order = maintenance.create_work_order(
    "wo-1",
    "motor-1",
    "Inspect motor bearings",
    assignee="maintenance",
)
maintenance.complete_work_order(order.work_order_id)
print(order.status)
```
