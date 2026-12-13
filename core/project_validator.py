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

    tags = getattr(project, "tags", {})
    if not isinstance(tags, dict):
        errors.append("Tags must be an object")
        tags = {}
    for tag_id in tags:
        if not isinstance(tag_id, str) or not tag_id.strip():
            errors.append("Tag IDs must be non-empty strings")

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

    screen_ids: set[str] = set()
    screens_by_id: dict[str, dict] = {}
    for index, screen in enumerate(screens):
        if not isinstance(screen, dict):
            errors.append(f"Screen {index + 1} must be an object")
            continue

        screen_name = screen.get("name")
        if not isinstance(screen_name, str) or not screen_name.strip():
            errors.append(f"Screen {index + 1} is missing a name")

        screen_id = screen.get("screen_id")
        if not isinstance(screen_id, str) or not screen_id.strip():
            errors.append(f"Screen {screen_name or index + 1} is missing a screen ID")
        elif screen_id in screen_ids:
            errors.append(f"Duplicate screen ID: {screen_id}")
        else:
            screen_ids.add(screen_id)
            screens_by_id[screen_id] = screen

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

    for screen_id, screen in screens_by_id.items():
        parent_id = screen.get("parent_id")
        screen_name = screen.get("name", screen_id)
        if parent_id is None:
            continue
        if not isinstance(parent_id, str) or not parent_id.strip():
            errors.append(f"Screen {screen_name} has an invalid parent ID")
        elif parent_id not in screens_by_id:
            errors.append(f"Screen {screen_name} references an unknown parent screen")
        elif parent_id == screen_id:
            errors.append(f"Screen {screen_name} cannot be its own parent")

    reported_cycles: set[frozenset[str]] = set()
    for start_id in screens_by_id:
        trail: list[str] = []
        positions: dict[str, int] = {}
        current_id = start_id
        while current_id in screens_by_id:
            if current_id in positions:
                cycle = frozenset(trail[positions[current_id]:])
                if cycle not in reported_cycles:
                    errors.append("Screen hierarchy contains a cycle")
                    reported_cycles.add(cycle)
                break
            positions[current_id] = len(trail)
            trail.append(current_id)
            parent_id = screens_by_id[current_id].get("parent_id")
            if not isinstance(parent_id, str):
                break
            current_id = parent_id

    bindings = getattr(project, "bindings", [])
    if not isinstance(bindings, list):
        errors.append("Bindings must be a list")
    else:
        bound_properties: set[tuple[str, str]] = set()
        for index, binding in enumerate(bindings):
            if not isinstance(binding, dict):
                errors.append(f"Binding {index + 1} must be an object")
                continue
            component_id = binding.get("component_id")
            property_name = binding.get("property_name")
            tag_id = binding.get("tag_id")
            label = f"Binding {index + 1}"
            if not isinstance(component_id, str) or component_id not in ids:
                errors.append(f"{label} references an unknown component")
            if not isinstance(property_name, str) or not property_name.strip():
                errors.append(f"{label} is missing a property name")
            if not isinstance(tag_id, str) or not tag_id.strip():
                errors.append(f"{label} is missing a tag ID")
            if isinstance(component_id, str) and isinstance(property_name, str):
                key = (component_id, property_name)
                if key in bound_properties:
                    errors.append(
                        f"Duplicate binding for component {component_id} property {property_name}"
                    )
                bound_properties.add(key)
            if "read_only" in binding and not isinstance(binding["read_only"], bool):
                errors.append(f"{label} read_only must be a boolean")
            for field_name, minimum, inclusive in (
                ("update_rate", 0, False),
                ("deadband", 0, True),
            ):
                if field_name not in binding:
                    continue
                value = binding[field_name]
                valid_number = (
                    isinstance(value, Real)
                    and not isinstance(value, bool)
                    and math.isfinite(value)
                    and (value >= minimum if inclusive else value > minimum)
                )
                if not valid_number:
                    requirement = "non-negative" if inclusive else "positive"
                    errors.append(f"{label} {field_name} must be a finite {requirement} number")

    alarms = getattr(project, "alarms", [])
    if not isinstance(alarms, list):
        errors.append("Alarms must be a list")
    else:
        alarm_ids: set[str] = set()
        for index, alarm in enumerate(alarms):
            if not isinstance(alarm, dict):
                errors.append(f"Alarm {index + 1} must be an object")
                continue
            alarm_id = alarm.get("alarm_id")
            if not isinstance(alarm_id, str) or not alarm_id.strip():
                errors.append(f"Alarm {index + 1} is missing an ID")
            elif alarm_id in alarm_ids:
                errors.append(f"Duplicate alarm ID: {alarm_id}")
            else:
                alarm_ids.add(alarm_id)
            for field_name in ("name", "message", "source_tag"):
                value = alarm.get(field_name)
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"Alarm {alarm_id or index + 1} is missing {field_name}")
            priority = alarm.get("priority", 3)
            if not isinstance(priority, int) or isinstance(priority, bool) or priority not in range(1, 5):
                errors.append(f"Alarm {alarm_id or index + 1} priority must be an integer from 1 to 4")
            if "enabled" in alarm and not isinstance(alarm["enabled"], bool):
                errors.append(f"Alarm {alarm_id or index + 1} enabled must be a boolean")

    workflows = getattr(project, "workflows", [])
    if not isinstance(workflows, list):
        errors.append("Workflows must be a list")
    else:
        workflow_ids: set[str] = set()
        for index, workflow in enumerate(workflows):
            if not isinstance(workflow, dict):
                errors.append(f"Workflow {index + 1} must be an object")
                continue
            workflow_id = workflow.get("workflow_id")
            if not isinstance(workflow_id, str) or not workflow_id.strip():
                errors.append(f"Workflow {index + 1} is missing an ID")
            elif workflow_id in workflow_ids:
                errors.append(f"Duplicate workflow ID: {workflow_id}")
            else:
                workflow_ids.add(workflow_id)
            if not isinstance(workflow.get("name"), str) or not workflow["name"].strip():
                errors.append(f"Workflow {workflow_id or index + 1} is missing a name")
            if "enabled" in workflow and not isinstance(workflow["enabled"], bool):
                errors.append(f"Workflow {workflow_id or index + 1} enabled must be a boolean")
            nodes = workflow.get("nodes", [])
            if not isinstance(nodes, list):
                errors.append(f"Workflow {workflow_id or index + 1} nodes must be a list")
                continue
            for node_index, node in enumerate(nodes):
                if not isinstance(node, dict):
                    errors.append(
                        f"Workflow {workflow_id or index + 1} node {node_index + 1} must be an object"
                    )
                    continue
                if "action" in node and (
                    not isinstance(node["action"], str) or not node["action"].strip()
                ):
                    errors.append(
                        f"Workflow {workflow_id or index + 1} node {node_index + 1} "
                        "action must be a non-empty string"
                    )

    events = getattr(project, "events", [])
    if not isinstance(events, list):
        errors.append("Events must be a list")
    else:
        assignments: set[tuple[str, str]] = set()
        for index, assignment in enumerate(events):
            if not isinstance(assignment, dict):
                errors.append(f"Event assignment {index + 1} must be an object")
                continue
            component_id = assignment.get("component_id")
            event_name = assignment.get("event_name")
            function_name = assignment.get("function_name")
            if not isinstance(component_id, str) or component_id not in ids:
                errors.append(f"Event assignment {index + 1} references an unknown component")
            if not isinstance(event_name, str) or not event_name.strip():
                errors.append(f"Event assignment {index + 1} is missing an event name")
            if not isinstance(function_name, str) or not function_name.strip():
                errors.append(f"Event assignment {index + 1} is missing a function name")
            if isinstance(component_id, str) and isinstance(event_name, str):
                key = (component_id, event_name)
                if key in assignments:
                    errors.append(
                        f"Duplicate event assignment for component {component_id} event {event_name}"
                    )
                assignments.add(key)
    return errors
