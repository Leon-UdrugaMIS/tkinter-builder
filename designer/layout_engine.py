"""Absolute and structured layout calculation helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable


PROFILES = {
    "Compact": (800, 600),
    "Tablet": (1024, 768),
    "Desktop": (1440, 900),
    "Large": (1920, 1080),
}


@dataclass
class LayoutConfig:
    mode: str = "absolute"
    columns: int = 12
    gap: int = 8
    anchors: dict[str, bool] = field(default_factory=dict)
    minimum_width: int = 0
    minimum_height: int = 0
    aspect_ratio: float | None = None

    def validate(self) -> list[str]:
        errors = []
        if self.mode not in {"absolute", "grid", "flex", "dock"}:
            errors.append(f"Unsupported layout mode: {self.mode}")
        if self.columns < 1:
            errors.append("Grid columns must be positive")
        if self.gap < 0:
            errors.append("Layout gap cannot be negative")
        if self.aspect_ratio is not None and self.aspect_ratio <= 0:
            errors.append("Aspect ratio must be positive")
        return errors


def resolve_position(x: int, y: int, width: int, height: int,
                     canvas_width: int, canvas_height: int,
                     config: LayoutConfig) -> tuple[int, int, int, int]:
    resolved_width = max(config.minimum_width, width)
    resolved_height = max(config.minimum_height, height)
    if config.aspect_ratio:
        resolved_height = int(resolved_width / config.aspect_ratio)

    left = config.anchors.get("left", False)
    right = config.anchors.get("right", False)
    top = config.anchors.get("top", False)
    bottom = config.anchors.get("bottom", False)

    if left and right:
        resolved_width = max(config.minimum_width, canvas_width - x)
    elif right:
        x = canvas_width - resolved_width - x
    if top and bottom:
        resolved_height = max(config.minimum_height, canvas_height - y)
    elif bottom:
        y = canvas_height - resolved_height - y
    return x, y, resolved_width, resolved_height


def grid_layout(count: int, canvas_width: int, canvas_height: int,
                columns: int = 12, gap: int = 8) -> list[tuple[int, int, int, int]]:
    columns = max(1, columns)
    rows = (count + columns - 1) // columns
    cell_width = max(1, (canvas_width - gap * (columns + 1)) // columns)
    cell_height = max(1, (canvas_height - gap * (rows + 1)) // max(1, rows))
    positions = []
    for index in range(count):
        row, column = divmod(index, columns)
        x = gap + column * (cell_width + gap)
        y = gap + row * (cell_height + gap)
        positions.append((x, y, cell_width, cell_height))
    return positions
