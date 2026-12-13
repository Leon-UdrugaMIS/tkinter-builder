"""Quality-aware component property bindings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from data.tag_database import TagDatabase


@dataclass
class Binding:
    binding_id: str
    component_id: str
    property_name: str
    tag_id: str
    read_only: bool = True
    conversion: str = ""
    deadband: float = 0.0
    update_rate: float = 0.1


class DataBindingEngine:
    def __init__(self, tags: TagDatabase) -> None:
        self.tags = tags
        self.bindings: dict[str, Binding] = {}
        self._outputs: dict[str, Callable[[str, object], None]] = {}
        self._last_values: dict[str, object] = {}

    def add_binding(self, binding: Binding) -> None:
        self.bindings[binding.binding_id] = binding

    def register_component_output(self, component_id: str,
                                  callback: Callable[[str, object], None]) -> None:
        self._outputs[component_id] = callback

    def update(self) -> dict[str, object]:
        updates: dict[str, object] = {}
        for binding in self.bindings.values():
            tag = self.tags.get_tag(binding.tag_id)
            if tag is None or not tag.enabled or tag.archived:
                continue
            if tag.quality in {"BAD", "STALE", "DISCONNECTED"}:
                callback = self._outputs.get(binding.component_id)
                if callback:
                    callback(binding.property_name, {"quality": tag.quality, "value": None})
                continue

            value = tag.value
            previous = self._last_values.get(binding.binding_id)
            if previous is not None and isinstance(value, (int, float)):
                if abs(value - previous) < binding.deadband:
                    continue
            self._last_values[binding.binding_id] = value
            callback = self._outputs.get(binding.component_id)
            if callback:
                callback(binding.property_name, value)
            updates[binding.binding_id] = value
        return updates

    def write(self, binding_id: str, value: object, operator: str = "system") -> bool:
        binding = self.bindings[binding_id]
        if binding.read_only:
            raise PermissionError("Binding is read-only")
        return self.tags.write(binding.tag_id, value, operator)
