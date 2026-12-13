"""Deep project comparison helpers."""

from __future__ import annotations

from typing import Any


def project_diff(before: dict[str, Any], after: dict[str, Any]) -> list[dict[str, Any]]:
    changes: list[dict[str, Any]] = []

    def walk(old: Any, new: Any, path: str) -> None:
        if type(old) is not type(new):
            changes.append({"path": path, "before": old, "after": new})
        elif isinstance(old, dict):
            for key in sorted(set(old) | set(new)):
                child = f"{path}.{key}" if path else key
                if key not in old:
                    changes.append({"path": child, "before": None, "after": new[key]})
                elif key not in new:
                    changes.append({"path": child, "before": old[key], "after": None})
                else:
                    walk(old[key], new[key], child)
        elif isinstance(old, list):
            if old != new:
                changes.append({"path": path, "before": old, "after": new})
        elif old != new:
            changes.append({"path": path, "before": old, "after": new})

    walk(before, after, "")
    return changes
