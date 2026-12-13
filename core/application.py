"""Top-level application configuration coordinator."""

from core.event_bus import EventBus
from core.logging_engine import LoggingEngine
from core.error_manager import ErrorManager
from runtime.runtime_engine import RuntimeEngine


class Application:
    def __init__(self) -> None:
        self.event_bus = EventBus()
        self.logger = LoggingEngine()
        self.errors = ErrorManager(self.logger)
        self.runtime = RuntimeEngine()
        self.project = None

    def start(self, project) -> list[str]:
        self.project = project
        errors = self.runtime.start(project)
        if errors:
            self.errors.report("application.start", ValueError("; ".join(errors)))
        else:
            self.logger.log("INFO", "Application started", project=project.name)
        return errors

    def stop(self) -> None:
        self.runtime.stop()
        self.logger.log("INFO", "Application stopped")
