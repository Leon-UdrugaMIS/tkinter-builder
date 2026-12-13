"""Validation for Tkinter Studio project models."""

import math
from numbers import Real


def validate_project(project) -> list[str]:
    errors: list[str] = []
    name = getattr(project, "name", "")
    if not isinstance(name, str) or not name.strip():
        errors.append("Project name is required")

    width = getattr(project, "width", None)
    height = getattr(project, "height", None)
    dimensions_valid = all(
        isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value) and value > 0
        for value in (width, height)
    )
    if not dimensions_valid:
        errors.append("Canvas dimensions must be positive")

    components = getattr(project, "components", None)
    if not isinstance(components, list):
        errors.append("Components must be a list")
        return errors

    ids: set[str] = set()
    for index, component in enumerate(components):
        if not isinstance(component, dict):
            errors.append(f"Component {index + 1} must be an object")
            continue

        component_id = component.get("id")
        if not isinstance(component_id, str) or not component_id.strip():
            errors.append("Component is missing an id")
        elif component_id in ids:
            errors.append(f"Duplicate component id: {component_id}")
        else:
            ids.add(component_id)

        label = component.get("name", component_id or f"Component {index + 1}")
        x, y, component_width, component_height = (
            component.get(key, default)
            for key, default in (("x", 0), ("y", 0), ("w", 0), ("h", 0))
        )
        geometry = (x, y, component_width, component_height)
        if not all(
            isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)
            for value in geometry
        ):
            errors.append(f"{label} has invalid geometry")
            continue
        if component_width <= 0 or component_height <= 0:
            errors.append(f"{label} has invalid dimensions")
        elif x < 0 or y < 0 or (
            dimensions_valid
            and (x + component_width > width or y + component_height > height)
        ):
            errors.append(f"{label} is outside the canvas")

    screens = getattr(project, "screens", [])
    if not isinstance(screens, list):
        errors.append("Screens must be a list")
        return errors

    screen_names: set[str] = set()
    for index, screen in enumerate(screens):
        if not isinstance(screen, dict):
            errors.append(f"Screen {index + 1} must be an object")
            continue

        screen_name = screen.get("name")
        if not isinstance(screen_name, str) or not screen_name.strip():
            errors.append(f"Screen {index + 1} is missing a name")
        elif screen_name in screen_names:
            errors.append(f"Duplicate screen name: {screen_name}")
        else:
            screen_names.add(screen_name)

        members = screen.get("components", [])
        if not isinstance(members, list):
            errors.append(f"Screen {screen_name or index + 1} components must be a list")
            continue

        member_ids: set[str] = set()
        for member in members:
            component_id = member.get("id") if isinstance(member, dict) else member
            if not isinstance(component_id, str) or not component_id.strip():
                errors.append(f"Screen {screen_name or index + 1} has an invalid component reference")
            elif component_id not in ids:
                errors.append(
                    f"Screen {screen_name or index + 1} references unknown component: {component_id}"
                )
            elif component_id in member_ids:
                errors.append(
                    f"Screen {screen_name or index + 1} lists component more than once: {component_id}"
                )
            else:
                member_ids.add(component_id)
    return errors
