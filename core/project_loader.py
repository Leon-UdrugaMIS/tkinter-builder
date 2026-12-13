"""Project loading and migration entry point."""

from pathlib import Path
import json

from core.project import Project
from core.project_migrations import migrate_project


def load_project(path: str | Path) -> Project:
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(source)
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid project JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("Invalid project JSON: root value must be an object")
    project = Project()
    project.restore(migrate_project(data))
    return project
