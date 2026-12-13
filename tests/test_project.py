import json
import tarfile
from core.plugin_registry import PluginRegistry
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
from core.runtime_exporter import build_runtime_screens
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
from core.project_packager import create_deployment_archive
from runtime.display_manager import DisplayManager, Monitor
from runtime.display_wall import DisplayWall, WallPanel
from data.data_history import DataHistory
from core.tag_simulator import TagSimulator
from runtime.runtime_watchdog import RuntimeWatchdog
from data.tag_export import export_tags, import_tags
from data.history_export import export_history
from diagnostics.performance_monitor import PerformanceMonitor
from diagnostics.event_journal import EventJournal
from diagnostics.maintenance import MaintenanceManager, MaintenancePlan
from core.retry_policy import RetryPolicy
from core.http_adapter import HttpAdapter
from core.mqtt_adapter import LocalMqttBroker, MqttAdapter
from core.optional_io_adapters import SerialAdapter, ModbusTcpAdapter
import threading
import http.server
import json
import tkinter as tk
import main as studio_main
from designer.layout_engine import LayoutConfig, resolve_position, grid_layout
from designer.designer_window import DesignerWindow, clamp_window_position
from components.component_events import ComponentEvent
from core.cli import run as run_cli
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch
from core.checksum import file_checksum, write_checksum_manifest, verify_checksum_manifest
from core.backup_restore import create_backup, restore_backup
from core.deployment import DeploymentManager
from core.test_engine import TestEngine, TestCase


