# Debugging and Troubleshooting

## Console

The bottom console reports validation, preview and runtime messages.

## Validation

Use **Tools > Validate Project** for:

- Missing or duplicate component IDs
- Invalid component dimensions
- Invalid project dimensions
- Components outside the canvas
- Missing project name

## Validation API

```python
from core.project_loader import load_project
from core.project_verifier import verify_project

project = load_project("project.tksp")
report = verify_project(project)
print(report)
```

## Runtime diagnostics

Open **Tools > Runtime Diagnostics** to inspect:

- Runtime status
- Tag count
- Alarm count
- Component count
- Screen count
- Watchdog status

## Central logging

```python
from core.logging_engine import LoggingEngine

logger = LoggingEngine()
logger.log("INFO", "Simulation started", operator="engineer")
```

Use `INFO`, `WARNING`, `ERROR` and `CRITICAL` for operational conditions.

## Common failures

- `Unknown tag`: define or import the tag.
- `Read-only tag`: use a writable tag or request system access.
- `Output rejected`: check permissions, mode and interlocks.
- `Checksum mismatch`: restore or regenerate the deployment package.
- `Missing export`: package after changing the project.

- Use **Project > Preview** to test component visibility and layout.
- Use **Tools > Validate Project** to check component IDs and dimensions.
- Use the bottom console for validation and runtime messages.
- Save and reopen `.tksp` projects to verify persistence.
- Run tests with `python3 -m unittest discover -s tests -v`.
