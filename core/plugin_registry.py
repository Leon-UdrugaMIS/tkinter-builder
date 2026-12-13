"""Extensible plugin registry for components and runtime services."""

from __future__ import annotations

from typing import Callable


class PluginRegistry:
    def __init__(self) -> None:
        self._plugins: dict[str, dict[str, object]] = {}

    def register(self, plugin_id: str, category: str,
                 factory: Callable[..., object], metadata: dict | None = None) -> None:
        if not plugin_id:
            raise ValueError("Plugin ID is required")
        if category not in {"component", "adapter", "workflow", "symbol", "export"}:
            raise ValueError(f"Unsupported plugin category: {category}")
        if not callable(factory):
            raise TypeError("Plugin factory must be callable")
        self._plugins[plugin_id] = {
            "category": category,
            "factory": factory,
            "metadata": dict(metadata or {}),
        }

    def get(self, plugin_id: str) -> dict[str, object]:
        if plugin_id not in self._plugins:
            raise KeyError(f"Unknown plugin: {plugin_id}")
        return dict(self._plugins[plugin_id])

    def create(self, plugin_id: str, *args: object, **kwargs: object) -> object:
        factory = self.get(plugin_id)["factory"]
        assert callable(factory)
        return factory(*args, **kwargs)

    def list_plugins(self, category: str | None = None) -> list[str]:
        if category is None:
            return sorted(self._plugins)
        return sorted(
            plugin_id
            for plugin_id, plugin in self._plugins.items()
            if plugin["category"] == category
        )
