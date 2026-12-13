# Complete Release Walkthrough

## 1. Create the project

Open or create a project with:

- One or more screens
- Components
- Tags
- At least one alarm
- Backend function assignments
- A workflow
- Deployment configuration

## 2. Validate

Use **Tools > Validate Project** and fix:

- Missing names
- Duplicate component IDs
- Invalid dimensions
- Missing project names

## 3. Verify runtime

Open Runtime Preview and test:

- Hidden and disabled components
- Gauge and tank values
- Alarm activation
- Operator permissions
- Interlock failure
- Simulator-only output

## 4. Export

Choose **File > Export Runtime** and compile the exported source:

```bash
python3 -m py_compile dist/application.py
```

## 5. Package

```python
from core.project import Project
from core.project_packager import package_project

package_project(Project(), "dist/release")
```

Verify the package contains `checksums.json`, `manifest.json`, `project.tksp`
and `exports/application.py`.

## 6. Stage and validate

```python
from core.deployment import DeploymentManager

manager = DeploymentManager()
print(manager.validate("dist/release"))
print(manager.stage("dist/release", "staging/release"))
```

Any missing file or checksum mismatch must block deployment.

## 7. Rollback

Create a project backup before release:

```python
from core.backup_restore import create_backup

create_backup("project.tksp", "backups")
```

Restore only the backup associated with the deployed project version.
