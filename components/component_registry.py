"""Extensible component type registry."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable


@dataclass
class ComponentDefinition:
    type_name: str
    category: str
    default_width: int = 180
    default_height: int = 52
    default_props: dict = field(default_factory=dict)


class ComponentRegistry:
    def __init__(self) -> None:
        self._definitions: dict[str, ComponentDefinition] = {}

    def register(self, definition: ComponentDefinition) -> None:
        if not definition.type_name:
            raise ValueError("Component type name is required")
        self._definitions[definition.type_name] = definition

    def get(self, type_name: str) -> ComponentDefinition:
        if type_name not in self._definitions:
            raise KeyError(f"Unknown component type: {type_name}")
        return self._definitions[type_name]

    def create(self, type_name: str, component_id: str, x: int = 220, y: int = 220) -> dict:
        definition = self.get(type_name)
        return {
            "id": component_id,
            "type": type_name,
            "name": type_name,
            "x": x,
            "y": y,
            "w": definition.default_width,
            "h": definition.default_height,
            "props": dict(definition.default_props),
        }

    def types(self, category: str | None = None) -> list[str]:
        definitions = self._definitions.values()
        if category:
            definitions = (item for item in definitions if item.category == category)
        return sorted(item.type_name for item in definitions)


def standard_component_registry() -> ComponentRegistry:
    registry = ComponentRegistry()
    registry.register(ComponentDefinition("Label", "STANDARD", 180, 34,
                                          {"text": "Label", "text_color": "#cbd5e1"}))
    registry.register(ComponentDefinition("Button", "STANDARD", 180, 48,
                                          {"text": "Button", "enabled": True, "visible": True}))
    registry.register(ComponentDefinition("Entry", "STANDARD", 180, 36,
                                          {"text": "", "enabled": True, "visible": True}))
    registry.register(ComponentDefinition("Gauge", "INDICATORS", 220, 194,
                                          {"text": "Gauge", "value": 50, "unit": "%", "min": 0, "max": 100}))
    registry.register(ComponentDefinition("Line Graph", "DATA", 220, 180,
                                          {"text": "Trend", "value": 50}))
    registry.register(ComponentDefinition("Indicator", "INDICATORS", 140, 36,
                                          {"text": "Indicator", "state": True,
                                           "on_color": "#22c55e", "off_color": "#475569"}))
    registry.register(ComponentDefinition("Motor", "INDUSTRY", 170, 150,
                                          {"text": "Motor", "state": False, "on_color": "#22c55e"}))
    registry.register(ComponentDefinition("Tank", "INDUSTRY", 190, 190,
                                          {"text": "Tank", "value": 50, "unit": "%"}))
    registry.register(ComponentDefinition("Annunciator", "ALARM", 388, 54,
                                          {"text": "Alarm", "active": False, "priority": "Medium"}))
    return registry
