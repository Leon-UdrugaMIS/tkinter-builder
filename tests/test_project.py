import json
import tempfile
import unittest
from pathlib import Path

from core.project import Project
from core.project_validator import validate_project
from data.tag_database import Tag, TagDatabase
from alarms.alarm_engine import Alarm, AlarmEngine
from core.output_engine import OutputCommand, OutputEngine
from automation.condition_evaluator import evaluate
from security.authentication_engine import AuthenticationEngine
from core.project_migrations import migrate_project
from core.runtime_exporter import render_runtime, export_runtime
from data.data_binding import Binding, DataBindingEngine
from automation.workflow_engine import Workflow, WorkflowEngine
from diagnostics.diagnostics_engine import DiagnosticsEngine
from runtime.station_manager import Station, StationManager
from alarms.alarm_dashboard import AlarmDashboard
from core.project_diff import project_diff
from automation.state_machine import StateMachine
from components.component_registry import ComponentRegistry, ComponentDefinition, standard_component_registry
from core.settings_store import SettingsStore
from security.security_audit import SecurityAudit
from core.connection_manager import ConnectionManager
from core.protocol_adapter import ConnectionInfo
from core.simulator_adapter import SimulatorAdapter
from core.logging_engine import LoggingEngine
from core.project_loader import load_project
from core.project_saver import save_project
from core.project_verifier import verify_project
from alarms.alarm_storage import AlarmStorage
from core.error_manager import ErrorManager
from security.permission_engine import PermissionEngine
from core.recent_projects import RecentProjects
from core.application import Application
from core.project_packager import package_project
from data.data_history import DataHistory
from core.tag_simulator import TagSimulator
from runtime.runtime_watchdog import RuntimeWatchdog
from data.tag_export import export_tags, import_tags
from data.history_export import export_history
from diagnostics.performance_monitor import PerformanceMonitor
from diagnostics.event_journal import EventJournal
from diagnostics.maintenance import MaintenanceManager, MaintenancePlan
from core.checksum import file_checksum, write_checksum_manifest, verify_checksum_manifest
from core.backup_restore import create_backup, restore_backup
from core.deployment import DeploymentManager
from core.test_engine import TestEngine, TestCase


