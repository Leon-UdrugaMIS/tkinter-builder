# Tkinter Studio v4.6 — Complete Guide

> **Purpose:** this guide takes a new user from a clean workstation to a
> validated, simulated and packaged HMI application. Use the linked tutorial
> modules for deeper reference.

---

## Table of contents

1. [Quick start](#1-quick-start)
2. [Installation](#2-installation)
3. [Application architecture](#3-application-architecture)
4. [Designer workspace](#4-designer-workspace)
5. [Projects and screens](#5-projects-and-screens)
6. [Components](#6-components)
7. [Layout and responsive profiles](#7-layout-and-responsive-profiles)
8. [Tags and the Tag Database](#8-tags-and-the-tag-database)
9. [Bindings](#9-bindings)
10. [Events and backend functions](#10-events-and-backend-functions)
11. [I/O and communication](#11-io-and-communication)
12. [Simulation](#12-simulation)
13. [Alarms and annunciators](#13-alarms-and-annunciators)
14. [Output control](#14-output-control)
15. [Automation and workflows](#15-automation-and-workflows)
16. [State machines](#16-state-machines)
17. [Operators and stations](#17-operators-and-stations)
18. [Diagnostics and maintenance](#18-diagnostics-and-maintenance)
19. [Testing](#19-testing)
20. [Export and deployment](#20-export-and-deployment)
21. [Backup and recovery](#21-backup-and-recovery)
22. [Troubleshooting](#22-troubleshooting)
23. [End-to-end example](#23-end-to-end-example)
24. [Production checklist](#24-production-checklist)

---

## 1. Quick start

### Requirements

- Python 3.10 or newer
- Tkinter/Tcl support
- A graphical desktop for normal use
- Optional protocol dependencies only for real hardware

### Run from source

```bash
cd /workspaces/tkinter-builder
python3 main.py
```

### Run tests

```bash
python3 -m unittest discover -s tests -v
```

### Open a starter project

Use **File > Open Project** and open:

| Project | Purpose |
|---|---|
| `templates/basic_gui.tksp` | Basic GUI controls |
| `templates/monitoring_dashboard.tksp` | Gauge and trend dashboard |
| `templates/industrial_hmi.tksp` | Motor, tank, gauge and alarm HMI |
| `examples/alarm_system/project.tksp` | Alarm lifecycle demonstration |
| `examples/multi_station/project.tksp` | Multiple-screen station example |

---

## 2. Installation

Full platform instructions are available in:

- [Detailed installation guide](../docs/installation.md)
- [Tutorial installation guide](installation.md)

### Linux

Ubuntu/Debian:

```bash
sudo apt-get update
sudo apt-get install -y python3 python3-tk git
python3 --version
python3 -m tkinter
```

Fedora:

```bash
sudo dnf install python3 python3-tkinter git
```

For a remote Linux workspace:

```bash
sudo apt-get install -y xvfb
xvfb-run -a python3 main.py
```

### macOS

```bash
python3 --version
python3 -m tkinter
python3 main.py
```

### Windows

```powershell
py -3.11 --version
py -3.11 -m tkinter
py -3.11 main.py
```

### Virtual environment

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python main.py
```

Windows:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python main.py
```

### Optional hardware packages

```bash
python -m pip install pyserial
python -m pip install pymodbus
```

Install only the protocols required for the deployment.

### Source validation

```bash
python -m compileall -q \
  main.py core designer data alarms runtime backend security \
  automation diagnostics components

python -m unittest discover -s tests -v
```

### Installation verification checklist

- [ ] Python 3.10 or newer is active
- [ ] `python -m tkinter` succeeds
- [ ] Tkinter Studio opens
- [ ] A starter project opens
- [ ] Runtime Preview opens
- [ ] A component can be selected
- [ ] Save and reopen preserve values
- [ ] Unit tests pass
- [ ] Optional I/O dependencies are installed only if needed

---

## 3. Application architecture

```text
+---------------- Designer ----------------+
| Palette | Canvas | Hierarchy | Inspector |
+-------------------+----------------------+
                    |
                    v
              Project Model (.tksp)
                    |
                    v
+---------------- Runtime Engine -----------+
| Tags | I/O | Alarms | Output | Workflow |
| Security | Stations | Diagnostics       |
+-------------------+----------------------+
                    |
       +------------+------------+
       v                         v
  Backend/API              Protocol Adapters
```

### Core separation

| Layer | Responsibility |
|---|---|
| Designer | Visual editing and project creation |
| Project model | Persistent interface and runtime configuration |
| Runtime engine | Coordinates all runtime subsystems |
| Tag Database | Authoritative named data values |
| I/O engine | Reads and writes external systems |
| Alarm engine | Owns alarm lifecycle |
| Output engine | Authorizes and verifies equipment commands |
| Backend | Named application functions and services |
| Deployment | Packages, validates and stages applications |

The designer must not execute arbitrary backend source or send raw hardware
messages.

---

## 4. Designer workspace

### Main areas

| Area | Function |
|---|---|
| Menu bar | File, Edit, View, Project, Runtime, Tools and Help |
| Toolbar | Save, undo, redo, preview, export and run |
| Component palette | Search and add components |
| Canvas | Place and inspect components |
| Object explorer | View application hierarchy |
| Properties inspector | Edit component values |
| Events panel | Assign backend functions |
| Bindings panel | Connect tags to properties |
| Bottom panel | Console, validation and logs |
| Screen tabs | Switch or add screens |

### Keyboard shortcuts

| Action | Shortcut |
|---|---|
| Save | Ctrl+S |
| Undo | Ctrl+Z |
| Redo | Ctrl+Y |
| Copy | Ctrl+C |
| Paste | Ctrl+V |
| Delete | Delete |

### Designer workflow

1. Create or open a project.
2. Add components.
3. Select objects on the canvas or in hierarchy.
4. Edit dimensions and appearance.
5. Add data bindings.
6. Assign events.
7. Configure alarms and tags.
8. Save.
9. Preview.
10. Export or package.

---

## 5. Projects and screens

### Project data

A `.tksp` project stores:

- Name and dimensions
- Components
- Screens
- Tags
- Bindings
- Events
- Alarms
- Workflows
- Layout profiles
- Schema version

### Minimal project

```json
{
  "name": "Example",
  "width": 1000,
  "height": 600,
  "schema_version": 2,
  "components": [],
  "screens": [],
  "tags": {},
  "bindings": [],
  "events": [],
  "alarms": [],
  "workflows": []
}
```

### Save, load and validate

```python
from core.project import Project
from core.project_loader import load_project
from core.project_verifier import verify_project

project = Project()
project.save("project.tksp")

loaded = load_project("project.tksp")
print(verify_project(loaded))
```

### Multiple screens

```python
main = project.screens[0]
alarms = project.add_screen("Alarm Screen", parent_id=main["screen_id"])
project.add_screen("Alarm Details", parent_id=alarms["screen_id"])
project.add_screen("Settings Screen")
```

The first row contains main tabs. Select a main tab to show its subtabs below;
select a subtab to reveal another row for its children. Each row has an add
button for that level. Switching main tabs remembers the selected subtab path.
Clicking the currently active main tab again returns to that main screen without
forgetting its nested selection; selecting the main tab later restores that path.
Screen IDs and parent IDs persist in the project, so nested navigation is
restored when the file is reopened.

Removing a screen is only allowed while at least one screen remains; removing
a parent also removes its descendants. Each screen stores the IDs of its
member components. A component belongs only to screens that list it. Runtime
exports preserve screen membership and nested navigation. Legacy projects
that stored whole component records in a screen are resolved by ID to current
project components.

This screen navigation is a presentation feature, not multi-monitor
distribution. It does not configure station-specific permissions, synchronize
state between windows, or implement a display wall.

Runtime Preview and exported applications accept input for common controls:
buttons show a pressed state; checkboxes toggle; comboboxes cycle through their
configured values (or sample options); entries prompt for text; sliders respond
to clicks and dragging; and listboxes select rows. Motor, pump, indicator,
sensor, valve, conveyor, and annunciator previews toggle their displayed state;
clicking a tank adjusts its displayed level. These preview changes are local to
the running window and are not saved back to the project. Assigned backend
function names are not executed by the generated runtime.

---

## 6. Components

### Component categories

| Category | Examples |
|---|---|
| Standard | Label, Button, Entry, Checkbox, Combobox |
| Containers | Frame, Panel, Notebook |
| Data | Table, Listbox, Cartesian Graph, Line Graph |
| Indicators | Light indicator, RGB indicator, gauge |
| Alarm | Annunciator, alarm table |
| Industrial | Motor, pump, valve, tank, pipe, sensor |

### Component properties

```text
Name
Text
X
Y
Width
Height
Text color
Background
Border
```

### Independent state properties

| Property | Meaning |
|---|---|
| `enabled` | Interaction permitted |
| `visible` | Component displayed |
| `clickable` | Accepts clicks |
| `focusable` | Accepts keyboard focus |
| `locked` | Cannot be moved in designer |
| `read_only` | Value cannot be changed |
| `double_clickable` | Accepts double clicks |

Designer locking is not runtime authorization.

### Component JSON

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

Detailed guidance:

- [Component configuration](component_configuration.md)
- [Advanced components](advanced_components.md)

---

## 7. Layout and responsive profiles

### Supported layout modes

- Absolute positioning
- Grid
- Flex
- Anchors
- Docking
- Nested containers
- Percentage-style sizing
- Minimum dimensions
- Aspect-ratio constraints

### Responsive profiles

| Profile | Size |
|---|---|
| Compact | 800 x 600 |
| Tablet | 1024 x 768 |
| Desktop | 1440 x 900 |
| Large | 1920 x 1080 |

### Layout calculations

```python
from designer.layout_engine import LayoutConfig, resolve_position, grid_layout

config = LayoutConfig(
    mode="grid",
    columns=4,
    gap=8,
    anchors={"left": True, "top": True},
)

print(config.validate())
print(resolve_position(10, 10, 100, 80, 800, 600, config))
print(grid_layout(8, 800, 600, columns=4, gap=8))
```

Absolute pixel positions should be converted to structured layout constraints
when building responsive screens.

---

## 8. Tags and the Tag Database

### Tag fields

| Field | Example |
|---|---|
| Tag ID | `plant.line1.motor1.temperature` |
| Display name | Motor Temperature |
| Data type | float |
| Unit | °C |
| Minimum | 0 |
| Maximum | 120 |
| Access | READ_WRITE |
| Source | manual |
| Quality | GOOD |
| Timestamp | Current Unix time |

### Define and use tags

```python
from data.tag_database import Tag, TagDatabase

tags = TagDatabase()
tags.define(Tag(
    "plant.line1.motor1.temperature",
    display_name="Motor Temperature",
    data_type="float",
    unit="°C",
    minimum=0,
    maximum=120,
    value=73,
))

print(tags.read("plant.line1.motor1.temperature"))
tags.write("plant.line1.motor1.temperature", 75)
```

### Quality states

| State | Meaning |
|---|---|
| GOOD | Valid current value |
| UNCERTAIN | Value exists but reliability is uncertain |
| BAD | Value is invalid |
| STALE | Value is too old |
| DISCONNECTED | Source is unavailable |

BAD, STALE and DISCONNECTED values must not silently appear as valid live values.

### Search and archive

```python
print(tags.search("motor"))
tags.archive("plant.line1.motor1.temperature")
print(tags.search("motor", include_archived=True))
```

### Tag import/export

```python
from data.tag_export import export_tags, import_tags

export_tags(tags, "tags.json")

target = TagDatabase()
import_tags(target, "tags.json")
```

Complete tutorial:

- [Variables and the Tag Database](variables_and_tags.md)

---

## 9. Bindings

A binding connects a component property to a Tag Database value.

### Binding fields

| Field | Purpose |
|---|---|
| Component ID | Component receiving the value |
| Property | Component property to update |
| Tag ID | Source tag |
| Read-only | Two-way writes disabled |
| Conversion | Optional expression |
| Formatting | Display formatting |
| Limits | Valid range |
| Quality mapping | Visual state for quality |
| Update rate | Refresh interval |
| Deadband | Minimum change required |

### Example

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

### Binding engine

```python
from data.data_binding import Binding, DataBindingEngine
from data.tag_database import Tag, TagDatabase

tags = TagDatabase()
tags.define(Tag("plant.line1.motor1.temperature", value=73))

bindings = DataBindingEngine(tags)
bindings.add_binding(Binding(
    "temperature-binding",
    "temperature-gauge",
    "value",
    "plant.line1.motor1.temperature",
))
print(bindings.update())
```

Write a two-way binding only when the operator is permitted and the tag access
is read/write.

---

## 10. Events and backend functions

### Supported event categories

- Click
- Double click
- Change
- Submit
- Focus
- Blur
- Enter
- Leave
- Right click
- Keyboard shortcut
- Long press
- Timer
- Variable changed
- Tag changed
- Alarm activated/resolved
- Output completed
- Connection lost/restored
- Screen opened/closed
- Operator login/logout
- Custom

### Register a backend function

```python
from backend.function_registry import FunctionRegistry

registry = FunctionRegistry()

def start_motor(speed: float) -> str:
    if speed < 0 or speed > 3000:
        raise ValueError("Speed outside allowed range")
    return f"Starting motor at {speed} RPM"

registry.register("start_motor", start_motor)
print(registry.call("start_motor", 1200))
```

### Assign an event

In the designer:

1. Select a component.
2. Open **Events**.
3. Select `Click`.
4. Enter `start_motor`.
5. Save the project.

Stored assignment:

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

Event handlers must be registered Python functions. Project JSON must not
execute arbitrary source code.

Detailed tutorial:

- [Event handling](event_handling.md)

---

## 11. I/O and communication

### Built-in and optional transports

| Transport | Status |
|---|---|
| Simulator | Built in |
| Local MQTT-style pub/sub | Built in |
| HTTP/HTTPS | Built in |
| Serial | Optional PySerial |
| Modbus TCP | Optional PyModbus |

### Connection manager

```python
from core.connection_manager import ConnectionManager
from core.protocol_adapter import ConnectionInfo
from core.simulator_adapter import SimulatorAdapter

connections = ConnectionManager(retry_attempts=3)
adapter = SimulatorAdapter(
    ConnectionInfo("PLC-Simulation", "Simulator"),
    kind="sine",
    minimum=20,
    maximum=90,
)
connections.register(adapter)

connections.connect("PLC-Simulation")
print(connections.read("PLC-Simulation", "motor-temperature"))
print(connections.write("PLC-Simulation", "setpoint", 75))
```

### HTTP/HTTPS

```python
from core.http_adapter import HttpAdapter
from core.protocol_adapter import ConnectionInfo

http = HttpAdapter(
    ConnectionInfo("API", "HTTP", "http://127.0.0.1:8080"),
    timeout=5,
)
http.connect()
print(http.read("api/temperature"))
print(http.write("api/setpoint", {"value": 75}))
```

### Local MQTT-style broker

```python
from core.mqtt_adapter import LocalMqttBroker, MqttAdapter
from core.protocol_adapter import ConnectionInfo

broker = LocalMqttBroker()
mqtt = MqttAdapter(ConnectionInfo("MQTT-Local", "MQTT"), broker)
received = []

mqtt.connect()
mqtt.subscribe("plant/status", lambda topic, value: received.append(value))
mqtt.write("plant/status", "running")
print(received)
```

Never store credentials in ordinary project JSON. Use environment variables or
a secret store.

Detailed tutorial:

- [I/O and Hardware](io_connections.md)

---

## 12. Simulation

### Simulator signal types

- Constant
- Random
- Sine
- Ramp
- Triangle
- Square
- Boolean

### Tag simulation

```python
from core.application import Application
from core.project import Project

application = Application()
errors = application.start(Project())

if not errors:
    print(application.runtime.update_simulation())

application.stop()
```

### Fault injection

```python
runtime = application.runtime
runtime.tags.set_quality("TT100.Value", "BAD")
runtime.tags.set_quality("TT100.Value", "STALE")
runtime.tags.set_quality("TT100.Value", "DISCONNECTED")
```

Simulation must:

- Use separate simulated transports
- Never send real commands
- Support stale, invalid and delayed values
- Support output feedback
- Produce test reports

Detailed tutorial:

- [Simulation](simulation.md)

---

## 13. Alarms and annunciators

### Alarm lifecycle

```text
NORMAL
  | condition true
  v
ACTIVE_UNACKNOWLEDGED
  | acknowledge
  v
ACTIVE_ACKNOWLEDGED
  | condition false
  v
RETURNED_TO_NORMAL
  | reset
  v
NORMAL
```

### Alarm engine example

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
alarms.acknowledge("temp-high", "operator")
alarms.evaluate("temp-high", False)
alarms.reset("temp-high", "operator")
```

### Annunciator commands

| Command | Result |
|---|---|
| Silence | Stops sound, visual behavior remains |
| Acknowledge | Stops sound/blink and leaves steady indication |
| Reset | Resets only when reset conditions permit |
| Master silence | Silences active alarms |
| Master acknowledge | Acknowledges active alarms |
| Master reset | Resets eligible alarms |

Detailed tutorials:

- [Alarm configuration](alarm_configuration.md)
- [Alarm example walkthrough](alarm_example_walkthrough.md)

---

## 14. Output control

Components must not directly publish arbitrary output messages.

### Command lifecycle

```text
CREATED
-> VALIDATING
-> WAITING_CONFIRMATION
-> QUEUED
-> SENDING
-> SENT
-> ACKNOWLEDGED
-> VERIFYING
-> VERIFIED
```

Failure states include `REJECTED`, `CANCELLED`, `FAILED` and `TIMED_OUT`.

### Configure a command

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

### Fail-safe rules

The command is rejected if:

- Operator is not authenticated
- Operator lacks permission
- Station lacks permission
- Mode is denied
- Command is not configured
- Interlock is false
- Interlock is stale, bad or missing
- Confirmation is missing
- Transport is unavailable
- Emergency inhibit is active

An emergency software inhibit is not a physical safety function.

Detailed tutorial:

- [Output control](output_control.md)

---

## 15. Automation and workflows

### Workflow example

```python
from automation.workflow_engine import Workflow, WorkflowEngine

workflows = WorkflowEngine()
workflows.register_action("log-ready", lambda: "ready")
workflows.add_workflow(Workflow(
    "startup",
    "Startup",
    nodes=[
        {"type": "Start"},
        {"type": "If", "condition": True, "action": "log-ready"},
        {"type": "End"},
    ],
))

print(workflows.start("startup"))
```

### Workflow node types

- Start
- End
- If
- Compare
- AND
- OR
- NOT
- Set variable
- Set tag
- Delay
- Loop
- Timer
- Call function
- Activate alarm
- Resolve alarm
- Execute output
- Emit event
- State machine
- Parallel
- Log

Every execute-output node must use `OutputEngine`.

Detailed guides:

- [Automation](automation.md)
- [Advanced workflows and state machines](advanced_workflows.md)

---

## 16. State machines

```python
from automation.state_machine import StateMachine

motor = StateMachine("IDLE")
motor.add_transition("IDLE", "START", "STARTING", lambda: True)
motor.add_transition("STARTING", "RUNNING_FEEDBACK", "RUNNING", lambda: True)
motor.add_transition("RUNNING", "STOP", "STOPPING", lambda: True)
motor.add_transition("STOPPING", "STOPPED_FEEDBACK", "IDLE", lambda: True)

print(motor.send("START"))
print(motor.send("RUNNING_FEEDBACK"))
motor.reset()
```

State machines support:

- State definitions
- Guards
- Timers
- Entry and exit actions
- Fault states
- State history
- Manual simulation

State machines must not bypass output permissions or interlocks.

---

## 17. Operators and stations

### Authentication

```python
from security.authentication_engine import AuthenticationEngine

auth = AuthenticationEngine(
    session_timeout=1800,
    max_failed_attempts=5,
    lockout_seconds=300,
)
auth.add_operator("engineer", "change-me", {"engineer", "operator"})
session = auth.authenticate("engineer", "change-me")
print(auth.permissions(session))
```

Passwords use PBKDF2-HMAC-SHA256 with a random salt.

### MFA and recovery codes

```python
auth.configure_mfa(
    "engineer",
    secret="123456",
    recovery_codes={"recovery-one"},
)
print(auth.verify_mfa("engineer", "123456"))
```

Recovery codes should be one-time use.

### Stations

```python
from runtime.station_manager import Station, StationManager

stations = StationManager()
stations.add_station(Station(
    "main-console",
    "Main Operator",
    monitor=0,
    kiosk=True,
    permissions={"view", "control", "acknowledge"},
))
session = stations.login("main-console", "engineer", {"view", "control"})
print(stations.has_permission(session, "control"))
```

Detailed guide:

- [Operators and stations](operators_and_stations.md)

---

## 18. Diagnostics and maintenance

### Performance

```python
from diagnostics.performance_monitor import PerformanceMonitor

monitor = PerformanceMonitor()
print(monitor.sample(component_count=18, tag_count=12))
```

Track CPU, memory, update rate, queue size, connection health and component
count.

### Event journal

```python
from diagnostics.event_journal import EventJournal

journal = EventJournal("logs/events.jsonl")
journal.record("runtime", "startup", project="Industrial HMI")
journal.record("alarm", "activated", alarm_id="temp-high")
print(journal.query("alarm"))
```

### Maintenance

```python
from diagnostics.maintenance import MaintenanceManager, MaintenancePlan

maintenance = MaintenanceManager()
plan = MaintenancePlan("motor-1", "Inspect bearings", interval_hours=100)
plan.update_hours(100)
maintenance.add_plan(plan)

order = maintenance.create_work_order(
    "wo-1",
    "motor-1",
    "Inspect motor bearings",
)
maintenance.complete_work_order("wo-1")
```

Detailed guide:

- [Performance and diagnostics](performance_diagnostics.md)
- [Diagnostics and maintenance](maintenance.md)

---

## 19. Testing

### Test engine

```python
from core.test_engine import TestEngine, TestCase

engine = TestEngine()
engine.add_case(TestCase(
    "motor-temperature",
    "Motor overtemperature",
    action=lambda: 95,
    expected=95,
))
report = engine.run()

print(report.passed, report.failed)
for result in report.results:
    print(result)
```

### Example test case

```text
Test: Motor overtemperature

Given:
  Motor temperature = 30 C
  Motor state = RUNNING

When:
  Motor temperature becomes 95 C

Expected:
  Overtemperature alarm activates
  Annunciator begins blinking
  Alarm appears in dashboard
  Motor start is inhibited
```

Run repository tests:

```bash
python -m unittest discover -s tests -v
```

Detailed guide:

- [Test cases](testing.md)

---

## 20. Export and deployment

### Headless command-line workflow

The CLI validates and packages projects without starting the graphical
designer. It is suitable for local scripts and CI checks:

```bash
python3 studio_cli.py diff projects/baseline.tksp projects/review.tksp
python3 studio_cli.py diff projects/baseline.tksp projects/review.tksp --json
python3 studio_cli.py check templates/industrial_hmi.tksp
python3 studio_cli.py check templates/industrial_hmi.tksp --json
python3 studio_cli.py validate templates/industrial_hmi.tksp
python3 studio_cli.py validate templates/industrial_hmi.tksp --json
python3 studio_cli.py inspect templates/industrial_hmi.tksp
```

`diff` compares migrated project snapshots. Its default output lists changed
paths; `--json` includes the before/after values. It exits `0` when the
projects match, `1` when changes are present, and `2` if a project cannot be
loaded, making it suitable for CI comparisons.

`check` runs project validation and compiles the generated runtime source in
memory. It writes no build files and does not launch Tkinter; it checks Python
syntax only, not runtime rendering or hardware behavior. It exits `0` when
both checks pass, `1` when validation or syntax checking fails, and `2` if the
project cannot be loaded.

`validate` exits with status `0` for a valid project, `1` when project
validation finds errors, and `2` when the project cannot be loaded. JSON mode
prints the validation report to standard output. The current validator checks
project name, canvas size, component IDs and geometry, screen names and screen
component references, binding structure and component references, alarm
priorities and IDs, workflow and event record structure, and tag IDs. Passing
it does not certify binding behavior, workflow logic, hardware communications
or safety.

Export or package a project:

```bash
python3 studio_cli.py export templates/industrial_hmi.tksp \
  --output dist/application.py
python3 studio_cli.py package templates/industrial_hmi.tksp \
  --output dist/industrial-hmi
python3 studio_cli.py verify-package dist/industrial-hmi
python3 studio_cli.py archive templates/industrial_hmi.tksp \
  --output dist/industrial-hmi.tar.gz
```

The deployment archive is a portable `.tar.gz`; it is not an OS-specific
installer or a self-contained executable. The generated runtime still requires
Python and Tkinter on its target machine. Always run `verify-package` after
building a package, and test the exported application on the intended
platform.

### Export runtime

Choose **File > Export Runtime** or use:

```python
from core.project import Project
from core.runtime_exporter import export_runtime

project = Project.load("project.tksp")
export_runtime(project, "dist/application.py")
```

### Package deployment

```python
from core.project_packager import package_project

package_project(project, "dist/industrial-hmi")
```

The package should contain:

```text
project.tksp
manifest.json
checksums.json
backend/
logs/
exports/application.py
```

### Create archive

```python
from core.project_packager import create_deployment_archive

create_deployment_archive(project, "dist/industrial-hmi.tar.gz")
```

Archive creation uses a temporary staging directory next to the destination.
It replaces an existing archive only after the new archive is complete, and
does not remove similarly named directories or files.

### Validate package

```python
from core.deployment import DeploymentManager

manager = DeploymentManager()
errors = manager.validate("dist/industrial-hmi")

if errors:
    print(errors)
else:
    print(manager.stage("dist/industrial-hmi", "staging/industrial-hmi"))
```

A checksum mismatch or missing export must block deployment.

Package verification rejects unsafe manifest paths, symlinked package files,
invalid SHA-256 values and payload files omitted from the checksum list.
Checksums detect file changes relative to the included manifest; because the
manifest is not digitally signed, they do not prove who produced the package
or prevent a malicious party from replacing both files and checksums.

Staging requires source and destination directories to be separate. It builds
the replacement beside the destination and only swaps it into place after
copying succeeds, preserving any existing stage if preparation fails.

---

## 21. Backup and recovery

### Create backup

```python
from core.backup_restore import create_backup

backup = create_backup("project.tksp", "backups")
print(backup)
```

### Restore backup

```python
from core.backup_restore import restore_backup

restore_backup("backups/project-20261213-160000.tksp", "project.tksp")
```

Before deploying:

- Create a project backup
- Package the project
- Generate checksum manifest
- Validate package
- Stage package
- Verify health
- Retain rollback backup

---

## 22. Troubleshooting

For the full reference, use [Troubleshooting](troubleshooting.md).

### Quick symptoms

| Problem | Check |
|---|---|
| Tk window missing | Python/Tk and display server |
| Project will not load | JSON and required fields |
| Unknown tag | Tag ID and archive state |
| BAD/ST​​ALE value | Source timestamp and quality |
| Output rejected | Permission, mode and interlocks |
| Alarm missing | Source condition and alarm enabled state |
| HTTP failure | URL, timeout, certificate and status |
| Serial failure | Port, baud rate and PySerial |
| Modbus failure | Host, unit ID and register address |
| Checksum mismatch | Restore or regenerate package |
| Watchdog timeout | Heartbeat and UI/update loop |

### Error evidence

Collect:

- Validation report
- Project export
- Manifest
- Checksums
- Structured logs
- Alarm journal
- Event journal
- Security audit
- Performance sample

---

## 23. End-to-end example

The end-to-end process for an industrial temperature screen:

1. Create the project.
2. Add a Temperature Gauge.
3. Add a Motor symbol.
4. Add an alarm annunciator.
5. Define `plant.line1.motor1.temperature`.
6. Bind the Gauge `value` property.
7. Configure the alarm source and priority.
8. Define `motor-start`.
9. Require operator permission.
10. Require the `motor.ready` interlock.
11. Add confirmation for the output.
12. Assign the output command to a workflow.
13. Add a START button event.
14. Run the simulator.
15. Inject 95 C temperature.
16. Confirm the alarm activates.
17. Confirm output is rejected or inhibited.
18. Acknowledge and reset the alarm.
19. Run tests.
20. Package and validate.

### Expected alarm test

```text
Temperature = 30 C
Motor state = RUNNING

Temperature becomes 95 C

Expected:
- Overtemperature alarm activates
- Annunciator blinks
- Alarm appears in dashboard
- Motor output is inhibited
- Interlock remains fail closed
```

Open:

- [Alarm example walkthrough](alarm_example_walkthrough.md)
- [Complete release walkthrough](release_walkthrough.md)

---

## 24. Production checklist

### Design

- [ ] Project name and dimensions are valid
- [ ] Component IDs are unique
- [ ] Components fit supported screens
- [ ] Hidden and disabled states are configured
- [ ] Responsive profiles are tested
- [ ] Event assignments are registered functions

### Data

- [ ] Tags use full hierarchical IDs
- [ ] Units and ranges are configured
- [ ] Quality states are handled
- [ ] Read-only bindings cannot write
- [ ] Deadbands are configured where needed

### Communication

- [ ] Credentials use environment variables or secret store
- [ ] Connection state is monitored
- [ ] Reconnect behavior is tested
- [ ] Stale values are visible
- [ ] Simulation cannot send real commands

### Alarms

- [ ] Alarm priorities are valid
- [ ] Lifecycle is tested
- [ ] Annunciator state matches engine state
- [ ] Silence and acknowledgement are separate
- [ ] History and audit records are retained

### Output

- [ ] Operator permission is required
- [ ] Station permission is required
- [ ] Confirmation is required where dangerous
- [ ] Interlocks fail closed
- [ ] Feedback verification is configured
- [ ] Emergency inhibit is tested
- [ ] Physical safety systems remain independent

### Security

- [ ] Passwords are hashed
- [ ] Lockout is configured
- [ ] MFA/recovery is considered
- [ ] Roles follow least privilege
- [ ] Session expiration is enabled
- [ ] Audit logs are enabled

### Deployment

- [ ] Project is validated
- [ ] Runtime preview passes
- [ ] Tests pass
- [ ] Export compiles
- [ ] Package checksum is generated
- [ ] Package is staged
- [ ] Health verification passes
- [ ] Backup and rollback are ready

---

## Deep-dive tutorial index

Continue with:

1. [Installation](installation.md)
2. [Designer fundamentals](designer_basics.md)
3. [Component configuration](component_configuration.md)
4. [Tag Database](variables_and_tags.md)
5. [I/O and hardware](io_connections.md)
6. [Alarm configuration](alarm_configuration.md)
7. [Output control](output_control.md)
8. [Backend programming](backend_development.md)
9. [Event handling](event_handling.md)
10. [Automation](automation.md)
11. [Operators and stations](operators_and_stations.md)
12. [Diagnostics and maintenance](maintenance.md)
13. [Simulation](simulation.md)
14. [Testing](testing.md)
15. [Deployment](deployment.md)
16. [Troubleshooting](troubleshooting.md)
