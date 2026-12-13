"""Verify project integrity and export requirements."""

from core.project_validator import validate_project


def _count_items(value: object) -> int:
    return len(value) if isinstance(value, (list, dict)) else 0


def verify_project(project) -> dict[str, object]:
    errors = validate_project(project)
    return {
        "valid": not errors,
        "errors": errors,
        "component_count": _count_items(getattr(project, "components", None)),
        "tag_count": _count_items(getattr(project, "tags", None)),
        "screen_count": _count_items(getattr(project, "screens", None)),
    }