class ProjectTests(unittest.TestCase):
    def test_performance_monitor_sample(self):
        monitor = PerformanceMonitor()
        sample = monitor.sample(component_count=12)
        self.assertEqual(sample["component_count"], 12)
        self.assertIsNotNone(monitor.latest())

    def test_event_journal_filters_categories(self):
        journal = EventJournal()
        journal.record("runtime", "startup")
        journal.record("alarm", "activated", alarm_id="a1")
        self.assertEqual(len(journal.query("alarm")), 1)
        self.assertEqual(journal.query("runtime")[0]["action"], "startup")

    def test_maintenance_due_and_work_order(self):
        manager = MaintenanceManager()
        plan = MaintenancePlan("motor-1", "Inspect bearings", 100)
        plan.update_hours(100)
        manager.add_plan(plan)
        self.assertEqual(manager.due_plans(), [plan])
        order = manager.create_work_order("wo-1", "motor-1", "Inspect motor")
        self.assertTrue(manager.complete_work_order(order.work_order_id))
        self.assertEqual(order.status, "COMPLETED")

    def test_package_checksum_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "project.txt").write_text("test", encoding="utf-8")
            manifest = write_checksum_manifest(root)
            self.assertTrue(manifest.exists())
            self.assertEqual(verify_checksum_manifest(root), [])
            (root / "project.txt").write_text("changed", encoding="utf-8")
            self.assertTrue(verify_checksum_manifest(root))

    def test_backup_restore_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / "project.tksp"
            project.write_text("original", encoding="utf-8")
            backup = create_backup(project, root / "backups")
            project.write_text("modified", encoding="utf-8")
            restore_backup(backup, project)
            self.assertEqual(project.read_text(encoding="utf-8"), "original")

    def test_deployment_validation_and_staging(self):
        project = Project()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / "release"
            package_project(project, package)
            manager = DeploymentManager()
            self.assertEqual(manager.validate(package), [])
            staged = manager.stage(package, root / "staged")
            self.assertTrue((staged / "project.tksp").is_file())

    def test_test_engine_report(self):
        engine = TestEngine()
        engine.add_case(TestCase("one", "Addition", action=lambda: 2 + 2, expected=4))
        engine.add_case(TestCase("two", "Failure", action=lambda: 3, expected=4))
        report = engine.run()
        self.assertEqual(report.passed, 1)
        self.assertEqual(report.failed, 1)
        self.assertEqual(len(report.results), 2)

    def test_tag_search_and_archive(self):
        tags = TagDatabase()
        tags.define(Tag("plant.temperature", display_name="Temperature"))
        tags.define(Tag("plant.pressure", display_name="Pressure"))
        self.assertEqual(len(tags.search("temp")), 1)
        tags.archive("plant.temperature")
        self.assertEqual(len(tags.search("temp")), 0)
        self.assertEqual(len(tags.search("temp", include_archived=True)), 1)

    def test_tag_export_and_import_round_trip(self):
        source = TagDatabase()
        source.define(Tag("plant.temperature", display_name="Temperature", unit="°C"))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tags.json"
            export_tags(source, path)
            target = TagDatabase()
            self.assertEqual(import_tags(target, path), 1)
            self.assertEqual(target.get_tag("plant.temperature").unit, "°C")

    def test_history_csv_export(self):
        history = DataHistory()
        history.append("temperature", 73, "GOOD", 100)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.csv"
            export_history(history, "temperature", path)
            content = path.read_text(encoding="utf-8")
            self.assertIn("tag_id", content)
            self.assertIn("73", content)

    def test_data_history_retains_samples(self):
        history = DataHistory(capacity=3)
        for value in range(5):
            history.append("temperature", value)
        samples = history.query("temperature")
        self.assertEqual(len(samples), 3)
        self.assertEqual(history.latest("temperature")["value"], 4)

    def test_tag_simulator_updates_numeric_tag(self):
        tags = TagDatabase()
        tags.define(Tag("temperature", data_type="float", minimum=0, maximum=100, value=50))
        simulator = TagSimulator(tags)
        simulator.add_profile("temperature", "ramp", 0, 100, 1)
        updates = simulator.update()
        self.assertIn("temperature", updates)

    def test_runtime_watchdog_timeout(self):
        watchdog = RuntimeWatchdog(timeout_seconds=-1)
        self.assertEqual(watchdog.check(), "TIMEOUT")
        watchdog.heartbeat()
        watchdog.timeout_seconds = -1
        self.assertEqual(watchdog.check(), "TIMEOUT")

    def test_recent_projects_deduplicates_and_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecentProjects(Path(directory) / "recent.json", limit=2)
            store.add("/tmp/first.tksp")
            recent = store.add("/tmp/second.tksp")
            recent = store.add("/tmp/first.tksp")
            self.assertEqual(recent[0], "/tmp/first.tksp")
            self.assertEqual(len(recent), 2)

    def test_application_lifecycle(self):
        application = Application()
        project = Project()
        self.assertEqual(application.start(project), [])
        self.assertTrue(application.runtime.running)
        application.stop()
        self.assertFalse(application.runtime.running)

    def test_package_contains_exported_application(self):
        project = Project()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "release"
            package_project(project, root)
            exported = root / "exports" / "application.py"
            self.assertTrue(exported.exists())
            compile(exported.read_text(encoding="utf-8"), str(exported), "exec")

    def test_error_manager_reports_exception(self):
        entry = ErrorManager().report("project load", ValueError("bad JSON"))
        self.assertEqual(entry["exception_type"], "ValueError")
        self.assertIn("bad JSON", entry["message"])

    def test_loader_saver_and_verifier(self):
        project = Project()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "verify.tksp"
            save_project(project, path)
            loaded = load_project(path)
            self.assertEqual(loaded.name, project.name)
            verification = verify_project(loaded)
            self.assertTrue(verification["valid"])

    def test_logging_engine_structured_records(self):
        logger = LoggingEngine()
        entry = logger.log("INFO", "Runtime started", phase="RUNNING")
        self.assertEqual(entry["level"], "INFO")
        self.assertEqual(len(logger.read_entries()), 1)

    def test_alarm_storage_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            storage = AlarmStorage(Path(directory) / "alarm.jsonl")
            storage.append({"alarm_id": "a1", "action": "activated"})
            entries = storage.read_entries()
            self.assertEqual(entries[0]["alarm_id"], "a1")

    def test_project_multi_screen_management(self):
        project = Project()
        project.add_screen("Alarm Screen")
        self.assertEqual(len(project.screens), 2)
        self.assertTrue(project.remove_screen("Alarm Screen"))
        self.assertFalse(project.remove_screen("Main Screen"))

    def test_settings_store_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            store = SettingsStore(Path(directory) / "settings.json")
            store.save({"geometry": "1200x800", "grid_visible": False})
            self.assertEqual(store.load()["geometry"], "1200x800")

    def test_component_registry_create(self):
        registry = standard_component_registry()
        gauge = registry.create("Gauge", "gauge-1")
        self.assertEqual(gauge["type"], "Gauge")
        self.assertEqual(gauge["props"]["unit"], "%")
        with self.assertRaises(KeyError):
            registry.create("Missing", "missing-1")

    def test_security_audit_writes_json_line(self):
        with tempfile.TemporaryDirectory() as directory:
            log_path = Path(directory) / "audit.jsonl"
            audit = SecurityAudit(log_path)
            entry = audit.record("login", "engineer", station="console-1")
            self.assertEqual(entry["action"], "login")
            import json
            written = json.loads(log_path.read_text(encoding="utf-8"))
            self.assertEqual(written["username"], "engineer")

    def test_default_project_contains_hmi_components(self):
        project = Project()
        names = {component["name"] for component in project.components}
        self.assertIn("Temperature", names)
        self.assertIn("Storage Tank", names)
        self.assertGreaterEqual(len(project.components), 8)

    def test_save_and_load_preserves_project(self):
        project = Project()
        project.name = "Test HMI"
        project.width = 1200
        project.components[0]["name"] = "Renamed Header"

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.tksp"
            project.save(path)
            loaded = Project.load(path)

            self.assertEqual(loaded.name, "Test HMI")
            self.assertEqual(loaded.width, 1200)
            self.assertEqual(loaded.components[0]["name"], "Renamed Header")

    def test_snapshot_is_deep_copied(self):
        project = Project()
        snapshot = project.snapshot()
        snapshot["components"][0]["name"] = "Changed"
        self.assertNotEqual(project.components[0]["name"], "Changed")

    def test_project_migration_adds_schema_fields(self):
        migrated = migrate_project({"name": "Legacy", "width": 800, "height": 600})
        self.assertEqual(migrated["schema_version"], 1)
        self.assertEqual(migrated["components"], [])
        self.assertIn("screens", migrated)

    def test_runtime_export_is_syntactically_valid(self):
        project = Project()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "exported.py"
            export_runtime(project, path)
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
            self.assertIn("class ExportedApp", render_runtime(project))


