# Project Authoring and Schema

## Basic project

```json
{
  "name": "Monitoring Dashboard",
  "width": 1000,
  "height": 600,
  "schema_version": 2,
  "components": [],
  "screens": [],
  "tags": {},
  "bindings": [],
  "events": [],
  "alarms": [],
  "workflows": [],
  "layout_profiles": {}
}
```

## Component

```json
{
  "id": "temperature-gauge",
  "type": "Gauge",
  "name": "Temperature",
  "x": 100,
  "y": 100,
  "w": 220,
  "h": 194,
  "props": {
    "text": "Motor Temperature",
    "value": 73,
    "unit": "°C",
    "min": 0,
    "max": 120,
    "enabled": true,
    "visible": true,
    "locked": false,
    "read_only": true
  }
}
```

## Screen

```json
{
  "screen_id": "screen-1",
  "name": "Main Screen",
  "parent_id": null,
  "components": ["temperature-gauge"]
}
```

`screen_id` is the stable screen identity; `parent_id` points to another
screen's ID or is `null` for a main tab. This allows names such as `Subtab 1`
to be reused under different main tabs. Screen components may contain
component IDs or component objects. The runtime uses the IDs to distinguish
screen membership.

## Tag definition

```json
{
  "tag_id": "plant.line1.motor1.temperature",
  "display_name": "Motor Temperature",
  "data_type": "float",
  "unit": "°C",
  "minimum": 0,
  "maximum": 120,
  "access": "READ_WRITE",
  "source": "manual",
  "quality": "GOOD"
}
```

The JSON project model stores tag values in the `tags` object; detailed tag
metadata is managed through the Tag Database API.

## Binding

```json
{
  "component_id": "temperature-gauge",
  "property_name": "value",
  "tag_id": "plant.line1.motor1.temperature",
  "read_only": true,
  "conversion": "",
  "deadband": 0.5,
  "update_rate": 0.1
}
```

Read-only bindings reject writes. Two-way bindings require a read/write tag
and explicit component configuration.

## Event

```json
{
  "component_id": "start-button",
  "event_name": "Click",
  "function_name": "start_motor",
  "parameters": {},
  "condition": "",
  "execution_mode": "synchronous",
  "permission": "operator"
}
```

Event assignments refer to registered backend functions. They must not contain
arbitrary executable source code.

## Alarm

```json
{
  "alarm_id": "motor-overtemperature",
  "name": "Motor Overtemperature",
  "message": "Motor temperature exceeded limit",
  "source_tag": "plant.line1.motor1.temperature",
  "priority": 1,
  "group": "Motors",
  "enabled": true,
  "latched": true
}
```

## Workflow

```json
{
  "workflow_id": "motor-startup",
  "name": "Motor Startup",
  "enabled": true,
  "nodes": [
    {"type": "Start"},
    {"type": "If", "condition": true, "action": "check-interlocks"},
    {"type": "Execute Output", "command_id": "motor-start"},
    {"type": "End"}
  ]
}
```

## Layout profile

```json
{
  "Compact": {"width": 800, "height": 600},
  "Tablet": {"width": 1024, "height": 768},
  "Desktop": {"width": 1440, "height": 900},
  "Large": {"width": 1920, "height": 1080}
}
```

## Migration rules

The migration system adds missing fields and increments `schema_version`.
Version 2 adds stable screen IDs and nullable parent IDs; existing flat
screens migrate as top-level tabs. Unknown fields are retained unless an
explicit migration removes them.

```python
from core.project_migrations import migrate_project

legacy = {"name": "Legacy", "width": 800, "height": 600}
current = migrate_project(legacy)
print(current["schema_version"])
```

## Save, load and verify

```python
from core.project import Project
from core.project_loader import load_project
from core.project_verifier import verify_project

project = Project.load("project.tksp")
project.save("project-copy.tksp")
loaded = load_project("project-copy.tksp")
print(verify_project(loaded))
```
