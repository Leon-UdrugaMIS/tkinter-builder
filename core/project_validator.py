"""Validation for Tkinter Studio project models."""

from typing import Iterable


def validate_project(project) -> list[str]:
    errors: list[str] = []
    if not isinstance(getattr(project, "name", ""), str) or not project.name.strip():
        errors.append("Project name is required")
    if project.width <= 0 or project.height <= 0:
        errors.append("Canvas dimensions must be positive")
    ids: set[str] = set()
    for component in project.components:
        component_id = component.get("id")
        if not component_id:
            errors.append("Component is missing an id")
        elif component_id in ids:
            errors.append(f"Duplicate component id: {component_id}")
        ids.add(component_id)
        if component.get("w", 0) <= 0 or component.get("h", 0) <= 0:
            errors.append(f"{component.get('name', component_id)} has invalid dimensions")
        if component.get("x", 0) < 0 or component.get("y", 0) < 0:
            errors.append(f"{component.get('name', component_id)} is outside the canvas")
    return errors
