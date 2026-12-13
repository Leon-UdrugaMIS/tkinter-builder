"""Registry for validated backend functions."""

from __future__ import annotations

import inspect
from typing import Any, Callable


class FunctionRegistry:
    def __init__(self) -> None:
        self._functions: dict[str, Callable[..., Any]] = {}

    def register(self, name: str, function: Callable[..., Any]) -> None:
        if not callable(function):
            raise TypeError(f"{name} is not callable")
        self._functions[name] = function

    def get(self, name: str) -> Callable[..., Any]:
        if name not in self._functions:
            raise KeyError(f"Unknown backend function: {name}")
        return self._functions[name]

    def call(self, name: str, *args: object, **kwargs: object) -> Any:
        function = self.get(name)
        signature = inspect.signature(function)
        signature.bind(*args, **kwargs)
        return function(*args, **kwargs)

    def list_functions(self) -> list[str]:
        return sorted(self._functions)
