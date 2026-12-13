"""Central exception normalization and reporting."""

from __future__ import annotations

from core.logging_engine import LoggingEngine


class ErrorManager:
    def __init__(self, logger: LoggingEngine | None = None) -> None:
        self.logger = logger or LoggingEngine()

    def report(self, context: str, exc: BaseException) -> dict:
        entry = self.logger.log(
            "ERROR",
            f"{context}: {exc}",
            context=context,
            exception_type=type(exc).__name__,
        )
        return entry