class IntegrationTests(unittest.TestCase):
    def test_runtime_tag_simulation_records_history(self):
        from core.application import Application
        application = Application()
        project = Project()
        project.tags["TT100.Value"] = 73
        project.tags["TK100.Level"] = 68
        application.start(project)
        updates = application.runtime.update_simulation()
        self.assertTrue(updates)
        latest = application.runtime.history.latest(next(iter(updates)))
        self.assertIsNotNone(latest)
        application.stop()

    def test_permission_engine_combines_roles(self):
        permissions = PermissionEngine()
        permissions.add_role("operator", {"acknowledge", "silence"})
        permissions.add_role("engineer", {"configure"})
        self.assertTrue(permissions.permits({"operator"}, "silence"))
        self.assertFalse(permissions.permits({"operator"}, "configure"))
        permissions.grant("operator", "configure")
        self.assertTrue(permissions.permits({"operator"}, "configure"))

    def test_simulator_connection_manager(self):
        manager = ConnectionManager()
        adapter = SimulatorAdapter(
            ConnectionInfo("sim1", "Simulator", "127.0.0.1"),
            kind="constant",
            minimum=42,
        )
        adapter.simulator.constant = 42
        manager.register(adapter)
        self.assertTrue(manager.connect("sim1"))
        self.assertTrue(manager.write("sim1", "temperature", 73))
        self.assertEqual(manager.read("sim1", "temperature"), 73)
        self.assertEqual(manager.stats["sim1"]["message_count"], 2)

    def test_station_session_is_isolated_and_expires(self):
        stations = StationManager(session_timeout=0)
        stations.add_station(Station("console-1", "Main Console", permissions={"operator"}))
        session = stations.login("console-1", "engineer", {"operator"})
        self.assertIsNone(stations.session(session))
        self.assertFalse(stations.has_permission(session, "operator"))

    def test_station_permission_requires_station_and_session(self):
        stations = StationManager(session_timeout=60)
        stations.add_station(Station("console-1", "Main Console", permissions={"operator", "engineer"}))
        session = stations.login("console-1", "engineer", {"engineer"})
        self.assertFalse(stations.has_permission(session, "operator"))
        self.assertTrue(stations.has_permission(session, "engineer"))
        self.assertTrue(stations.logout(session))

    def test_alarm_dashboard_filters(self):
        alarms = AlarmEngine()
        alarms.add_alarm(Alarm("a1", "Motor fault", "Motor stopped", "motor.running", 1, "Motors"))
        alarms.add_alarm(Alarm("a2", "Tank high", "Tank level high", "tank.level", 3, "Utilities"))
        alarms.evaluate("a1", True)
        dashboard = AlarmDashboard(alarms)
        self.assertEqual(len(dashboard.unacknowledged()), 1)
        self.assertEqual(len(dashboard.filter(priority=1, group="Motors")), 1)
        self.assertEqual(len(dashboard.filter(query="tank")), 1)

    def test_project_diff_reports_component_changes(self):
        before = {"name": "A", "components": [{"id": "x", "name": "Old"}]}
        after = {"name": "A", "components": [{"id": "x", "name": "New"}]}
        changes = project_diff(before, after)
        self.assertTrue(any(change["path"].endswith("components") for change in changes))

    def test_state_machine_guarded_transition(self):
        machine = StateMachine("IDLE")
        machine.add_transition("IDLE", "START", "RUNNING", lambda: True)
        machine.add_transition("RUNNING", "STOP", "IDLE", lambda: True)
        self.assertEqual(machine.send("START"), "RUNNING")
        machine.reset()
        self.assertEqual(machine.state, "IDLE")

    def test_quality_binding_skips_bad_values(self):
        tags = TagDatabase()
        tags.define(Tag("plant.temperature", value=72))
        bindings = DataBindingEngine(tags)
        binding = Binding("temperature-value", "gauge", "value", "plant.temperature")
        bindings.add_binding(binding)
        received = {}
        bindings.register_component_output("gauge", lambda prop, value: received.update({prop: value}))
        bindings.update()
        self.assertEqual(received["value"], 72)
        tags.set_quality("plant.temperature", "BAD")
        bindings.update()
        self.assertIsNone(received["value"]["value"])

    def test_workflow_runs_registered_actions(self):
        workflows = WorkflowEngine()
        workflows.register_action("start", lambda: "started")
        workflows.add_workflow(Workflow("startup", "Startup", nodes=[{"action": "start"}]))
        self.assertEqual(workflows.start("startup"), ["started"])
        self.assertEqual(workflows.workflows["startup"].state, "COMPLETED")

    def test_diagnostics_records_health(self):
        diagnostics = DiagnosticsEngine()
        diagnostics.record("tag_database", "WARNING", "Delayed update")
        snapshot = diagnostics.snapshot()
        self.assertEqual(snapshot["tag_database"]["state"], "WARNING")
        self.assertEqual(len(diagnostics.events), 1)

    def test_project_validation_accepts_default_project(self):
        self.assertEqual(validate_project(Project()), [])

    def test_tag_database_quality_and_limits(self):
        tags = TagDatabase()
        tags.define(Tag("plant.temperature", data_type="float", minimum=0, maximum=120, value=25))
        self.assertTrue(tags.write("plant.temperature", 73.4))
        self.assertEqual(tags.read("plant.temperature"), 73.4)
        tags.set_quality("plant.temperature", "BAD")
        self.assertIsNone(tags.read("plant.temperature"))
        with self.assertRaises(ValueError):
            tags.write("plant.temperature", 121)

    def test_alarm_lifecycle(self):
        alarms = AlarmEngine()
        alarms.add_alarm(Alarm("temp-high", "High temperature", "Temperature high", "plant.temperature", 2))
        alarms.evaluate("temp-high", True)
        self.assertEqual(alarms.get_alarm("temp-high").state, "ACTIVE_UNACKNOWLEDGED")
        self.assertTrue(alarms.acknowledge("temp-high", "operator"))
        alarms.evaluate("temp-high", False)
        self.assertEqual(alarms.get_alarm("temp-high").state, "RETURNED_TO_NORMAL")
        self.assertTrue(alarms.reset("temp-high", "operator"))
        self.assertEqual(alarms.get_alarm("temp-high").state, "NORMAL")

    def test_output_engine_interlock_fails_closed(self):
        outputs = OutputEngine()
        outputs.register_transport("simulator", lambda target, payload: True)
        outputs.register_command(OutputCommand(
            "motor-start", "Start Motor", "plant.motor1", "simulator",
            required_permission="operator", interlocks=["motor.ready"], feedback_tag="motor.running"))
        success, state = outputs.execute(
            "motor-start", "operator", {"operator"}, {"operator"},
            interlock_values={"motor.ready": None})
        self.assertFalse(success)
        self.assertIn("REJECTED", state)

    def test_authenticated_output_sends_in_run_mode(self):
        outputs = OutputEngine()
        outputs.register_transport("simulator", lambda target, payload: True)
        outputs.register_command(OutputCommand(
            "motor-start", "Start Motor", "plant.motor1", "simulator",
            required_permission="operator"))
        success, state = outputs.execute(
            "motor-start", "operator", {"operator"}, {"operator"})
        self.assertTrue(success)
        self.assertEqual(state, "ACKNOWLEDGED")

    def test_safe_condition_evaluator(self):
        self.assertTrue(evaluate("temperature > 70 and running", {"temperature": 75, "running": True}))
        with self.assertRaises(ValueError):
            evaluate("__import__('os')", {})

    def test_authentication_and_session_expiry(self):
        auth = AuthenticationEngine(session_timeout=0)
        auth.add_operator("engineer", "secret", {"engineer", "operator"})
        session = auth.authenticate("engineer", "secret")
        self.assertIsNotNone(session)
        self.assertIsNone(auth.session_user(session))


if __name__ == "__main__":
    unittest.main()
