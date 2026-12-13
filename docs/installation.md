# Detailed Installation Guide

## Supported environments

Tkinter Studio is a Python/Tkinter desktop application. A supported installation
requires:

| Requirement | Recommended | Purpose |
|---|---|---|
| Python | 3.10 or newer | Application runtime |
| Tkinter | Bundled or OS package | Desktop UI |
| Operating system | Linux, macOS or Windows | Host runtime |
| Display server | X11, Wayland, macOS or Windows desktop | Tk window |
| Disk | At least 100 MB free | Source, projects, logs and exports |

No third-party package is required for the base designer, runtime services,
simulator, JSON persistence or unit tests.

## 1. Obtain the source

```bash
git clone https://github.com/Leon-UdrugaMIS/tkinter-builder.git
cd tkinter-builder
```

Use an existing checkout if the repository is already present.

## 2. Verify Python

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

The `--version` command must report Python 3.10 or newer. The Tkinter command
must open or test a Tk dialog. If Python is installed but Tkinter is missing,
install Tkinter for that interpreter using the operating-system package manager.

## 3. Linux packages

Ubuntu/Debian:

```bash
sudo apt-get update
sudo apt-get install -y python3 python3-tk git
```

Fedora:

```bash
sudo dnf install python3 python3-tkinter git
```

For a remote Linux workspace without a display server:

```bash
sudo apt-get install -y xvfb
xvfb-run -a python3 main.py
```

Xvfb is only for testing or headless automation. It does not provide a real
operator workstation.

If `python3 main.py` reports that Tkinter needs a graphical display, the
workspace has no active desktop session. Run the application from a local
desktop or remote desktop session for interactive use; use Xvfb only for
automated smoke tests.

## 4. macOS setup

Install Python from the official Python distribution or a package manager.
Ensure the selected interpreter includes Tk support.

```bash
python3 --version
python3 -m tkinter
python3 main.py
```

If Tkinter reports a framework or window-server error, verify that the terminal
or IDE is allowed to open desktop windows and that the active Python build
includes Tcl/Tk.

## 5. Windows setup

Use the standard 64-bit Python installer and enable the Tcl/Tk and
`py launcher` options.

```powershell
py -3.11 --version
py -3.11 -m tkinter
py -3.11 main.py
```

If `py` is unavailable, use `python` or the full path to `python.exe`.

## 6. Optional virtual environment

Although the base application has no required third-party dependencies, a
virtual environment is recommended for optional I/O packages.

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

Do not commit `.venv/`, credential files or runtime logs.

## 7. Optional protocol dependencies

Serial:

```bash
python -m pip install pyserial
```

Modbus TCP/RTU support:

```bash
python -m pip install pymodbus
```

If a dependency is missing, the corresponding optional adapter raises an
explicit error and must not silently send an output.

MQTT-style local pub/sub, HTTP/HTTPS and the simulator use standard library
components and do not require a broker package.

## 8. Create required directories

The repository already includes project areas. At runtime or packaging, create:

```text
projects/
backups/
templates/
plugins/
config/
data/
logs/
exports/
tests/
```

Never store passwords, API tokens or private keys in project JSON or source
control.

## 9. Launch

```bash
python main.py
```

The designer opens with:

- Component palette
- Hierarchy/object explorer
- Design canvas
- Properties inspector
- Event and binding panels
- Screen tabs
- Console and runtime tools

## 10. Open a starter project

Choose **File > Open Project**, then open one of:

- `templates/basic_gui.tksp`
- `templates/monitoring_dashboard.tksp`
- `templates/industrial_hmi.tksp`
- `examples/alarm_system/project.tksp`
- `examples/multi_station/project.tksp`

Open **Project > Preview** or **Runtime > Start Simulation** to inspect the
selected project.

## 11. Save projects

Use **Ctrl+S** or **File > Save Project**. Save As writes a `.tksp` JSON project.
Saving is atomic and the recent-project list is updated.

## 12. Export a runtime

Choose **File > Export Runtime**. The result is a standalone Python file that
contains component layout and basic rendering logic.

For a complete portable package:

```python
from core.project import Project
from core.project_packager import package_project

project = Project.load("project.tksp")
package_project(project, "dist/industrial-hmi")
```

For a compressed deployment:

```python
from core.project import Project
from core.project_packager import create_deployment_archive

project = Project.load("project.tksp")
create_deployment_archive(project, "dist/industrial-hmi.tar.gz")
```

## 13. Validate installation

```bash
python -m compileall -q main.py core designer data alarms runtime backend security automation diagnostics components
python -m unittest discover -s tests -v
```

For project JSON:

```bash
python - <<'PY'
import json
from pathlib import Path

for path in list(Path("templates").glob("*.tksp")) + list(Path("examples").glob("**/*.tksp")):
    json.loads(path.read_text(encoding="utf-8"))
    print("valid", path)
PY
```

## 14. IDE setup

Recommended VS Code settings:

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/.venv/bin/python",
  "python.testing.unittestEnabled": true,
  "python.testing.pytestEnabled": false
}
```

Windows users may need `.venv/Scripts/python.exe` instead.

## 15. First-run checklist

- [ ] Python 3.10 or newer is active
- [ ] Tkinter opens a window
- [ ] Tkinter Studio starts
- [ ] A starter project opens
- [ ] Runtime Preview opens
- [ ] Components can be selected and moved
- [ ] Save and reopen preserve project data
- [ ] Unit tests pass
- [ ] Optional I/O packages are installed only if needed
