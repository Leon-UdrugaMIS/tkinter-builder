# Tkinter Studio v4.6

Tkinter Studio is a visual GUI and HMI designer built with Python and Tkinter.

## Run

```bash
python3 main.py
```

No third-party Python packages are required.

## Features

- Visual component canvas with selection and drag movement
- Component palette and project object hierarchy
- Properties inspector
- Copy/paste, duplicate, delete, undo and redo
- Keyboard shortcuts
- Grid and zoom controls
- JSON project save/load
- Tag Browser
- Tag quality states and range validation
- Alarm lifecycle and journal
- Authorization-aware output command engine
- Safe automation expressions
- Runtime lifecycle startup and shutdown
- Quality-aware data bindings
- Workflow execution
- Diagnostics and health events
- Project schema migration
- Standalone export renderer
- Independent station sessions
- Alarm dashboard and lifecycle filters
- State machines and project diffs
- Extensible component registry
- Persistent designer geometry and settings
- Security audit journal
- Atomic project saves and project packaging
- Protocol adapter framework and simulator connections
- Structured logging and alarm journal persistence
- Project loader, saver and verifier services
- Functional screen tabs and active-screen component filtering
- PBKDF2 operator password storage
- Centralized error reporting
- Expanded standalone component export
- Role-based permission engine
- Recent project persistence
- Top-level application lifecycle coordinator
- Packaged exported runtime in release packages
- Live tag simulation with trend history
- Runtime watchdog and diagnostics
- Alarm acknowledgement/silence controls
- Connection health dashboard
- Searchable and archivable tag database
- Tag JSON import/export
- Historical trend CSV export
- Backup and restore
- SHA-256 deployment checksums
- Deployment package validation and staging
- Deterministic test-case runner and reports
- Performance sampling
- Central event journal
- Maintenance plans and work orders
- Runtime preview window
- Standalone Python runtime export
- Industrial HMI examples: motors, tanks, gauges, trends and annunciators

## Project files

Projects use the `.tksp` JSON format:

```json
{
  "name": "Industrial HMI",
  "width": 1000,
  "height": 600,
  "components": [],
  "tags": {}
}
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Templates

Starter projects are available in `templates/`:

- `basic_gui.tksp`
- `monitoring_dashboard.tksp`
- `industrial_hmi.tksp`

Open them through **File > Open Project**.

## Tutorials

Start with [tutorials/index.md](tutorials/index.md).