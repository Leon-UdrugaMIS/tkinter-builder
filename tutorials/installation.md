# Installation and Setup

This tutorial prepares a workstation, verifies the application and opens the
first project. It covers local installations, virtual environments and
headless test environments.

## Prerequisites

- Python 3.10 or later
- Tkinter included with the selected Python interpreter
- A graphical desktop for normal use
- Git for source checkout updates
- Write permission to the project and log directories

The base designer, runtime, simulator and unit tests do not require third-party
packages.

## 1. Verify Python

Linux/macOS:

```bash
python3 --version
python3 -m tkinter
```

Windows:

```powershell
py --version
py -m tkinter
```

Python must report 3.10 or newer. The Tkinter command should open or exercise a
Tk window. If Tkinter is missing, install it for the exact interpreter that
will launch the application.

## 2. Obtain the source

```bash
git clone https://github.com/Leon-UdrugaMIS/tkinter-builder.git
cd tkinter-builder
```

If the repository is already open in a workspace, skip clone and set the
current directory to the repository root.

## 3. Linux setup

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

Xvfb is suitable for automated UI smoke tests but is not a real operator
desktop.

## 4. macOS setup

Install Python with Tcl/Tk support. Verify:

```bash
python3 --version
python3 -m tkinter
python3 main.py
```

If the window cannot open, verify that the terminal or IDE has desktop window
permissions and that the selected interpreter is the Tk-enabled interpreter.

## 5. Windows setup

Use the standard Python installer and enable the Tcl/Tk component and Python
launcher.

```powershell
py -3.11 --version
py -3.11 -m tkinter
py -3.11 main.py
```

Use `python` if `py` is not configured on the system.

## 6. Virtual environment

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

A virtual environment keeps optional hardware packages isolated from the system
Python installation.

## 7. Optional protocol packages

Serial:

```bash
python -m pip install pyserial
```

Modbus:

```bash
python -m pip install pymodbus
```

HTTP/HTTPS, the local MQTT-style broker and the simulator use standard library
or built-in components.

Optional dependencies should not be installed if the target deployment does not
use their protocol.

## 8. Launch

```bash
python main.py
```

The window should show:

- Top menu and toolbar
- Components palette
- Hierarchy/object explorer
- Design canvas
- Properties inspector
- Events and Bindings panels
- Screen tabs
- Bottom console

## 9. Open a starter project

Use **File > Open Project** and open:

- `templates/basic_gui.tksp`
- `templates/monitoring_dashboard.tksp`
- `templates/industrial_hmi.tksp`
- `examples/alarm_system/project.tksp`
- `examples/multi_station/project.tksp`

Use **Project > Preview** to open a runtime preview.

## 10. Create the first project

1. Choose **File > New Project**.
2. Add a Label.
3. Add a Button.
4. Select the Button on the canvas.
5. Change its name and text in Properties.
6. Assign the Button to a named backend function under Events.
7. Add a tag under the project model.
8. Open Runtime Preview.
9. Save with **Ctrl+S**.

## 11. Save and export

Use **Ctrl+S** for save or **File > Save Project As** for a new path.
Use **File > Export Runtime** for a standalone Python file.

Portable package example:

```python
from core.project import Project
from core.project_packager import package_project

project = Project.load("project.tksp")
package_project(project, "dist/industrial-hmi")
```

Deployment archive example:

```python
from core.project import Project
from core.project_packager import create_deployment_archive

project = Project.load("project.tksp")
create_deployment_archive(project, "dist/industrial-hmi.tar.gz")
```

## 12. Validate source

```bash
python -m compileall -q main.py core designer data alarms runtime backend security automation diagnostics components
python -m unittest discover -s tests -v
```

## 13. Validate project JSON

```bash
python - <<'PY'
import json
from pathlib import Path

projects = list(Path("templates").glob("*.tksp"))
projects += list(Path("examples").glob("**/*.tksp"))

for path in projects:
    json.loads(path.read_text(encoding="utf-8"))
    print("valid", path)
PY
```

## 14. Configure an IDE

VS Code example:

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/.venv/bin/python",
  "python.testing.unittestEnabled": true,
  "python.testing.pytestEnabled": false
}
```

The `python.defaultInterpreterPath` should point to the OS-specific virtual
environment interpreter.

## 15. Headless validation

For Linux CI:

```bash
xvfb-run -a python3 main.py
python3 -m unittest discover -s tests -v
```

Tests do not require a display server. A real Tk smoke test may use Xvfb.

## 16. Security before deployment

- Do not commit passwords or API tokens.
- Store secrets in environment variables or a secret store.
- Enable least-privilege operator roles.
- Require confirmation for dangerous commands.
- Verify output feedback.
- Keep physical emergency stop and safety PLC controls independent.

## 17. Troubleshooting

| Problem | Cause | Resolution |
|---|---|---|
| `No module named tkinter` | Tk package missing | Install OS Tk package for active Python |
| Window does not appear | No display server | Start desktop session or use Xvfb |
| `Unknown tag` | Tag not defined | Define/import tag in project |
| `Read-only tag` | Tag access is not writable | Use read-write permission or authorized system write |
| `Output rejected` | Interlock or permission denied | Check operator, station, mode and interlock |
| Checksum mismatch | Package modified | Regenerate package or restore known backup |
| Serial port unavailable | Missing package or port | Install PySerial and verify device path |
| Modbus unavailable | Missing package or endpoint | Install PyModbus and verify host/port |

## 18. Installation checklist

- [ ] Python 3.10+ is active
- [ ] Tkinter opens
- [ ] Repository source is available
- [ ] Tkinter Studio launches
- [ ] Starter project opens
- [ ] Runtime Preview opens
- [ ] Component selection works
- [ ] Save/reopen works
- [ ] Unit tests pass
- [ ] Optional I/O dependencies are installed only if needed
