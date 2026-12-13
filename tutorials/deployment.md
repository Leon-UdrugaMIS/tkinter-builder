# Deployment

## 1. Save and validate

Save the project and use **Tools > Validate Project**.

## 2. Preview

Open Runtime Preview. Test:

- Component visibility
- Disabled and hidden states
- Alarm behavior
- Tag quality handling
- Interlocks and confirmation

## 3. Export

Choose **File > Export Runtime** and run the generated Python file.

## 4. Package

```python
from core.project import Project
from core.project_packager import package_project

project = Project()
package_project(project, "dist/industrial-hmi")
```

The package contains:

- `project.tksp`
- `manifest.json`
- `checksums.json`
- `backend/`
- `logs/`
- `exports/application.py`

## 5. Validate and stage

```python
from core.deployment import DeploymentManager

manager = DeploymentManager()
package = "dist/industrial-hmi"
print(manager.validate(package))
print(manager.stage(package, "staging/industrial-hmi"))
```

## 6. Backup and rollback

```python
from core.backup_restore import create_backup, restore_backup

backup = create_backup("project.tksp", "backups")
restore_backup(backup, "project.tksp")
```

Deployment never executes shell commands from project JSON.
