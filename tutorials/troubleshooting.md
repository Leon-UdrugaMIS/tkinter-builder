# Troubleshooting Guide

## Application does not start

### Symptoms

- `ModuleNotFoundError`
- `TclError: no display name`
- Window is not visible

### Resolution

```bash
python --version
python -m tkinter
python main.py
```

On Linux with no display:

```bash
xvfb-run -a python main.py
```

On headless CI, prefer unit tests over interactive launch.

If the process stays running but no window appears on Windows, check Alt+Tab
and the taskbar for a window on another monitor. Tkinter Studio now clamps a
restored window position to the current screen on startup.

## Project cannot load

1. Validate JSON syntax.
2. Confirm required `name`, `width`, `height` and `components`.
3. Run the project verifier.
4. Check migration logs.

```python
from core.project_loader import load_project
from core.project_verifier import verify_project

project = load_project("project.tksp")
print(verify_project(project))
```

## Unknown component

Check `ComponentRegistry`:

```python
from components.component_registry import standard_component_registry

registry = standard_component_registry()
print(registry.types())
```

## Unknown tag

- Confirm the project Tag Database definition.
- Check spelling and hierarchy.
- Import tag definitions.
- Confirm the tag has not been archived.

```python
from data.tag_database import TagDatabase
database = TagDatabase()
print(database.search("motor"))
```

## Tag quality is BAD or STALE

Do not display it as a valid live value. Trace:

- Source connection
- Update timestamp
- Access mode
- Quality assignment
- Simulator fault injection

## Output command rejected

Check:

1. Operator permission
2. Station permission
3. Operating mode
4. Confirmation
5. Interlocks
6. Transport availability
7. Emergency inhibit

Missing or stale interlock values must fail closed.

## Interlock unexpectedly passes

Inspect the exact interlock value and quality. Do not treat `True` from a stale,
BAD or missing source as acceptable.

## Alarm does not activate

Check:

- Alarm is enabled.
- Source tag exists.
- Trigger condition evaluates true.
- Alarm ID is loaded in the runtime.
- Alarm is not shelved.

## Alarm does not reset

The alarm must return to normal through:

```text
ACTIVE
-> RETURNED_TO_NORMAL
-> NORMAL
```

Reset is only valid when reset conditions are satisfied.

## HTTP connection fails

Check:

- URL scheme
- Host and port
- Timeout
- TLS certificates
- HTTP status
- Credentials stored outside project JSON

## MQTT-style local test fails

Verify:

- Adapter is connected
- Broker is the same instance
- Topic matches exactly
- Subscriber callback is still registered

## Serial port fails

Check:

- PySerial is installed
- Port path is correct
- Baud rate is correct
- Device is not already open
- Permissions allow device access

## Modbus fails

Check:

- PyModbus is installed
- Host and unit ID are correct
- Register address is numeric
- Register count and byte order match the device
- Network firewall permits port 502

## Exported runtime fails

1. Compile the export.

```bash
python -m py_compile exports/application.py
```

2. Open a graphical session.
3. Verify the component JSON embedded in the export.
4. Check for unsupported custom Python components.

## Deployment checksum mismatch

Do not deploy. Restore the known package or regenerate:

```python
from core.checksum import write_checksum_manifest

write_checksum_manifest("dist/industrial-hmi")
```

Then validate and stage again.

## Watchdog timeout

Check runtime heartbeat and UI update loop:

```python
application.runtime.watchdog.check()
application.runtime.watchdog.heartbeat()
```

## Where to collect evidence

Collect:

- Project export
- Manifest
- Validation report
- Console output
- Structured logs
- Alarm journal
- Event journal
- Security audit
- Package checksum manifest
