"""Controlled runtime lifecycle coordinator."""

from __future__ import annotations

from alarms.alarm_engine import Alarm, AlarmEngine
from core.event_bus import EventBus
from core.project_validator import validate_project
from data.tag_database import TagDatabase
from core.output_engine import OutputEngine
from automation.workflow_engine import WorkflowEngine
from diagnostics.diagnostics_engine import DiagnosticsEngine
from data.data_binding import DataBindingEngine
from runtime.station_manager import StationManager
from core.connection_manager import ConnectionManager
from core.logging_engine import LoggingEngine
from core.project_verifier import verify_project
from core.tag_simulator import TagSimulator
from data.data_history import DataHistory
from runtime.runtime_watchdog import RuntimeWatchdog
from diagnostics.performance_monitor import PerformanceMonitor
from diagnostics.event_journal import EventJournal
from diagnostics.maintenance import MaintenanceManager


class RuntimeEngine:
    def __init__(self) -> None:
        self.event_bus = EventBus()
        self.tags = TagDatabase()
        self.alarms = AlarmEngine(self.event_bus)
        self.outputs = OutputEngine(self.event_bus)
        self.workflows = WorkflowEngine()
        self.diagnostics = DiagnosticsEngine(self.event_bus)
        self.bindings = None
        self.stations = StationManager()
        self.connections = ConnectionManager()
        self.logging = LoggingEngine()
        self.tag_simulator = None
        self.history = DataHistory()
        self.watchdog = RuntimeWatchdog()
        self.performance = PerformanceMonitor()
        self.event_journal = EventJournal()
        self.maintenance = MaintenanceManager()
        self.running = False
        self.phase = "STOPPED"

    def start(self, project) -> list[str]:
        verification = verify_project(project)
        errors = verification["errors"]
        if errors:
            self.phase = "VALIDATION_FAILED"
            return errors
        self.phase = "STARTING"
        for tag_id, value in project.tags.items():
            from data.tag_database import Tag
            self.tags.define(Tag(tag_id, display_name=tag_id, value=value))
        self.bindings = DataBindingEngine(self.tags)
        self.tag_simulator = TagSimulator(self.tags)
        for tag in self.tags.list_tags():
            if isinstance(tag.value, (int, float)):
                self.tag_simulator.add_profile(
                    tag.tag_id,
                    kind="sine",
                    minimum=float(tag.minimum if tag.minimum is not None else 0),
                    maximum=float(tag.maximum if tag.maximum is not None else 100),
                    interval=2.0,
                )
        for alarm_data in getattr(project, "alarms", []):
            try:
                alarm = Alarm(
                    alarm_id=alarm_data["alarm_id"],
                    name=alarm_data.get("name", alarm_data["alarm_id"]),
                    message=alarm_data.get("message", ""),
                    source_tag=alarm_data.get("source_tag", ""),
                    priority=int(alarm_data.get("priority", 3)),
                    group=alarm_data.get("group", "General"),
                    enabled=bool(alarm_data.get("enabled", True)),
                )
                self.alarms.add_alarm(alarm)
            except (KeyError, ValueError) as exc:
                self.diagnostics.record("alarms", "ERROR", str(exc))
        for workflow_data in getattr(project, "workflows", []):
            from automation.workflow_engine import Workflow
            workflow = Workflow(
                workflow_id=workflow_data["workflow_id"],
                name=workflow_data.get("name", workflow_data["workflow_id"]),
                enabled=bool(workflow_data.get("enabled", True)),
                nodes=workflow_data.get("nodes", []),
            )
            self.workflows.add_workflow(workflow)
        self.diagnostics.record("runtime", "OK", "Runtime initialized")
        self.event_journal.record("runtime", "startup", project=project.name)
        self.performance.sample(component_count=len(project.components),
                                tag_count=len(project.tags),
                                active_connections=len(self.connections.adapters))
        self.running = True
        self.phase = "RUNNING"
        self.event_bus.publish("runtime.started", project=project.name)
        return []

    def stop(self) -> None:
        if not self.running:
            return
        self.phase = "STOPPING"
        self.running = False
        self.phase = "STOPPED"
        self.event_journal.record("runtime", "shutdown")
        self.performance.sample(runtime="stopped")
        self.event_bus.publish("runtime.stopped")

    def update_simulation(self) -> dict[str, object]:
        if not self.running or self.tag_simulator is None:
            return {}
        updates = self.tag_simulator.update()
        for tag_id, value in updates.items():
            tag = self.tags.get_tag(tag_id)
            if tag is not None:
                self.history.append(tag_id, value, tag.quality)
        self.watchdog.heartbeat()
        return updates
