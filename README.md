# Tkinter Studio v4.6

Tkinter Studio is a visual GUI and HMI designer built with Python and Tkinter.

## Run

```bash
python3 main.py
```

No third-party Python packages are required.

Headless project commands are available without launching Tkinter:

```bash
python3 studio_cli.py diff projects/baseline.tksp projects/review.tksp
python3 studio_cli.py check templates/industrial_hmi.tksp
python3 studio_cli.py validate templates/industrial_hmi.tksp
python3 studio_cli.py inspect templates/industrial_hmi.tksp
python3 studio_cli.py export templates/industrial_hmi.tksp --output dist/application.py
python3 studio_cli.py package templates/industrial_hmi.tksp --output dist/industrial-hmi
python3 studio_cli.py verify-package dist/industrial-hmi
python3 studio_cli.py archive templates/industrial_hmi.tksp --output dist/industrial-hmi.tar.gz
```

See the [complete guide](tutorials/complete_guide.md#20-export-and-deployment)
for command details and deployment limitations.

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
- Nested, persistent main/subtab screens with active-screen component filtering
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
- HTTP/HTTPS adapter
- In-process MQTT-style pub/sub adapter
- Optional Serial and Modbus TCP adapters
- Connection retry policy
- Responsive layout profiles
- Component event assignment
- Absolute, grid and anchored layout helpers
- Alarm system and multi-station examples
- Component, event, multi-station and test-case tutorials
- Alarm, I/O, output, security and maintenance tutorials
- Advanced component and responsive layout guides
- Alarm and complete release walkthroughs
- Binding and component-state inspector controls
- Account lockout and MFA/recovery codes
- Monitor assignment and display-wall configuration
- Portable deployment archive creation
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

For one continuous tutorial, use the
[comprehensive complete guide](tutorials/complete_guide.md).

The tutorial library includes detailed installation, architecture, project
schema, runtime lifecycle, component, binding, event, backend, I/O, alarm,
workflow, security, station, diagnostics, maintenance, simulation, testing,
deployment and troubleshooting guides.