class ProjectTests(unittest.TestCase):
    def test_clamp_saved_window_position_to_current_screen(self):
        self.assertEqual(
            clamp_window_position(-1800, 250, 1200, 800, 1920, 1080),
            (0, 250),
        )
        self.assertEqual(
            clamp_window_position(3500, -900, 1200, 800, 1920, 1080),
            (720, 0),
        )
        self.assertEqual(
            clamp_window_position(10, 20, 2000, 1200, 1920, 1080),
            (0, 0),
        )

    def test_selecting_current_tab_does_not_rebuild_the_designer(self):
        window = DesignerWindow.__new__(DesignerWindow)
        main = {"screen_id": "main-screen", "parent_id": None}
        window.project = SimpleNamespace(screens=[main])
        window.screen_selection = {None: "main-screen"}
        window.selected_id = "gauge"
        refresh_calls = []
        window._refresh_all = lambda: refresh_calls.append(True)

        window._select_screen(None, "main-screen")

        self.assertEqual(refresh_calls, [])
        self.assertEqual(window.selected_id, "gauge")

    def test_returning_to_main_screen_keeps_nested_selection_for_later(self):
        main = {"screen_id": "main", "name": "Main", "parent_id": None}
        subtab = {"screen_id": "subtab", "name": "Subtab", "parent_id": "main"}
        other_main = {"screen_id": "other", "name": "Other", "parent_id": None}

        class FakeWidget:
            def __init__(self, parent=None, **kwargs):
                self.parent = parent
                self.children = []
                if isinstance(parent, FakeWidget):
                    parent.children.append(self)
            def pack(self, **kwargs): pass
            def destroy(self):
                if self.parent and self in self.parent.children:
                    self.parent.children.remove(self)
            def winfo_children(self): return self.children

        window = DesignerWindow.__new__(DesignerWindow)
        window.project = SimpleNamespace(screens=[main, subtab, other_main])
        window.screen_selection = {None: "main", "main": "subtab"}
        window.active_screen_id = "subtab"
        window.active_screen_path = []
        window.selected_id = None
        window.screen_tabs_container = FakeWidget()
        window._refresh_all = window._refresh_screen_tabs

        with (
            patch("designer.designer_window.tk.Frame", FakeWidget),
            patch("designer.designer_window.tk.Button", FakeWidget),
            patch("designer.designer_window.ttk.Button", FakeWidget),
        ):
            window._refresh_screen_tabs()
            window._select_screen(None, "main")
            self.assertEqual(window.active_screen_id, "main")
            self.assertEqual(window.screen_selection["main"], "subtab")
            self.assertEqual(window.active_screen_path, ["main"])

            window._select_screen(None, "other")
            self.assertEqual(window.active_screen_id, "other")
            window._select_screen(None, "main")

        self.assertEqual(window.active_screen_id, "subtab")

    def test_main_reports_missing_graphical_display_clearly(self):
        error = StringIO()
        with patch.object(
            studio_main,
            "DesignerWindow",
            side_effect=tk.TclError("no display name and no $DISPLAY environment variable"),
        ), redirect_stderr(error):
            with self.assertRaises(SystemExit) as raised:
                studio_main.main()
        self.assertEqual(raised.exception.code, 2)
        self.assertIn("needs a graphical display", error.getvalue())

    def test_main_does_not_mask_other_tk_errors(self):
        with patch.object(
            studio_main,
            "DesignerWindow",
            side_effect=tk.TclError("bad window configuration"),
        ):
            with self.assertRaisesRegex(tk.TclError, "bad window configuration"):
                studio_main.main()

    def test_cli_validate_and_inspect(self):
        with tempfile.TemporaryDirectory() as directory:
            project_path = Path(directory) / "valid.tksp"
            Project().save(project_path)
            output = StringIO()
            with redirect_stdout(output):
                result = run_cli(["validate", str(project_path)])
            self.assertEqual(result, 0)
            self.assertIn("Valid:", output.getvalue())

            output = StringIO()
            with redirect_stdout(output):
                result = run_cli(["inspect", str(project_path)])
            self.assertEqual(result, 0)
            self.assertIn('"schema_version"', output.getvalue())

    def test_cli_diff_reports_changes_and_exit_status(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            before_path = root / "before.tksp"
            after_path = root / "after.tksp"
            Project().save(before_path)
            changed = Project.load(before_path)
            changed.name = "Updated HMI"
            changed.save(after_path)

            output = StringIO()
            with redirect_stdout(output):
                result = run_cli(["diff", str(before_path), str(after_path)])
            self.assertEqual(result, 1)
            self.assertIn("name", output.getvalue())

            output = StringIO()
            with redirect_stdout(output):
                result = run_cli(["diff", str(before_path), str(after_path), "--json"])
            report = json.loads(output.getvalue())
            self.assertEqual(result, 1)
            self.assertEqual(report["change_count"], 1)
            self.assertEqual(report["changes"][0]["path"], "name")

            output = StringIO()
            with redirect_stdout(output):
                result = run_cli(["diff", str(before_path), str(before_path)])
            self.assertEqual(result, 0)
            self.assertEqual(output.getvalue().strip(), "No differences.")

    def test_cli_check_validates_and_compiles_without_writing_runtime(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project_path = root / "valid.tksp"
            Project().save(project_path)
            output = StringIO()
            with redirect_stdout(output):
                result = run_cli(["check", str(project_path), "--json"])
            report = json.loads(output.getvalue())
            self.assertEqual(result, 0)
            self.assertTrue(report["valid"])
            self.assertEqual(report["runtime_syntax"]["status"], "passed")
            self.assertEqual(sorted(path.name for path in root.iterdir()), ["valid.tksp"])

            invalid = Project()
            invalid.tags = None
            invalid_path = root / "invalid.tksp"
            invalid.save(invalid_path)
            output = StringIO()
            with redirect_stdout(output):
                result = run_cli(["check", str(invalid_path), "--json"])
            report = json.loads(output.getvalue())
            self.assertEqual(result, 1)
            self.assertEqual(report["runtime_syntax"]["status"], "skipped")
            self.assertIn("Project validation failed", report["runtime_syntax"]["reason"])

    def test_cli_rejects_missing_and_invalid_project(self):
        errors = StringIO()
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing.tksp"
            with redirect_stderr(errors):
                result = run_cli(["validate", str(missing)])
            self.assertEqual(result, 2)
            self.assertIn("ERROR:", errors.getvalue())

            invalid_project = Project()
            invalid_project.components[0]["x"] = invalid_project.width
            project_path = Path(directory) / "invalid.tksp"
            invalid_project.save(project_path)
            with redirect_stderr(errors):
                result = run_cli(["validate", str(project_path)])
            self.assertEqual(result, 1)
            self.assertIn("outside the canvas", errors.getvalue())

    def test_project_validator_reports_malformed_components(self):
        project = Project()
        project.components = [None]
        self.assertIn("Component 1 must be an object", validate_project(project))

    def test_project_validator_checks_screen_names_and_membership(self):
        project = Project()
        project.screens = [
            {
                "screen_id": "overview-a",
                "name": "Overview",
                "parent_id": None,
                "components": ["missing-component"],
            },
            {
                "screen_id": "overview-b",
                "name": "Overview",
                "parent_id": None,
                "components": [project.components[0]["id"]],
            },
        ]
        errors = validate_project(project)
        self.assertFalse(any("Duplicate screen name" in error for error in errors))
        self.assertIn(
            "Screen Overview references unknown component: missing-component",
            errors,
        )

    def test_nested_screens_persist_and_remove_as_a_branch(self):
        project = Project()
        main = project.screens[0]
        subtab = project.add_screen("Subtab 1", parent_id=main["screen_id"])
        child = project.add_screen("Sub-subtab 1", parent_id=subtab["screen_id"])
        other_main = project.add_screen("Main Tab 2")
        repeated_name = project.add_screen("Subtab 1", parent_id=other_main["screen_id"])

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested.tksp"
            project.save(path)
            loaded = Project.load(path)
        loaded_subtab = next(screen for screen in loaded.screens
                             if screen["screen_id"] == subtab["screen_id"])
        self.assertEqual(loaded_subtab["parent_id"], main["screen_id"])
        self.assertTrue(validate_project(loaded) == [])
        self.assertTrue(loaded.remove_screen(subtab["screen_id"]))
        remaining_ids = {screen["screen_id"] for screen in loaded.screens}
        self.assertNotIn(child["screen_id"], remaining_ids)
        self.assertIn(repeated_name["screen_id"], remaining_ids)

    def test_designer_tabs_retain_nested_branch_and_add_subtab_in_place(self):
        project = Project()
        main_one = project.screens[0]
        main_one["name"] = "Main Tab 1"
        sub_one = project.add_screen("Subtab 1", parent_id=main_one["screen_id"])
        project.add_screen("Subtab 2", parent_id=main_one["screen_id"])
        project.add_screen("Sub-subtab 1", parent_id=sub_one["screen_id"])
        subsub_two = project.add_screen("Sub-subtab 2", parent_id=sub_one["screen_id"])
        main_two = project.add_screen("Main Tab 2")
        project.add_screen("Subtab 1", parent_id=main_two["screen_id"])
        project.add_screen("Subtab 2", parent_id=main_two["screen_id"])

        class FakeWidget:
            def __init__(self, parent=None, **kwargs):
                self.parent = parent
                self.kwargs = kwargs
                self.children = []
                if parent is not None:
                    parent.children.append(self)

            def pack(self, **kwargs):
                pass

            def destroy(self):
                if self.parent is not None and self in self.parent.children:
                    self.parent.children.remove(self)

            def winfo_children(self):
                return list(self.children)

        class FakeButton(FakeWidget):
            pass

        window = DesignerWindow.__new__(DesignerWindow)
        window.project = project
        window.screen_tabs_container = FakeWidget()
        window.screen_selection = {}
        window.active_screen = main_one["name"]
        window.active_screen_id = main_one["screen_id"]
        window.active_screen_path = []
        window.selected_id = None
        window.undo_stack = []
        window.redo_stack = []
        window._refresh_all = lambda: window._refresh_screen_tabs()

        def find_button(row, text):
            return next(
                child for child in row.children
                if isinstance(child, FakeButton) and child.kwargs.get("text") == text
            )

        with patch("designer.designer_window.tk.Frame", FakeWidget), \
             patch("designer.designer_window.tk.Button", FakeButton), \
             patch("designer.designer_window.ttk.Button", FakeButton):
            window._refresh_screen_tabs()
            self.assertEqual(window.active_screen_id, main_one["screen_id"])

            subtabs_row = window.screen_tabs_container.children[1]
            find_button(subtabs_row, "Subtab 1").kwargs["command"]()
            self.assertEqual(window.active_screen_id, sub_one["screen_id"])
            subsubtabs_row = window.screen_tabs_container.children[2]
            find_button(subsubtabs_row, "Sub-subtab 2").kwargs["command"]()
            self.assertEqual(window.active_screen_id, subsub_two["screen_id"])

            root_row = window.screen_tabs_container.children[0]
            find_button(root_row, "Main Tab 2").kwargs["command"]()
            self.assertEqual(window.active_screen_id, main_two["screen_id"])
            subtabs_row = window.screen_tabs_container.children[1]
            find_button(subtabs_row, "+ Subtab").kwargs["command"]()
            added = project.screens[-1]
            self.assertEqual(added["parent_id"], main_two["screen_id"])
            self.assertEqual(window.active_screen_id, added["screen_id"])

            root_row = window.screen_tabs_container.children[0]
            find_button(root_row, "Main Tab 1").kwargs["command"]()
            self.assertEqual(window.active_screen_id, subsub_two["screen_id"])
            self.assertEqual(
                window.active_screen_path,
                [main_one["screen_id"], sub_one["screen_id"], subsub_two["screen_id"]],
            )

    def test_adding_from_non_main_screen_keeps_new_child_selected(self):
        project = Project()
        main = project.screens[0]
        subtab = project.add_screen("Subtab 1", parent_id=main["screen_id"])
        subsubtab = project.add_screen("Sub-subtab 1", parent_id=subtab["screen_id"])

        class FakeWidget:
            def __init__(self, parent=None, **kwargs):
                self.parent = parent
                self.kwargs = kwargs
                self.children = []
                if parent is not None:
                    parent.children.append(self)

            def pack(self, **kwargs):
                pass

            def destroy(self):
                if self.parent is not None and self in self.parent.children:
                    self.parent.children.remove(self)

            def winfo_children(self):
                return list(self.children)

        class FakeButton(FakeWidget):
            pass

        window = DesignerWindow.__new__(DesignerWindow)
        window.project = project
        window.screen_tabs_container = FakeWidget()
        window.screen_selection = {
            None: main["screen_id"],
            main["screen_id"]: subtab["screen_id"],
            subtab["screen_id"]: subsubtab["screen_id"],
        }
        window.active_screen = subsubtab["name"]
        window.active_screen_id = subsubtab["screen_id"]
        window.active_screen_path = []
        window.selected_id = None
        window.undo_stack = []
        window.redo_stack = []
        window._refresh_all = lambda: window._refresh_screen_tabs()

        with patch("designer.designer_window.tk.Frame", FakeWidget), \
             patch("designer.designer_window.tk.Button", FakeButton), \
             patch("designer.designer_window.ttk.Frame", FakeWidget), \
             patch("designer.designer_window.ttk.Button", FakeButton):
            window._refresh_screen_tabs()
            self.assertEqual(window.active_screen_id, subsubtab["screen_id"])
            deepest_row = window.screen_tabs_container.children[3]
            add_button = deepest_row.children[0]
            self.assertEqual(add_button.kwargs["text"], "+ Subtab")
            add_button.kwargs["command"]()

        added = project.screens[-1]
        self.assertEqual(added["parent_id"], subsubtab["screen_id"])
        self.assertEqual(window.active_screen_id, added["screen_id"])
        self.assertEqual(window.active_screen, added["name"])
        self.assertEqual(
            window.active_screen_path,
            [main["screen_id"], subtab["screen_id"], subsubtab["screen_id"], added["screen_id"]],
        )

    def test_screen_validator_rejects_parent_cycles_and_unknown_parents(self):
        project = Project()
        first = project.screens[0]
        second = project.add_screen("Second")
        first["parent_id"] = second["screen_id"]
        second["parent_id"] = first["screen_id"]
        self.assertIn("Screen hierarchy contains a cycle", validate_project(project))
        second["parent_id"] = "missing-parent"
        self.assertIn("Screen Second references an unknown parent screen", validate_project(project))

    def test_project_validator_handles_malformed_screens(self):
        project = Project()
        project.screens = None
        report = verify_project(project)
        self.assertFalse(report["valid"])
        self.assertIn("Screens must be a list", report["errors"])
        self.assertEqual(report["screen_count"], 0)

        project.screens = [{"name": "Broken", "components": "not-a-list"}]
        self.assertIn(
            "Screen Broken components must be a list",
            validate_project(project),
        )

    def test_project_validator_checks_bindings_and_component_references(self):
        project = Project()
        project.bindings = [
            {
                "component_id": "missing-component",
                "property_name": "value",
                "tag_id": "plant.temperature",
                "update_rate": 0,
                "deadband": -1,
            }
        ]
        errors = validate_project(project)
        self.assertIn("Binding 1 references an unknown component", errors)
        self.assertIn("Binding 1 update_rate must be a finite positive number", errors)
        self.assertIn("Binding 1 deadband must be a finite non-negative number", errors)

    def test_project_validator_checks_alarm_workflow_and_event_records(self):
        project = Project()
        project.alarms = [
            {
                "alarm_id": "duplicate",
                "name": "Alarm",
                "message": "Alarm message",
                "source_tag": "plant.temperature",
                "priority": 5,
            },
            {
                "alarm_id": "duplicate",
                "name": "Alarm",
                "message": "Alarm message",
                "source_tag": "plant.temperature",
                "priority": 2,
            },
        ]
        project.workflows = [
            {"workflow_id": "startup", "name": "Startup", "nodes": [None]}
        ]
        project.events = [
            {
                "component_id": "unknown-component",
                "event_name": "",
                "function_name": "",
            }
        ]
        errors = validate_project(project)
        self.assertIn("Alarm duplicate priority must be an integer from 1 to 4", errors)
        self.assertIn("Duplicate alarm ID: duplicate", errors)
        self.assertIn("Workflow startup node 1 must be an object", errors)
        self.assertIn("Event assignment 1 references an unknown component", errors)
        self.assertIn("Event assignment 1 is missing a function name", errors)

    def test_cli_package_and_verify(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project_file = root / "example.tksp"
            Project().save(project_file)
            package = root / "package"
            runtime = root / "dist" / "application.py"
            with redirect_stdout(StringIO()):
                self.assertEqual(run_cli(["export", str(project_file), "-o", str(runtime)]), 0)
                self.assertEqual(run_cli(["package", str(project_file), "-o", str(package)]), 0)
                self.assertEqual(run_cli(["verify-package", str(package)]), 0)
                self.assertEqual(run_cli(["archive", str(project_file), "-o",
                                          str(root / "package.tar.gz")]), 0)
            compile(runtime.read_text(encoding="utf-8"), str(runtime), "exec")
            self.assertTrue((root / "package.tar.gz").is_file())

    def test_runtime_export_preserves_screen_membership_and_switching(self):
        project = Project()
        home = {
            "id": "home-label", "type": "Label", "name": "Home",
            "x": 0, "y": 0, "w": 100, "h": 30,
            "props": {"text": "HOME ONLY", "visible": True},
        }
        alarm = {
            "id": "alarm-label", "type": "Label", "name": "Alarms",
            "x": 0, "y": 0, "w": 100, "h": 30,
            "props": {"text": "ALARM ONLY", "visible": True},
        }
        checkbox = {
            "id": "alarm-checkbox", "type": "Checkbox", "name": "Acknowledge",
            "x": 10, "y": 35, "w": 120, "h": 30,
            "props": {"text": "Acknowledge", "checked": False, "visible": True},
        }
        project.components = [home, alarm, checkbox]
        project.screens = [
            {
                "screen_id": "screen-home",
                "name": "Home",
                "parent_id": None,
                "components": [home],
            },
            {
                "screen_id": "screen-alarms",
                "name": "Alarms",
                "parent_id": "screen-home",
                "components": ["alarm-label", "alarm-checkbox"],
            },
        ]
        screens = build_runtime_screens(project)
        self.assertEqual([[component["id"] for component in screen["components"]]
                          for screen in screens],
                         [["home-label"], ["alarm-label", "alarm-checkbox"]])
        self.assertEqual(screens[1]["parent_id"], "screen-home")

        class FakeRoot:
            def __init__(self):
                self.children = []
            def title(self, value): pass
            def geometry(self, value): pass
            def configure(self, **kwargs): pass

        class FakeWidget:
            def __init__(self, parent, **kwargs):
                self.parent = parent
                self.kwargs = kwargs
                self.children = []
                parent.children.append(self)
            def pack(self, **kwargs): pass
            def destroy(self):
                if self in self.parent.children:
                    self.parent.children.remove(self)
            def winfo_children(self):
                return self.children

        class FakeButton(FakeWidget):
            instances = []
            def __init__(self, parent, **kwargs):
                super().__init__(parent, **kwargs)
                self.instances.append(self)

        class FakeCanvas(FakeWidget):
            instance = None
            def __init__(self, parent, **kwargs):
                super().__init__(parent, **kwargs)
                self.texts = []
                self.rectangles = []
                self.bindings = {}
                type(self).instance = self
            def delete(self, tag):
                self.texts.clear()
                self.rectangles.clear()
            def create_text(self, *args, **kwargs): self.texts.append(kwargs.get("text"))
            def create_rectangle(self, *args, **kwargs): self.rectangles.append(kwargs)
            def create_oval(self, *args, **kwargs): pass
            def create_line(self, *args, **kwargs): pass
            def create_polygon(self, *args, **kwargs): pass
            def bind(self, sequence, callback): self.bindings[sequence] = callback

        tkinter_stub = SimpleNamespace(
            Tk=FakeRoot, Frame=FakeWidget, Button=FakeButton, Canvas=FakeCanvas,
            simpledialog=SimpleNamespace(askstring=lambda *args, **kwargs: None),
        )
        namespace = {"__name__": "generated_runtime_test"}
        with patch.dict("sys.modules", {"tkinter": tkinter_stub}):
            exec(compile(render_runtime(project), "<generated-runtime>", "exec"), namespace)
            app = namespace["ExportedApp"]()
        self.assertEqual(FakeCanvas.instance.texts, ["HOME ONLY"])
        FakeButton.instances[1].kwargs["command"]()
        self.assertEqual(FakeCanvas.instance.texts, ["ALARM ONLY", "Acknowledge"])
        FakeCanvas.instance.bindings["<Button-1>"](SimpleNamespace(x=20, y=45))
        self.assertIn(
            "#2563eb",
            [rectangle.get("fill") for rectangle in FakeCanvas.instance.rectangles],
        )
        self.assertFalse(checkbox["props"]["checked"])
        FakeButton.instances[0].kwargs["command"]()
        self.assertEqual(FakeCanvas.instance.texts, ["HOME ONLY"])
        FakeButton.instances[1].kwargs["command"]()
        self.assertEqual(FakeCanvas.instance.texts, ["ALARM ONLY", "Acknowledge"])

    def test_runtime_preview_renders_only_the_selected_screen(self):
        project = Project()
        home = {
            "id": "home-label", "type": "Label", "name": "Home",
            "x": 0, "y": 0, "w": 100, "h": 30,
            "props": {"text": "HOME ONLY", "visible": True},
        }
        alarm = {
            "id": "alarm-label", "type": "Label", "name": "Alarms",
            "x": 0, "y": 0, "w": 100, "h": 30,
            "props": {"text": "ALARM ONLY", "visible": True},
        }
        checkbox = {
            "id": "alarm-checkbox", "type": "Checkbox", "name": "Acknowledge",
            "x": 10, "y": 35, "w": 120, "h": 30,
            "props": {"text": "Acknowledge", "checked": False, "visible": True},
        }
        project.components = [home, alarm, checkbox]
        project.screens = [
            {"screen_id": "home", "name": "Home", "parent_id": None,
             "components": ["home-label"]},
            {"screen_id": "alarms", "name": "Alarms", "parent_id": "home",
             "components": ["alarm-label", "alarm-checkbox"]},
        ]

        class FakeWidget:
            def __init__(self, parent=None, **kwargs):
                self.parent = parent
                self.kwargs = kwargs
                self.children = []
                if isinstance(parent, FakeWidget):
                    parent.children.append(self)
            def pack(self, **kwargs): pass
            def destroy(self):
                if self.parent and self in self.parent.children:
                    self.parent.children.remove(self)
            def winfo_children(self): return self.children

        class FakeToplevel(FakeWidget):
            def title(self, value): pass
            def geometry(self, value): pass
            def configure(self, **kwargs): pass

        class FakeCanvas(FakeWidget):
            instance = None
            def __init__(self, parent, **kwargs):
                super().__init__(parent, **kwargs)
                self.texts = []
                self.rectangles = []
                self.bindings = {}
                type(self).instance = self
            def delete(self, tag):
                self.texts.clear()
                self.rectangles.clear()
            def create_text(self, *args, **kwargs): self.texts.append(kwargs.get("text"))
            def create_rectangle(self, *args, **kwargs): self.rectangles.append(kwargs)
            def bind(self, sequence, callback): self.bindings[sequence] = callback
            def __getattr__(self, name):
                if name.startswith("create_"):
                    return lambda *args, **kwargs: None
                raise AttributeError(name)

        class FakeButton(FakeWidget):
            instances = []
            def __init__(self, parent, **kwargs):
                super().__init__(parent, **kwargs)
                self.instances.append(self)

        window = DesignerWindow.__new__(DesignerWindow)
        window.project = project
        window.log_status = lambda message: None
        with (
            patch("runtime.runtime_engine.RuntimeEngine") as runtime_engine,
            patch("designer.designer_window.tk.Toplevel", FakeToplevel),
            patch("designer.designer_window.tk.Frame", FakeWidget),
            patch("designer.designer_window.tk.Canvas", FakeCanvas),
            patch("designer.designer_window.tk.Button", FakeButton),
        ):
            runtime_engine.return_value.start.return_value = []
            window.preview_project()
            self.assertEqual(FakeCanvas.instance.texts, ["HOME ONLY"])
            FakeButton.instances[1].kwargs["command"]()
            self.assertEqual(FakeCanvas.instance.texts, ["ALARM ONLY", "Acknowledge"])
            FakeCanvas.instance.bindings["<Button-1>"](SimpleNamespace(x=20, y=45))
            self.assertIn(
                "#2563eb",
                [rectangle.get("fill") for rectangle in FakeCanvas.instance.rectangles],
            )
            self.assertFalse(checkbox["props"]["checked"])
            FakeButton.instances[0].kwargs["command"]()
            self.assertEqual(FakeCanvas.instance.texts, ["HOME ONLY"])

    def test_palette_components_have_distinct_canvas_previews(self):
        class FakeCanvas:
            def __init__(self):
                self.calls = []
            def __getattr__(self, name):
                if name.startswith("create_"):
                    return lambda *args, **kwargs: self.calls.append(name)
                raise AttributeError(name)

        expected_primitive = {
            "Checkbox": "create_line",
            "Combobox": "create_polygon",
            "Progressbar": "create_rectangle",
            "Slider": "create_line",
            "Notebook": "create_line",
            "Scrollable Frame": "create_line",
            "Table": "create_text",
            "Listbox": "create_text",
            "Valve": "create_polygon",
            "Pipe": "create_line",
            "Conveyor": "create_oval",
            "Sensor": "create_arc",
        }
        window = DesignerWindow.__new__(DesignerWindow)
        window.zoom = 1
        window.selected_id = None
        for component_type, primitive in expected_primitive.items():
            with self.subTest(component_type=component_type):
                canvas = FakeCanvas()
                component = standard_component_registry().create(
                    component_type, f"test-{component_type}",
                )
                if component_type == "Checkbox":
                    component["props"]["checked"] = True
                window._render_component(component, 0, 0, canvas=canvas)
                self.assertIn(primitive, canvas.calls)

    def test_binding_assignment_shape_persists(self):
        project = Project()
        project.bindings.append({
            "component_id": "gauge",
            "property_name": "value",
            "tag_id": "plant.temperature",
            "read_only": True,
            "update_rate": 0.1,
            "deadband": 0.5,
        })
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "binding.tksp"
            project.save(path)
            loaded = Project.load(path)
            binding = loaded.bindings[0]
            self.assertEqual(binding["tag_id"], "plant.temperature")
            self.assertTrue(binding["read_only"])

    def test_plugin_registry_factory(self):
        registry = PluginRegistry()
        registry.register("counter", "component", lambda start=0: {"value": start},
                          {"display_name": "Counter"})
        plugin = registry.create("counter", start=5)
        self.assertEqual(plugin["value"], 5)
        self.assertIn("counter", registry.list_plugins("component"))
        with self.assertRaises(KeyError):
            registry.get("missing")

    def test_account_lockout_and_unlock(self):
        auth = AuthenticationEngine(max_failed_attempts=2, lockout_seconds=60)
        auth.add_operator("engineer", "secret")
        self.assertIsNone(auth.authenticate("engineer", "wrong"))
        self.assertIsNone(auth.authenticate("engineer", "wrong"))
        self.assertIsNone(auth.authenticate("engineer", "secret"))
        self.assertTrue(auth.unlock("engineer"))
        self.assertIsNotNone(auth.authenticate("engineer", "secret"))

    def test_mfa_recovery_code_consumed_once(self):
        auth = AuthenticationEngine()
        auth.add_operator("engineer", "secret")
        auth.configure_mfa("engineer", "123456", {"recover-1"})
        self.assertTrue(auth.verify_mfa("engineer", "123456"))
        self.assertTrue(auth.verify_mfa("engineer", "recover-1"))
        self.assertFalse(auth.verify_mfa("engineer", "recover-1"))

    def test_display_manager_assignments(self):
        manager = DisplayManager()
        manager.add_monitor(Monitor("primary", 0, 0, 1920, 1080, True))
        manager.assign_station("main", "primary")
        monitor = manager.station_monitor("main")
        self.assertEqual(monitor.width, 1920)
        with self.assertRaises(KeyError):
            manager.assign_station("main", "missing")

    def test_display_wall_configuration(self):
        wall = DisplayWall("wall-1", "Operations Wall")
        wall.add_panel(WallPanel("overview", "Main Screen", 0, 0, 960, 540))
        wall.add_panel(WallPanel("alarms", "Alarm Screen", 960, 0, 960, 540))
        self.assertEqual(len(wall.panels), 2)
        self.assertTrue(wall.remove_panel("alarms"))

    def test_deployment_archive_contains_project(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            unrelated = root / ".release-package"
            unrelated.mkdir()
            marker = unrelated / "keep.txt"
            marker.write_text("do not remove", encoding="utf-8")
            archive = create_deployment_archive(Project(), root / "release.tar.gz")
            self.assertTrue(archive.is_file())
            self.assertEqual(marker.read_text(encoding="utf-8"), "do not remove")
            self.assertEqual(list(root.glob(".release-package-*")), [])
            with tarfile.open(archive, "r:gz") as tar:
                names = tar.getnames()
                self.assertTrue(any(name.endswith("project.tksp") for name in names))

    def test_failed_archive_build_preserves_existing_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "release.tar.gz"
            archive.write_bytes(b"previous archive")
            with patch("core.project_packager.package_project", side_effect=OSError("build failed")):
                with self.assertRaisesRegex(OSError, "build failed"):
                    create_deployment_archive(Project(), archive)
            self.assertEqual(archive.read_bytes(), b"previous archive")
            self.assertEqual(list(Path(directory).glob(".release-package-*")), [])

    def test_layout_profile_resolution(self):
        config = LayoutConfig(minimum_width=100, minimum_height=50)
        x, y, width, height = resolve_position(
            20, 30, 200, 100, 800, 600, config
        )
        self.assertEqual((x, y, width, height), (20, 30, 200, 100))

    def test_grid_layout_produces_positions(self):
        positions = grid_layout(5, 800, 600, columns=3, gap=10)
        self.assertEqual(len(positions), 5)
        self.assertTrue(all(width > 0 and height > 0 for _, _, width, height in positions))

    def test_component_event_validation(self):
        event = ComponentEvent("Click", "start_motor", debounce_ms=100)
        self.assertEqual(event.validate(), [])
        event.debounce_ms = -1
        self.assertTrue(event.validate())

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

    def test_checksum_manifest_rejects_unsafe_paths_and_invalid_shapes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            outside = Path(directory) / "outside.txt"
            outside.write_text("outside package", encoding="utf-8")
            (root / "checksums.json").write_text(
                json.dumps({"../outside.txt": file_checksum(outside)}),
                encoding="utf-8",
            )
            self.assertIn("Unsafe checksum path: ../outside.txt",
                          verify_checksum_manifest(root))

            (root / "checksums.json").write_text("[]", encoding="utf-8")
            self.assertEqual(
                verify_checksum_manifest(root),
                ["Invalid checksums.json: expected an object"],
            )

    def test_checksum_manifest_requires_all_files_and_valid_digests(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "project.txt").write_text("test", encoding="utf-8")
            write_checksum_manifest(root)
            (root / "unlisted.txt").write_text("extra", encoding="utf-8")
            self.assertIn(
                "Missing checksum entry: unlisted.txt",
                verify_checksum_manifest(root),
            )

            (root / "checksums.json").write_text(
                json.dumps({"project.txt": "not-a-sha256"}),
                encoding="utf-8",
            )
            errors = verify_checksum_manifest(root)
            self.assertIn("Invalid checksum value: project.txt", errors)
            self.assertIn("Missing checksum entry: unlisted.txt", errors)

    def test_checksum_manifest_rejects_symlinked_package_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            outside = Path(directory) / "outside.txt"
            outside.write_text("outside package", encoding="utf-8")
            (root / "linked.txt").symlink_to(outside)
            with self.assertRaisesRegex(ValueError, "Package contains a symlink"):
                write_checksum_manifest(root)

            (root / "checksums.json").write_text(
                json.dumps({"linked.txt": file_checksum(outside)}),
                encoding="utf-8",
            )
            self.assertIn(
                "Unsafe checksum path: linked.txt",
                verify_checksum_manifest(root),
            )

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
            staged = root / "staged"
            staged.mkdir()
            (staged / "old-file.txt").write_text("old deployment", encoding="utf-8")
            manager.stage(package, staged)
            self.assertTrue((staged / "project.tksp").is_file())
            self.assertFalse((staged / "old-file.txt").exists())

    def test_deployment_staging_rejects_source_overlap(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / "release"
            package_project(Project(), package)
            manager = DeploymentManager()
            for destination in (package, root, package / "nested-stage"):
                with self.subTest(destination=destination):
                    with self.assertRaisesRegex(ValueError, "must not contain one another"):
                        manager.stage(package, destination)
            self.assertTrue((package / "project.tksp").is_file())

    def test_failed_stage_copy_preserves_existing_destination(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / "release"
            package_project(Project(), package)
            destination = root / "staged"
            destination.mkdir()
            marker = destination / "keep.txt"
            marker.write_text("existing stage", encoding="utf-8")
            manager = DeploymentManager()
            with patch("core.deployment.shutil.copytree", side_effect=OSError("copy failed")):
                with self.assertRaisesRegex(OSError, "copy failed"):
                    manager.stage(package, destination)
            self.assertEqual(marker.read_text(encoding="utf-8"), "existing stage")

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

    def test_layout_and_events_persist(self):
        project = Project()
        project.events.append({
            "component_id": "gauge",
            "event_name": "Click",
            "function_name": "open_details",
        })
        project.layout_profiles["Custom"] = {"width": 1366, "height": 768}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "layout.tksp"
            project.save(path)
            loaded = Project.load(path)
            self.assertEqual(loaded.events[0]["function_name"], "open_details")
            self.assertEqual(loaded.layout_profiles["Custom"]["width"], 1366)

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
        self.assertEqual(migrated["schema_version"], 2)
        self.assertEqual(migrated["components"], [])
        self.assertIn("screens", migrated)
        self.assertTrue(migrated["screens"][0]["screen_id"])
        self.assertIsNone(migrated["screens"][0]["parent_id"])

    def test_runtime_export_is_syntactically_valid(self):
        project = Project()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "exported.py"
            export_runtime(project, path)
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
            self.assertIn("class ExportedApp", render_runtime(project))


class IntegrationTests(unittest.TestCase):
    def test_workflow_conditional_and_cancellation(self):
        workflow = WorkflowEngine()
        calls = []
        workflow.register_action("set-ready", lambda: calls.append("ready") or "ready")
        workflow.add_workflow(Workflow(
            "startup",
            "Startup",
            nodes=[
                {"type": "If", "condition": True, "action": "set-ready"},
                {"type": "If", "condition": False, "action": "set-ready"},
            ],
        ))
        self.assertEqual(workflow.start("startup"), ["ready"])
        workflow.stop("startup")
        self.assertEqual(workflow.workflows["startup"].state, "STOPPED")

    def test_local_mqtt_adapter_publish_subscribe(self):
        broker = LocalMqttBroker()
        adapter = MqttAdapter(ConnectionInfo("mqtt-test", "MQTT"), broker)
        received = []
        self.assertTrue(adapter.connect())
        adapter.subscribe("plant/status", lambda topic, value: received.append((topic, value)))
        self.assertTrue(adapter.write("plant/status", "running"))
        self.assertEqual(received, [("plant/status", "running")])
        adapter.disconnect()

    def test_http_adapter_get_and_put(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                body = json.dumps({"value": 73}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_PUT(self):
                length = int(self.headers.get("Content-Length", "0"))
                self.rfile.read(length)
                self.send_response(204)
                self.end_headers()

            def log_message(self, format, *args):
                return

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            port = server.server_address[1]
            adapter = HttpAdapter(ConnectionInfo("http-test", "HTTP",
                                                 f"http://127.0.0.1:{port}"))
            self.assertTrue(adapter.connect())
            self.assertEqual(adapter.read("tag"), {"value": 73})
            self.assertTrue(adapter.write("tag", {"value": 74}))
        finally:
            server.shutdown()
            server.server_close()

    def test_retry_policy_runs_bounded_attempts(self):
        attempts = []
        policy = RetryPolicy(attempts=3, delay_seconds=0)
        with self.assertRaises(RuntimeError):
            policy.run(lambda: attempts.append(1) or (_ for _ in ()).throw(RuntimeError("fail")))
        self.assertEqual(len(attempts), 3)

    def test_optional_serial_adapter_fails_safely(self):
        adapter = SerialAdapter(ConnectionInfo("serial-test", "Serial", "missing-port"))
        with self.assertRaises(RuntimeError):
            adapter.connect()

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
