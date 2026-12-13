"""Atomic project saving entry point."""

from pathlib import Path
from core.project import Project


def save_project(project: Project, path: str | Path) -> Path:
    output = Path(path)
    project.save(output)
    return output
