"""Verify project integrity and export requirements."""

from core.project_validator import validate_project


def verify_project(project) -> dict[str, object]:
    errors = validate_project(project)
    return {
        "valid": not errors,
        "errors": errors,
        "component_count": len(project.components),
        "tag_count": len(project.tags),
        "screen_count": len(getattr(project, "screens", [])),
    }
