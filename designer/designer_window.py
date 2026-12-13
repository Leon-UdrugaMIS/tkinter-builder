"""Main Tkinter Studio designer window."""

from __future__ import annotations

import copy
import json
import os
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from pathlib import Path

from core.project import Project
from core.settings_store import SettingsStore
from components.component_registry import standard_component_registry
from core.recent_projects import RecentProjects


PALETTE = [
    ("STANDARD", ["Label", "Button", "Entry", "Checkbox", "Combobox", "Progressbar", "Slider"]),
    ("CONTAINERS", ["Frame", "Panel", "Notebook", "Scrollable Frame"]),
    ("DATA", ["Table", "Listbox", "Cartesian Graph", "Line Graph", "Trend"]),
    ("INDICATORS", ["Indicator", "RGB Indicator", "Gauge", "Linear Gauge"]),
    ("ALARM", ["Annunciator", "Alarm Table"]),
    ("INDUSTRY", ["Motor", "Pump", "Valve", "Tank", "Pipe", "Conveyor", "Sensor"]),
]


def clamp_window_position(
    x: int,
    y: int,
    width: int,
    height: int,
    screen_width: int,
    screen_height: int,
) -> tuple[int, int]:
    return (
        min(max(x, 0), max(0, screen_width - width)),
        min(max(y, 0), max(0, screen_height - height)),
    )


class DesignerWindow(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Tkinter Studio — Industrial HMI")
        self.geometry("1500x920")
        self.minsize(1180, 720)
        self.configure(bg="#090e18")

        self.project = Project()
        self.selected_id: str | None = "gauge"
        self.undo_stack: list[dict] = []
        self.redo_stack: list[dict] = []
        self.zoom = 1.0
        self.grid_visible = True
        self.drag_data: dict | None = None
        self.palette_filter = ""
        self.clipboard: dict | None = None
        self.settings = SettingsStore()
        self.recent_projects = RecentProjects()
        saved = self.settings.load()
        saved_geometry = saved.get("geometry")
        if isinstance(saved_geometry, str):
            self.geometry(saved_geometry)
        self.component_registry = standard_component_registry()
        self.active_screen = "Main Screen"
        self.active_screen_id = self.project.screens[0]["screen_id"]
        self.screen_selection: dict[str | None, str] = {}
        self.active_screen_path: list[str] = []
        self.bind("<Control-s>", lambda event: self.save_project())
        self.bind("<Control-z>", lambda event: self.undo())
        self.bind("<Control-y>", lambda event: self.redo())
        self.bind("<Control-c>", lambda event: self.copy_selected())
        self.bind("<Control-v>", lambda event: self.paste_selected())
        self.bind("<Delete>", lambda event: self.delete_selected())
        self.protocol("WM_DELETE_WINDOW", self.close_application)

        self._configure_styles()
        self._build_menu()
        self._build_layout()
        self._record_initial_state()
        self._refresh_all()
        if hasattr(self, "layout_profile"):
            self.layout_profile.bind("<<ComboboxSelected>>", self._layout_profile_changed)
        self._ensure_window_visible()

    def _ensure_window_visible(self) -> None:
        self.update_idletasks()
        x, y = clamp_window_position(
            self.winfo_x(),
            self.winfo_y(),
            self.winfo_width(),
            self.winfo_height(),
            self.winfo_screenwidth(),
            self.winfo_screenheight(),
        )
        if (x, y) != (self.winfo_x(), self.winfo_y()):
            self.geometry(f"+{x}+{y}")

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background="#111827", foreground="#e5e7eb", font=("Segoe UI", 10))
        style.configure("TFrame", background="#111827")
        style.configure("TLabel", background="#111827", foreground="#cbd5e1")
        style.configure("TNotebook", background="#111827", borderwidth=0)
        style.configure("TNotebook.Tab", background="#1f2937", foreground="#94a3b8", padding=(12, 7))
        style.map("TNotebook.Tab", background=[("selected", "#334155")], foreground=[("selected", "#f8fafc")])
        style.configure("Tool.TButton", background="#1f2937", foreground="#e5e7eb", padding=6)
        style.configure("Primary.TButton", background="#2563eb", foreground="#ffffff", padding=7)
        style.configure("Dark.TEntry", fieldbackground="#0f172a", foreground="#e5e7eb", insertcolor="#e5e7eb")
        style.configure("Dark.TCombobox", fieldbackground="#0f172a", foreground="#e5e7eb")

    def _build_menu(self) -> None:
        menubar = tk.Menu(self, bg="#111827", fg="#e5e7eb", activebackground="#334155", activeforeground="#ffffff")
        menus = {
            "File": [("New Project", self.new_project), ("Open Project...", self.open_project),
                     ("Save Project", self.save_project), ("Save Project As...", self.save_project_as),
                     ("Export Runtime...", self.export_runtime),
                     ("Create Backup...", self.create_project_backup),
                     ("Create Deployment Archive...", self.create_deployment_archive)],
            "Edit": [("Undo", self.undo), ("Redo", self.redo), ("Duplicate", self.duplicate_selected),
                     ("Delete", self.delete_selected)],
            "View": [("Toggle Grid", self.toggle_grid), ("Zoom In", lambda: self.set_zoom(0.1)),
                     ("Zoom Out", lambda: self.set_zoom(-0.1))],
            "Insert": [],
            "Project": [("Preview", self.preview_project), ("Run Runtime", self.preview_project)],
            "Runtime": [("Start Simulation", self.preview_project), ("Stop", self.log_status)],
            "Tools": [("Validate Project", self.validate_project),
                      ("Tag Browser", self.show_tag_browser),
                      ("Alarm Dashboard", self.show_alarm_dashboard),
                      ("Stations", self.show_station_manager),
                      ("Connection Health", self.show_connection_health),
                      ("Runtime Diagnostics", self.show_runtime_diagnostics)],
            "Help": [("Documentation", self.show_help), ("About", self.show_about)],
        }
        for title, items in menus.items():
            menu = tk.Menu(menubar, tearoff=0, bg="#111827", fg="#e5e7eb", activebackground="#334155")
            for label, command in items:
                menu.add_command(label=label, command=command)
            if not items:
                menu.add_command(label="Component", command=lambda: self.log_status("Use the component palette"))
            menubar.add_cascade(label=title, menu=menu)
        self.config(menu=menubar)

    def _build_layout(self) -> None:
        toolbar = tk.Frame(self, bg="#111827", height=48)
        toolbar.pack(side="top", fill="x")
        toolbar.pack_propagate(False)
        brand = tk.Label(toolbar, text="◆  TKINTER STUDIO", bg="#111827", fg="#60a5fa",
                         font=("Segoe UI", 11, "bold"), padx=12)
        brand.pack(side="left")
        ttk.Separator(toolbar, orient="vertical").pack(side="left", fill="y", padx=8, pady=8)
        for text, command in [
            ("Save", self.save_project), ("Undo", self.undo), ("Redo", self.redo),
            ("Preview", self.preview_project), ("Export", self.export_runtime),
            ("Run", self.preview_project),
        ]:
            b = ttk.Button(toolbar, text=text, style="Tool.TButton", command=command)
            b.pack(side="left", padx=3, pady=7)

        workspace = tk.PanedWindow(self, orient="horizontal", bg="#090e18", sashwidth=5,
                                   sashrelief="flat", showhandle=False)
        workspace.pack(fill="both", expand=True)

        left = tk.Frame(workspace, bg="#111827", width=238)
        workspace.add(left, minsize=210)
        self._build_left(left)

        center = tk.Frame(workspace, bg="#090e18")
        workspace.add(center, minsize=500)
        self._build_center(center)

        right = tk.Frame(workspace, bg="#111827", width=292)
        workspace.add(right, minsize=250)
        self._build_right(right)

        status = tk.Frame(self, bg="#0c1220", height=26)
        status.pack(side="bottom", fill="x")
        status.pack_propagate(False)
        self.status_label = tk.Label(status, text="READY", bg="#0c1220", fg="#64748b",
                                     font=("Segoe UI", 9), anchor="w", padx=10)
        self.status_label.pack(side="left", fill="x", expand=True)
        self.zoom_label = tk.Label(status, text="100%", bg="#0c1220", fg="#64748b",
                                   font=("Segoe UI", 9), padx=12)
        self.zoom_label.pack(side="right")

    def _build_left(self, parent: tk.Frame) -> None:
        notebook = ttk.Notebook(parent)
        notebook.pack(fill="both", expand=True)

        palette = ttk.Frame(notebook)
        explorer = ttk.Frame(notebook)
        notebook.add(palette, text="Components")
        notebook.add(explorer, text="Hierarchy")

        search = ttk.Entry(palette, style="Dark.TEntry")
        search.pack(fill="x", padx=8, pady=8)
        search.insert(0, "Search components")
        search.bind("<FocusIn>", lambda e: search.delete(0, "end") if search.get() == "Search components" else None)
        search.bind("<KeyRelease>", lambda e: self._render_palette(palette, search.get()))

        self.palette_container = tk.Frame(palette, bg="#111827")
        self.palette_container.pack(fill="both", expand=True)
        self._render_palette(palette, "")

        tk.Label(explorer, text="PROJECT OBJECTS", bg="#111827", fg="#64748b",
                 font=("Segoe UI", 9, "bold"), anchor="w", padx=8).pack(fill="x", pady=(8, 4))
        self.tree = ttk.Treeview(explorer, show="tree", selectmode="browse")
        self.tree.pack(fill="both", expand=True, padx=6, pady=4)
        self.tree.bind("<<TreeviewSelect>>", self._tree_selected)

    def _render_palette(self, palette: ttk.Frame, query: str) -> None:
        for child in self.palette_container.winfo_children():
            child.destroy()
        q = query.lower().strip() if query != "Search components" else ""
        for category, items in PALETTE:
            filtered = [item for item in items if q in item.lower()]
            if not filtered:
                continue
            header = tk.Label(self.palette_container, text=category, bg="#111827", fg="#64748b",
                              font=("Segoe UI", 8, "bold"), anchor="w", padx=10)
            header.pack(fill="x", pady=(6, 2))
            grid = tk.Frame(self.palette_container, bg="#111827")
            grid.pack(fill="x", padx=6)
            for i, item in enumerate(filtered):
                b = tk.Button(grid, text=item, bg="#1f2937", fg="#dbeafe", relief="flat",
                              activebackground="#334155", activeforeground="#ffffff",
                              font=("Segoe UI", 9), height=2,
                              command=lambda name=item: self.add_component(name))
                b.grid(row=i // 2, column=i % 2, sticky="nsew", padx=3, pady=3)
            grid.columnconfigure(0, weight=1)
            grid.columnconfigure(1, weight=1)

    def _build_center(self, parent: tk.Frame) -> None:
        self.screen_tabs_container = tk.Frame(parent, bg="#111827")
        self.screen_tabs_container.pack(fill="x")
        self._refresh_screen_tabs()

        canvas_bar = tk.Frame(parent, bg="#090e18", height=34)
        canvas_bar.pack(fill="x")
        for label in ["DESIGN", "PREVIEW", "SIMULATION"]:
            tk.Label(canvas_bar, text=label, bg="#090e18",
                     fg="#60a5fa" if label == "DESIGN" else "#64748b",
                     font=("Segoe UI", 8, "bold"), padx=12).pack(side="left", pady=8)
        ttk.Label(canvas_bar, text="Profile:", background="#090e18",
                  foreground="#64748b").pack(side="right", padx=(0, 4), pady=6)
        self.layout_profile = ttk.Combobox(canvas_bar,
                                           values=("Compact", "Tablet", "Desktop", "Large"),
                                           state="readonly", width=10)
        self.layout_profile.set("Desktop")
        self.layout_profile.pack(side="right", padx=(0, 12), pady=6)

        viewport = tk.Frame(parent, bg="#090e18")
        viewport.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(viewport, bg="#090e18", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=18, pady=12)
        self.canvas.bind("<Button-1>", self._canvas_click)
        self.canvas.bind("<B1-Motion>", self._canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self._canvas_release)
        self.canvas.bind("<Configure>", lambda e: self._draw_canvas())

        bottom = ttk.Notebook(parent, height=150)
        bottom.pack(fill="x", side="bottom")
        console = ttk.Frame(bottom)
        bottom.add(console, text="Console")
        bottom.add(ttk.Frame(bottom), text="Validation")
        bottom.add(ttk.Frame(bottom), text="Logs")
        self.console = tk.Text(console, bg="#090e18", fg="#94a3b8", insertbackground="#94a3b8",
                               relief="flat", font=("Consolas", 9), height=7)
        self.console.pack(fill="both", expand=True)

    def _build_right(self, parent: tk.Frame) -> None:
        notebook = ttk.Notebook(parent)
        notebook.pack(fill="both", expand=True)
        properties = ttk.Frame(notebook)
        notebook.add(properties, text="Properties")
        events = ttk.Frame(notebook)
        notebook.add(events, text="Events")
        bindings = ttk.Frame(notebook)
        notebook.add(bindings, text="Bindings")

        tk.Label(properties, text="GENERAL", bg="#111827", fg="#64748b",
                 font=("Segoe UI", 9, "bold"), anchor="w", padx=10).pack(fill="x", pady=(8, 2))
        self.inspector = tk.Frame(properties, bg="#111827")
        self.inspector.pack(fill="x")

        tk.Label(events, text="COMPONENT EVENT", bg="#111827", fg="#64748b",
                 font=("Segoe UI", 9, "bold"), anchor="w", padx=10).pack(fill="x", pady=(8, 4))
        event_names = [
            "Click", "Double Click", "Change", "Submit", "Focus", "Blur",
            "Enter", "Leave", "Right Click", "Keyboard Shortcut", "Timer",
            "Tag Changed", "Alarm Activated", "Screen Opened", "Custom",
        ]
        self.event_name = ttk.Combobox(events, values=event_names, state="readonly",
                                       style="Dark.TCombobox")
        self.event_name.set("Click")
        self.event_name.pack(fill="x", padx=10, pady=4)
        tk.Label(events, text="BACKEND FUNCTION", bg="#111827", fg="#64748b",
                 anchor="w", padx=10).pack(fill="x", pady=(8, 2))
        self.event_function = ttk.Entry(events, style="Dark.TEntry")
        self.event_function.pack(fill="x", padx=10, pady=4)
        ttk.Button(events, text="Assign Event", style="Tool.TButton",
                   command=self.assign_selected_event).pack(fill="x", padx=10, pady=8)

        tk.Label(bindings, text="PROPERTY", bg="#111827", fg="#64748b",
                 anchor="w", padx=10).pack(fill="x", pady=(8, 2))
        self.binding_property = ttk.Combobox(bindings, values=("value", "text", "state", "visible", "enabled"),
                                             state="readonly", style="Dark.TCombobox")
        self.binding_property.set("value")
        self.binding_property.pack(fill="x", padx=10, pady=4)
        tk.Label(bindings, text="TAG", bg="#111827", fg="#64748b",
                 anchor="w", padx=10).pack(fill="x", pady=(8, 2))
        self.binding_tag = ttk.Entry(bindings, style="Dark.TEntry")
        self.binding_tag.pack(fill="x", padx=10, pady=4)
        ttk.Button(bindings, text="Assign Binding", style="Tool.TButton",
                   command=self.assign_selected_binding).pack(fill="x", padx=10, pady=8)

    def _record_initial_state(self) -> None:
        self.undo_stack = []
        self.redo_stack = []

    def _snapshot_before_change(self) -> None:
        state = copy.deepcopy(self.project.snapshot())
        if not self.undo_stack or self.undo_stack[-1] != state:
            self.undo_stack.append(state)
            if len(self.undo_stack) > 100:
                self.undo_stack.pop(0)
        self.redo_stack.clear()

    def _refresh_all(self) -> None:
        if hasattr(self, "screen_tabs_container"):
            self._refresh_screen_tabs()
        self._refresh_tree()
        self._refresh_inspector()
        self._draw_canvas()

    def _refresh_screen_tabs(self) -> None:
        if not hasattr(self, "screen_tabs_container"):
            return
        for child in self.screen_tabs_container.winfo_children():
            child.destroy()

        self.active_screen_path = []
        roots = [
            screen for screen in self.project.screens
            if isinstance(screen, dict) and screen.get("parent_id") is None
        ]
        root_row = tk.Frame(self.screen_tabs_container, bg="#111827")
        root_row.pack(fill="x")
        selected_root_id = self.screen_selection.get(None)
        root_ids = {screen["screen_id"] for screen in roots}
        if selected_root_id not in root_ids and roots:
            selected_root_id = roots[0]["screen_id"]
        for screen in roots:
            selected = screen["screen_id"] == selected_root_id
            tk.Button(
                root_row,
                text=screen.get("name", "Untitled"),
                bg="#334155" if selected else "#1f2937",
                fg="#f8fafc" if selected else "#94a3b8",
                activebackground="#334155",
                activeforeground="#ffffff",
                relief="flat",
                padx=12,
                pady=6,
                command=lambda screen_id=screen["screen_id"]:
                self._select_screen(None, screen_id),
            ).pack(side="left", padx=(2, 0), pady=2)
        if selected_root_id is not None:
            self.screen_selection[None] = selected_root_id
        branch_path = [selected_root_id] if selected_root_id is not None else []
        ttk.Button(
            root_row,
            text="+ Main Tab",
            command=lambda: self._add_screen_tab(None, 0),
        ).pack(side="right", padx=(6, 2), pady=2)

        parent_id = selected_root_id
        depth = 1
        while parent_id is not None:
            children = [
                screen for screen in self.project.screens
                if isinstance(screen, dict) and screen.get("parent_id") == parent_id
            ]
            row = tk.Frame(self.screen_tabs_container, bg="#111827")
            row.pack(fill="x")
            selected_child_id = self.screen_selection.get(parent_id)
            child_ids = {screen["screen_id"] for screen in children}
            if selected_child_id not in child_ids:
                self.screen_selection.pop(parent_id, None)
                selected_child_id = None
            for screen in children:
                selected = screen["screen_id"] == self.active_screen_id
                tk.Button(
                    row,
                    text=screen.get("name", "Untitled"),
                    bg="#334155" if selected else "#1f2937",
                    fg="#f8fafc" if selected else "#94a3b8",
                    activebackground="#334155",
                    activeforeground="#ffffff",
                    relief="flat",
                    padx=12,
                    pady=6,
                    command=lambda owner_id=parent_id, child_id=screen["screen_id"]:
                    self._select_screen(owner_id, child_id),
                ).pack(side="left", padx=(2, 0), pady=2)
            ttk.Button(
                row,
                text="+ Subtab",
                command=lambda owner_id=parent_id, level=depth:
                self._add_screen_tab(owner_id, level),
            ).pack(side="left", padx=(6, 2), pady=2)

            if selected_child_id is None:
                break
            branch_path.append(selected_child_id)
            parent_id = selected_child_id
            depth += 1
        if branch_path:
            if self.active_screen_id not in branch_path:
                self.active_screen_id = branch_path[-1]
            active_index = branch_path.index(self.active_screen_id)
            self.active_screen_path = branch_path[:active_index + 1]
            active_screen = next(
                screen for screen in self.project.screens
                if screen.get("screen_id") == self.active_screen_id
            )
            self.active_screen = active_screen.get("name", "Untitled")

    def _select_screen(self, parent_id: str | None, screen_id: str) -> None:
        screen = next(
            (item for item in self.project.screens
             if isinstance(item, dict)
             and item.get("screen_id") == screen_id
             and item.get("parent_id") == parent_id),
            None,
        )
        if screen is None:
            return
        if self.screen_selection.get(parent_id) == screen_id:
            if self.__dict__.get("active_screen_id", screen_id) == screen_id:
                return
            self.active_screen_id = screen_id
            self.selected_id = None
            self._refresh_all()
            return
        self.screen_selection[parent_id] = screen_id
        self.active_screen_id = screen_id
        if parent_id is None:
            visited = {screen_id}
            while True:
                child_id = self.screen_selection.get(self.active_screen_id)
                child = next(
                    (item for item in self.project.screens
                     if isinstance(item, dict)
                     and item.get("screen_id") == child_id
                     and item.get("parent_id") == self.active_screen_id),
                    None,
                )
                if child is None or child_id in visited:
                    break
                self.active_screen_id = child_id
                visited.add(child_id)
        self.selected_id = None
        self._refresh_all()

    def _add_screen_tab(self, parent_id: str | None, depth: int) -> None:
        siblings = [
            screen for screen in self.project.screens
            if isinstance(screen, dict) and screen.get("parent_id") == parent_id
        ]
        if parent_id is None:
            prefix = "Main Tab"
        elif depth == 1:
            prefix = "Subtab"
        elif depth == 2:
            prefix = "Sub-subtab"
        else:
            prefix = f"Level {depth + 1} Tab"
        name = f"{prefix} {len(siblings) + 1}"
        self._snapshot_before_change()
        screen = self.project.add_screen(name, parent_id)
        self.screen_selection[parent_id] = screen["screen_id"]
        self.active_screen_id = screen["screen_id"]
        self.selected_id = None
        self._refresh_all()

    def _refresh_tree(self) -> None:
        if not hasattr(self, "tree"):
            return
        self.tree.delete(*self.tree.get_children())
        app = self.tree.insert("", "end", text="Application", open=True)
        screen = self.tree.insert(app, "end", text=self.active_screen, open=True)
        active_ids = self._active_component_ids()
        for component in self.project.components:
            if active_ids is not None and component["id"] not in active_ids:
                continue
            item = self.tree.insert(screen, "end", text=component["name"], tags=(component["id"],))
            if component["id"] == self.selected_id:
                self.tree.selection_set(item)

    def _tree_selected(self, event=None) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        tags = self.tree.item(selection[0], "tags")
        if tags:
            self.selected_id = tags[0]
            self._refresh_inspector()
            self._draw_canvas()

    def _get_selected(self) -> dict | None:
        return next((c for c in self.project.components if c["id"] == self.selected_id), None)

    def _active_component_ids(self) -> set[str] | None:
        for screen in self.project.screens:
            if screen.get("screen_id") == self.active_screen_id:
                components = screen.get("components", [])
                if isinstance(components, list):
                    ids = {item.get("id") if isinstance(item, dict) else item for item in components}
                    ids.discard(None)
                    return ids
        return None

    def _refresh_inspector(self) -> None:
        for child in self.inspector.winfo_children():
            child.destroy()
        component = self._get_selected()
        if not component:
            tk.Label(self.inspector, text="No component selected", bg="#111827",
                     fg="#64748b", anchor="w", padx=12).pack(fill="x", pady=12)
            return

        fields = [
            ("Name", "name", component["name"]),
            ("X", "x", component["x"]),
            ("Y", "y", component["y"]),
            ("Width", "w", component["w"]),
            ("Height", "h", component["h"]),
            ("Text", "text", component["props"].get("text", "")),
        ]
        for label, key, value in fields:
            row = tk.Frame(self.inspector, bg="#111827")
            row.pack(fill="x", padx=10, pady=3)
            tk.Label(row, text=label, bg="#111827", fg="#94a3b8", width=10,
                     anchor="w", font=("Segoe UI", 9)).pack(side="left")
            entry = ttk.Entry(row, style="Dark.TEntry")
            entry.insert(0, str(value))
            entry.pack(side="right", fill="x", expand=True)
            entry.bind("<FocusOut>", lambda e, k=key, c=component: self._apply_property(e.widget.get(), k, c))
            entry.bind("<Return>", lambda e, k=key, c=component: self._apply_property(e.widget.get(), k, c))

        tk.Label(self.inspector, text="APPEARANCE", bg="#111827", fg="#64748b",
                 font=("Segoe UI", 9, "bold"), anchor="w", padx=10).pack(fill="x", pady=(12, 4))
        for label, key in [("Text color", "text_color"), ("Background", "bg"), ("Border", "outline")]:
            row = tk.Frame(self.inspector, bg="#111827")
            row.pack(fill="x", padx=10, pady=3)
            tk.Label(row, text=label, bg="#111827", fg="#94a3b8", width=10,
                     anchor="w", font=("Segoe UI", 9)).pack(side="left")
            color = component["props"].get(key, "#334155")
            sample = tk.Canvas(row, width=34, height=22, bg="#111827", highlightthickness=0)
            sample.create_rectangle(2, 2, 32, 20, fill=color, outline="#64748b")
            sample.pack(side="right")

        behavior = tk.Frame(self.inspector, bg="#111827")
        behavior.pack(fill="x", padx=10, pady=10)
        behavior_keys = [
            ("Enabled", "enabled"), ("Visible", "visible"), ("Locked", "locked"),
            ("Clickable", "clickable"), ("Focusable", "focusable"),
            ("Read only", "read_only"), ("Double click", "double_clickable"),
        ]
        for index, (label, key) in enumerate(behavior_keys):
            var = tk.BooleanVar(value=component["props"].get(key, True))
            cb = tk.Checkbutton(behavior, text=label, variable=var, bg="#111827", fg="#cbd5e1",
                                selectcolor="#1f2937", activebackground="#111827",
                                activeforeground="#ffffff", command=lambda k=key, v=var, c=component:
                                self._set_prop(k, v.get(), c))
            cb.grid(row=index // 2, column=index % 2, sticky="w", padx=(0, 12), pady=3)

    def _apply_property(self, value: str, key: str, component: dict) -> None:
        self._snapshot_before_change()
        old = copy.deepcopy(component)
        try:
            if key in ("x", "y", "w", "h"):
                component[key] = max(0, int(value))
            elif key == "name":
                component["name"] = value
            elif key == "text":
                component["props"]["text"] = value
            else:
                return
        except ValueError:
            return
        if old != component:
            self._snapshot_before_change()
            self._refresh_all()

    def _set_prop(self, key: str, value: bool, component: dict) -> None:
        self._snapshot_before_change()
        component["props"][key] = value
        self._draw_canvas()

    def _draw_canvas(self) -> None:
        self.canvas.delete("all")
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        pw = int(self.project.width * self.zoom)
        ph = int(self.project.height * self.zoom)
        ox = max(18, (cw - pw) // 2)
        oy = max(18, (ch - ph) // 2)

        if self.grid_visible:
            step = 20
            for x in range(ox, ox + pw, step):
                self.canvas.create_line(x, oy, x, oy + ph, fill="#111827", width=1)
            for y in range(oy, oy + ph, step):
                self.canvas.create_line(ox, y, ox + pw, y, fill="#111827", width=1)

        self.canvas.create_rectangle(ox, oy, ox + pw, oy + ph, fill="#0d1524",
                                     outline="#334155", width=1)
        active_ids = self._active_component_ids()
        for component in self.project.components:
            if active_ids is not None and component["id"] not in active_ids:
                continue
            if component["props"].get("visible", True):
                self._render_component(component, ox, oy)

    def _render_component(
        self,
        c: dict,
        ox: int,
        oy: int,
        canvas: tk.Canvas | None = None,
        zoom: float | None = None,
        preview: bool = False,
    ) -> None:
        canvas = canvas if canvas is not None else self.canvas
        z = self.zoom if zoom is None else zoom
        x, y, w, h = (int(c["x"] * z + ox), int(c["y"] * z + oy),
                      int(c["w"] * z), int(c["h"] * z))
        typ = c["type"]
        props = c["props"]
        selected = not preview and c["id"] == self.selected_id
        enabled = props.get("enabled", True)

        if typ == "Notebook":
            canvas.create_rectangle(x, y, x + w, y + h, fill=props.get("bg", "#1e293b"),
                                    outline="#475569")
            tab_width = max(64, min(w // 3, 120))
            canvas.create_rectangle(x + 1, y + 1, x + tab_width, y + 29,
                                    fill="#334155", outline="#475569")
            canvas.create_text(x + tab_width // 2, y + 15,
                               text=props.get("text", "Page 1"), fill="#e2e8f0")
            canvas.create_line(x + tab_width, y + 29, x + w, y + 29, fill="#475569")
        elif typ == "Scrollable Frame":
            canvas.create_rectangle(x, y, x + w, y + h, fill=props.get("bg", "#1e293b"),
                                    outline="#475569")
            canvas.create_line(x + w - 12, y + 2, x + w - 12, y + h - 2,
                               fill="#334155", width=8)
            canvas.create_line(x + w - 12, y + 8, x + w - 12,
                               y + min(h - 8, max(24, h // 3)), fill="#64748b", width=8)
        elif typ in ("Panel", "Frame"):
            bg = props.get("bg", "#1e293b")
            canvas.create_rectangle(x, y, x + w, y + h, fill=bg,
                                    outline=props.get("outline", "#334155"), width=1)
        elif typ == "Label":
            color = props.get("text_color", "#cbd5e1")
            if not enabled:
                color = "#64748b"
            canvas.create_text(x + 8, y + h // 2, text=props.get("text", c["name"]),
                               fill=color, anchor="w",
                               font=("Segoe UI", max(8, int(props.get("font_size", 11) * z)),
                                     "bold" if props.get("bold") else "normal"))
        elif typ == "Button":
            bg = ("#1d4ed8" if props.get("pressed") else "#2563eb") if enabled else "#334155"
            canvas.create_rectangle(x, y, x + w, y + h, fill=bg, outline="#60a5fa")
            canvas.create_text(x + w // 2, y + h // 2, text=props.get("text", c["name"]),
                               fill="#ffffff", font=("Segoe UI", 10, "bold"))
        elif typ == "Entry":
            canvas.create_rectangle(x, y, x + w, y + h, fill="#111827", outline="#475569")
            canvas.create_text(x + 10, y + h // 2, text=props.get("text", c["name"]),
                               fill="#94a3b8", anchor="w")
        elif typ == "Checkbox":
            box_size = max(12, min(18, h - 10))
            box_y = y + (h - box_size) // 2
            canvas.create_rectangle(x + 6, box_y, x + 6 + box_size, box_y + box_size,
                                    fill="#2563eb" if props.get("checked") else "#111827",
                                    outline="#60a5fa" if enabled else "#475569")
            if props.get("checked"):
                canvas.create_line(x + 9, box_y + box_size // 2,
                                   x + 6 + box_size // 2, box_y + box_size - 4,
                                   x + box_size + 3, box_y + 4, fill="white", width=2)
            canvas.create_text(x + box_size + 14, y + h // 2,
                               text=props.get("text", c["name"]), fill="#cbd5e1", anchor="w")
        elif typ == "Combobox":
            canvas.create_rectangle(x, y, x + w, y + h, fill="#111827",
                                    outline="#475569" if enabled else "#334155")
            canvas.create_text(x + 10, y + h // 2, text=props.get("text", "Select an option"),
                               fill="#cbd5e1" if enabled else "#64748b", anchor="w")
            canvas.create_polygon(x + w - 20, y + h // 2 - 3,
                                  x + w - 10, y + h // 2 - 3,
                                  x + w - 15, y + h // 2 + 3,
                                  fill="#94a3b8", outline="")
        elif typ == "Progressbar":
            maximum = max(1, props.get("maximum", 100))
            progress = max(0, min(1, props.get("value", 0) / maximum))
            canvas.create_rectangle(x, y + h // 3, x + w, y + h * 2 // 3,
                                    fill="#1e293b", outline="#475569")
            canvas.create_rectangle(x + 1, y + h // 3 + 1,
                                    x + 1 + int((w - 2) * progress), y + h * 2 // 3 - 1,
                                    fill="#38bdf8", outline="")
        elif typ == "Slider":
            minimum = props.get("min", 0)
            maximum = max(minimum + 1, props.get("max", 100))
            value = max(minimum, min(maximum, props.get("value", minimum)))
            ratio = (value - minimum) / (maximum - minimum)
            track_y = y + h // 2
            thumb_x = x + 10 + int(max(0, w - 20) * ratio)
            canvas.create_line(x + 10, track_y, x + w - 10, track_y,
                               fill="#475569", width=4)
            canvas.create_line(x + 10, track_y, thumb_x, track_y,
                               fill="#38bdf8", width=4)
            canvas.create_oval(thumb_x - 7, track_y - 7, thumb_x + 7, track_y + 7,
                               fill="#e0f2fe", outline="#38bdf8", width=2)
        elif typ in ("Table", "Alarm Table"):
            canvas.create_rectangle(x, y, x + w, y + h, fill="#111827", outline="#475569")
            header_height = min(28, max(18, h // 4))
            canvas.create_rectangle(x + 1, y + 1, x + w - 1, y + header_height,
                                   fill="#1e3a5f", outline="")
            columns = ("Alarm" if typ == "Alarm Table" else "Name",
                       "Priority" if typ == "Alarm Table" else "Value")
            canvas.create_text(x + 8, y + header_height // 2, text=columns[0],
                               fill="#cbd5e1", anchor="w")
            canvas.create_text(x + w // 2, y + header_height // 2, text=columns[1],
                               fill="#cbd5e1", anchor="w")
            if h > header_height + 12:
                canvas.create_line(x, y + header_height + 1, x + w,
                                   y + header_height + 1, fill="#334155")
                canvas.create_text(x + 8, y + header_height + 14,
                                   text=props.get("text", c["name"]),
                                   fill="#94a3b8", anchor="w")
        elif typ == "Listbox":
            canvas.create_rectangle(x, y, x + w, y + h, fill="#111827", outline="#475569")
            row_height = max(18, min(24, h // 4))
            items = props.get("items", [props.get("text", c["name"]), "Item 2", "Item 3"])
            if not isinstance(items, list):
                items = [str(items)]
            selected_index = props.get("selected_index", 0)
            if not isinstance(selected_index, int):
                selected_index = 0
            for index, item in enumerate(items[:max(1, h // row_height)]):
                item_y = y + index * row_height
                if index == selected_index:
                    canvas.create_rectangle(x + 1, item_y + 1, x + w - 1,
                                            item_y + row_height, fill="#1d4ed8", outline="")
                canvas.create_text(x + 8, item_y + row_height // 2, text=str(item),
                                   fill="#f8fafc" if index == selected_index else "#cbd5e1",
                                   anchor="w")
        elif typ in ("Indicator", "RGB Indicator"):
            color = props.get("on_color", "#22c55e") if props.get("state", True) else props.get("off_color", "#475569")
            r = min(w, h) // 3
            cx, cy = x + r + 6, y + h // 2
            canvas.create_oval(cx-r, cy-r, cx+r, cy+r, fill=color, outline="#86efac" if props.get("state") else "#334155")
            canvas.create_text(x + r * 2 + 12, cy, text=props.get("text", c["name"]),
                               fill="#cbd5e1", anchor="w", font=("Segoe UI", 9, "bold"))
        elif typ in ("Gauge", "Linear Gauge"):
            self._render_gauge(x, y, w, h, c, canvas=canvas)
        elif typ in ("Line Graph", "Cartesian Graph", "Trend"):
            self._render_graph(x, y, w, h, c, canvas=canvas)
        elif typ in ("Motor", "Pump"):
            color = props.get("on_color", "#22c55e") if props.get("state") else "#475569"
            cx, cy = x + w // 2, y + h // 2
            canvas.create_rectangle(x + 18, y + 28, x + w - 18, y + h - 28,
                                    fill="#1e293b", outline=color, width=2)
            canvas.create_oval(cx-28, cy-28, cx+28, cy+28, fill="#334155", outline=color, width=3)
            canvas.create_line(cx-12, cy, cx+12, cy, fill=color, width=3)
            canvas.create_text(cx, y+h-10, text=props.get("text", c["name"]),
                               fill="#cbd5e1", font=("Segoe UI", 9, "bold"))
        elif typ == "Tank":
            value = props.get("value", 50)
            level = max(0, min(100, value))
            canvas.create_rectangle(x+20, y+18, x+w-20, y+h-18,
                                    outline="#64748b", width=2)
            liquid_h = int((h-36)*level/100)
            canvas.create_rectangle(x+22, y+h-20-liquid_h, x+w-22, y+h-20,
                                    fill="#0ea5e9", outline="")
            canvas.create_text(x+w//2, y+h//2, text=f"{level}{props.get('unit', '%')}",
                               fill="#f8fafc", font=("Segoe UI", 16, "bold"))
            canvas.create_text(x+w//2, y+h-8, text=props.get("text", c["name"]),
                               fill="#94a3b8", font=("Segoe UI", 8, "bold"))
        elif typ == "Valve":
            cx, cy = x + w // 2, y + h // 2
            color = "#22c55e" if props.get("open") else "#f97316"
            canvas.create_line(x + 4, cy, x + w - 4, cy, fill="#64748b", width=5)
            canvas.create_polygon(cx - 18, cy - 18, cx, cy, cx - 18, cy + 18,
                                  fill="#334155", outline=color, width=2)
            canvas.create_polygon(cx + 18, cy - 18, cx, cy, cx + 18, cy + 18,
                                  fill="#334155", outline=color, width=2)
            canvas.create_line(cx, cy - 2, cx, y + 12, fill=color, width=3)
            canvas.create_line(cx - 12, y + 12, cx + 12, y + 12, fill=color, width=3)
            canvas.create_text(cx, y + h - 8, text=props.get("text", c["name"]),
                               fill="#cbd5e1", font=("Segoe UI", 8))
        elif typ == "Pipe":
            cy = y + h // 2
            canvas.create_line(x, cy - 5, x + w, cy - 5, fill="#64748b", width=3)
            canvas.create_line(x, cy + 5, x + w, cy + 5, fill="#64748b", width=3)
            canvas.create_line(x, cy, x + w, cy, fill="#38bdf8", width=4)
            canvas.create_polygon(x + w - 12, cy - 6, x + w, cy, x + w - 12, cy + 6,
                                  fill="#bae6fd", outline="")
        elif typ == "Conveyor":
            belt_y = y + h * 2 // 3
            belt_color = "#22c55e" if props.get("state") else "#64748b"
            canvas.create_line(x + 12, belt_y, x + w - 12, belt_y,
                               fill=belt_color, width=6)
            canvas.create_oval(x + 5, belt_y - 7, x + 19, belt_y + 7,
                               fill="#334155", outline="#94a3b8")
            canvas.create_oval(x + w - 19, belt_y - 7, x + w - 5, belt_y + 7,
                               fill="#334155", outline="#94a3b8")
            canvas.create_rectangle(x + w // 2 - 12, y + 8, x + w // 2 + 12,
                                    belt_y - 6, fill="#a16207", outline="#fbbf24")
            canvas.create_text(x + w // 2, y + h - 5, text=props.get("text", c["name"]),
                               fill="#94a3b8", font=("Segoe UI", 8))
        elif typ == "Sensor":
            cx, cy = x + w // 2, y + h // 2 - 5
            color = "#22c55e" if props.get("state", True) else "#475569"
            canvas.create_rectangle(cx - 14, cy - 12, cx + 14, cy + 12,
                                    fill="#334155", outline=color, width=2)
            canvas.create_arc(cx - 28, cy - 28, cx + 28, cy + 28,
                              start=35, extent=110, style="arc", outline=color, width=2)
            canvas.create_arc(cx - 40, cy - 40, cx + 40, cy + 40,
                              start=35, extent=110, style="arc", outline=color, width=2)
            canvas.create_text(cx, y + h - 5, text=props.get("text", c["name"]),
                               fill="#cbd5e1", font=("Segoe UI", 8))
        elif typ == "Annunciator":
            bg = "#7c2d12" if props.get("active") else "#1e293b"
            canvas.create_rectangle(x, y, x+w, y+h, fill=bg, outline="#fb923c", width=1)
            canvas.create_oval(x+14, y+h//2-7, x+28, y+h//2+7,
                               fill="#f97316", outline="")
            canvas.create_text(x+38, y+h//2, text=props.get("text", c["name"]),
                               fill="#fed7aa", anchor="w", font=("Segoe UI", 9, "bold"))
        else:
            canvas.create_rectangle(x, y, x+w, y+h, fill="#1e293b", outline="#475569")
            canvas.create_text(x+w//2, y+h//2, text=props.get("text", c["name"]),
                               fill="#94a3b8", font=("Segoe UI", 9))

        if selected:
            canvas.create_rectangle(x-3, y-3, x+w+3, y+h+3, outline="#60a5fa",
                                    width=2, dash=(4, 3))
            for rx, ry in ((x-5,y-5),(x+w+5,y-5),(x-5,y+h+5),(x+w+5,y+h+5)):
                canvas.create_rectangle(rx-4, ry-4, rx+4, ry+4,
                                        fill="#60a5fa", outline="#eff6ff")

    def _render_gauge(
        self, x: int, y: int, w: int, h: int, c: dict, canvas: tk.Canvas | None = None,
    ) -> None:
        canvas = canvas if canvas is not None else self.canvas
        props = c["props"]
        cx, cy = x + w // 2, y + h // 2 + 12
        r = min(w, h) // 2 - 25
        value = props.get("value", 50)
        canvas.create_oval(cx-r, cy-r, cx+r, cy+r, outline="#334155", width=12)
        import math
        start = 225
        extent = -270 * max(0, min(100, value)) / 100
        color = "#22c55e" if value < 70 else "#f97316" if value < 85 else "#ef4444"
        canvas.create_arc(cx-r, cy-r, cx+r, cy+r, start=start, extent=extent,
                          style="arc", outline=color, width=12)
        angle = math.radians(start + extent)
        px = cx + r * 0.78 * math.cos(angle)
        py = cy - r * 0.78 * math.sin(angle)
        canvas.create_line(cx, cy, px, py, fill="#f8fafc", width=3)
        canvas.create_oval(cx-5, cy-5, cx+5, cy+5, fill="#f8fafc", outline="")
        canvas.create_text(cx, y+h-38, text=str(value)+props.get("unit", ""),
                           fill="#f8fafc", font=("Segoe UI", 18, "bold"))
        canvas.create_text(cx, y+16, text=props.get("text", c["name"]),
                           fill="#94a3b8", font=("Segoe UI", 9, "bold"))

    def _render_graph(
        self, x: int, y: int, w: int, h: int, c: dict, canvas: tk.Canvas | None = None,
    ) -> None:
        canvas = canvas if canvas is not None else self.canvas
        props = c["props"]
        canvas.create_rectangle(x+8, y+8, x+w-8, y+h-8, fill="#111827", outline="#334155")
        gx, gy, gw, gh = x+32, y+28, w-48, h-52
        for i in range(4):
            yy = gy + i * gh // 3
            canvas.create_line(gx, yy, gx+gw, yy, fill="#1e293b")
        points = []
        values = [54,58,52,64,62,68,66,73,70,76,71,74]
        for i, value in enumerate(values):
            px = gx + i * gw // (len(values)-1)
            py = gy + gh - int((value-40)/40*gh)
            points.extend((px, py))
        canvas.create_line(points, fill="#38bdf8", width=2, smooth=True)
        canvas.create_text(x+16, y+16, text=props.get("text", c["name"]),
                           fill="#94a3b8", anchor="w", font=("Segoe UI", 8, "bold"))

    def _canvas_click(self, event: tk.Event) -> None:
        cw = self.canvas.winfo_width()
        pw = int(self.project.width * self.zoom)
        ox = max(18, (cw-pw)//2)
        oy = 18
        hit = None
        active_ids = self._active_component_ids()
        for c in reversed(self.project.components):
            if active_ids is not None and c["id"] not in active_ids:
                continue
            x1, y1 = c["x"]*self.zoom+ox, c["y"]*self.zoom+oy
            x2, y2 = x1+c["w"]*self.zoom, y1+c["h"]*self.zoom
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                hit = c
                break
        if hit:
            self.selected_id = hit["id"]
            self.drag_data = {"id": hit["id"], "x": event.x, "y": event.y,
                              "ox": hit["x"], "oy": hit["y"]}
            self._snapshot_before_change()
        else:
            self.selected_id = None
        self._refresh_all()

    def _canvas_drag(self, event: tk.Event) -> None:
        if not self.drag_data:
            return
        c = next((c for c in self.project.components if c["id"] == self.drag_data["id"]), None)
        if not c or c["props"].get("locked"):
            return
        dx = int((event.x-self.drag_data["x"])/self.zoom)
        dy = int((event.y-self.drag_data["y"])/self.zoom)
        c["x"] = max(0, min(self.project.width-c["w"], self.drag_data["ox"]+dx))
        c["y"] = max(0, min(self.project.height-c["h"], self.drag_data["oy"]+dy))
        self._draw_canvas()
        self._refresh_inspector()

    def _canvas_release(self, event: tk.Event) -> None:
        self.drag_data = None

    def add_component(self, type_name: str) -> None:
        self._snapshot_before_change()
        component_id = f"{type_name.lower().replace(' ', '-')}-{len(self.project.components)+1}"
        try:
            component = self.component_registry.create(type_name, component_id)
        except KeyError:
            component = {
                "id": component_id,
                "type": type_name,
                "name": type_name,
                "x": 220,
                "y": 220,
                "w": 180,
                "h": 52,
                "props": {"text": type_name, "enabled": True, "visible": True, "locked": False},
            }
        self.project.components.append(component)
        for screen in self.project.screens:
            if screen.get("screen_id") == self.active_screen_id:
                screen_ids = screen.setdefault("components", [])
                if isinstance(screen_ids, list):
                    screen_ids.append(component["id"])
        self.selected_id = component_id
        self._refresh_all()
        self.log_status(f"Added {type_name}")

    def delete_selected(self) -> None:
        if not self.selected_id:
            return
        self._snapshot_before_change()
        self.project.components = [c for c in self.project.components if c["id"] != self.selected_id]
        for screen in self.project.screens:
            screen["components"] = [
                item for item in screen.get("components", [])
                if (item.get("id") if isinstance(item, dict) else item) != self.selected_id
            ]
        self.selected_id = None
        self._refresh_all()

    def duplicate_selected(self) -> None:
        component = self._get_selected()
        if not component:
            return
        self._snapshot_before_change()
        duplicate = copy.deepcopy(component)
        duplicate["id"] = f"{component['type'].lower().replace(' ', '-')}-{len(self.project.components)+1}"
        duplicate["name"] = component["name"] + " Copy"
        duplicate["x"] += 20
        duplicate["y"] += 20
        self.project.components.append(duplicate)
        for screen in self.project.screens:
            if screen.get("screen_id") == self.active_screen_id:
                screen.setdefault("components", []).append(duplicate["id"])
        self.selected_id = duplicate["id"]
        self._refresh_all()

    def copy_selected(self) -> None:
        component = self._get_selected()
        if component:
            self.clipboard = copy.deepcopy(component)
            self.log_status(f"Copied {component['name']}")

    def paste_selected(self) -> None:
        if not self.clipboard:
            self.log_status("Clipboard is empty")
            return
        self._snapshot_before_change()
        pasted = copy.deepcopy(self.clipboard)
        pasted["id"] = f"{pasted['type'].lower().replace(' ', '-')}-{len(self.project.components)+1}"
        pasted["name"] = pasted["name"] + " Copy"
        pasted["x"] = min(self.project.width - pasted["w"], pasted["x"] + 20)
        pasted["y"] = min(self.project.height - pasted["h"], pasted["y"] + 20)
        self.project.components.append(pasted)
        for screen in self.project.screens:
            if screen.get("screen_id") == self.active_screen_id:
                screen.setdefault("components", []).append(pasted["id"])
        self.selected_id = pasted["id"]
        self.clipboard = copy.deepcopy(pasted)
        self._refresh_all()
        self.log_status(f"Pasted {pasted['name']}")

    def undo(self) -> None:
        if not self.undo_stack:
            self.log_status("Nothing to undo")
            return
        self.redo_stack.append(copy.deepcopy(self.project.snapshot()))
        state = self.undo_stack.pop()
        self.project.restore(state)
        self._refresh_all()
        self.log_status("Undo")

    def redo(self) -> None:
        if not self.redo_stack:
            self.log_status("Nothing to redo")
            return
        state = self.redo_stack.pop()
        self.undo_stack.append(copy.deepcopy(self.project.snapshot()))
        self.project.restore(state)
        self._refresh_all()
        self.log_status("Redo")

    def set_zoom(self, delta: float) -> None:
        self.zoom = max(0.5, min(1.5, round(self.zoom + delta, 1)))
        self.zoom_label.config(text=f"{int(self.zoom*100)}%")
        self._draw_canvas()

    def toggle_grid(self) -> None:
        self.grid_visible = not self.grid_visible
        self._draw_canvas()

    def new_project(self) -> None:
        self.project = Project()
        self.project.components = []
        self.project.screens[0]["components"] = []
        self.screen_selection = {}
        self.active_screen_id = self.project.screens[0]["screen_id"]
        self.active_screen = "Main Screen"
        self.selected_id = None
        self.undo_stack = [copy.deepcopy(self.project.snapshot())]
        self.redo_stack.clear()
        self._refresh_all()
        self.log_status("New project")

    def open_project(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Tkinter Studio project", "*.tksp"), ("JSON", "*.json")])
        if not path:
            return
        try:
            from core.project_loader import load_project
            self.project = load_project(path)
            self.screen_selection = {}
            root = next(
                (screen for screen in self.project.screens
                 if isinstance(screen, dict) and screen.get("parent_id") is None),
                None,
            )
            if root is not None:
                self.active_screen_id = root["screen_id"]
                self.active_screen = root["name"]
            self.selected_id = self.project.components[0]["id"] if self.project.components else None
            self._record_initial_state()
            self.recent_projects.add(path)
            self._refresh_all()
            self.log_status(f"Opened {path}")
        except Exception as exc:
            messagebox.showerror("Open failed", str(exc))

    def save_project(self) -> None:
        path = getattr(self, "_project_path", None)
        if not path:
            path = filedialog.asksaveasfilename(defaultextension=".tksp",
                                                filetypes=[("Tkinter Studio project", "*.tksp")])
        if not path:
            return
        self._project_path = path
        from core.project_saver import save_project
        save_project(self.project, path)
        self.recent_projects.add(path)
        self.log_status(f"Saved {path}")

    def save_project_as(self) -> None:
        path = filedialog.asksaveasfilename(defaultextension=".tksp",
                                            filetypes=[("Tkinter Studio project", "*.tksp")])
        if path:
            self._project_path = path
            from core.project_saver import save_project
            save_project(self.project, path)
            self.recent_projects.add(path)
            self.log_status(f"Saved {path}")

    def export_runtime(self) -> None:
        path = filedialog.asksaveasfilename(defaultextension=".py",
                                            filetypes=[("Python application", "*.py")])
        if not path:
            return
        from core.runtime_exporter import export_runtime
        export_runtime(self.project, path)
        self.log_status(f"Exported runtime to {path}")

    def preview_project(self) -> None:
        from runtime.runtime_engine import RuntimeEngine
        runtime = RuntimeEngine()
        errors = runtime.start(self.project)
        if errors:
            messagebox.showerror("Project validation failed", "\n".join(errors))
            return
        from core.runtime_exporter import build_runtime_screens

        preview = tk.Toplevel(self)
        preview.title(f"{self.project.name} — Runtime Preview")
        preview.geometry(f"{self.project.width}x{self.project.height}")
        preview.configure(bg="#0d1524")
        navigation = tk.Frame(preview, bg="#0d1524")
        navigation.pack(fill="x")
        canvas = tk.Canvas(preview, bg="#0d1524", highlightthickness=0)
        canvas.pack(fill="both", expand=True)

        screens = build_runtime_screens(self.project)
        screens_by_id = {screen["screen_id"]: screen for screen in screens}
        screen_selection: dict[str | None, str] = {}
        runtime_components = {
            component["id"]: copy.deepcopy(component)
            for component in self.project.components
        }
        for screen in screens:
            screen["components"] = [
                runtime_components[component["id"]]
                for component in screen["components"]
                if component["id"] in runtime_components
            ]
        dragging: dict[str, str | None] = {"component_id": None}
        active_screen_id: str | None = None

        def selected_path() -> list[str]:
            roots = [screen for screen in screens if screen["parent_id"] is None]
            if not roots:
                return []
            root_ids = [screen["screen_id"] for screen in roots]
            selected = screen_selection.get(None)
            if selected not in root_ids:
                selected = root_ids[0]
                screen_selection[None] = selected
            path = [selected]
            while True:
                children = [screen for screen in screens if screen["parent_id"] == path[-1]]
                selected = screen_selection.get(path[-1])
                if selected not in {screen["screen_id"] for screen in children}:
                    break
                path.append(selected)
            return path

        def render_navigation() -> None:
            for child in navigation.winfo_children():
                child.destroy()
            path = selected_path()
            parent_id = None
            for depth in range(len(path) + 1):
                children = [screen for screen in screens if screen["parent_id"] == parent_id]
                if not children:
                    break
                row = tk.Frame(navigation, bg="#0d1524")
                row.pack(fill="x")
                selected_id = path[depth] if depth < len(path) else None
                for screen in children:
                    selected = (
                        screen["screen_id"] == selected_id
                        if depth == 0 else screen["screen_id"] == active_screen_id
                    )
                    tk.Button(
                        row,
                        text=screen["name"],
                        bg="#334155" if selected else "#1f2937",
                        fg="#f8fafc" if selected else "#94a3b8",
                        relief="flat",
                        command=lambda screen_id=screen["screen_id"]: show_screen(screen_id),
                    ).pack(side="left")
                if selected_id is None:
                    break
                parent_id = selected_id

        def active_components() -> list[dict]:
            if active_screen_id is None:
                return []
            return screens_by_id[active_screen_id]["components"]

        def draw_active_screen() -> None:
            canvas.delete("all")
            for component in active_components():
                if component["props"].get("visible", True):
                    self._render_component(
                        component, 0, 0, canvas=canvas, zoom=1, preview=True,
                    )

        def component_at(x: int, y: int) -> dict | None:
            for component in reversed(active_components()):
                if not component["props"].get("visible", True):
                    continue
                if (component["x"] <= x <= component["x"] + component["w"]
                        and component["y"] <= y <= component["y"] + component["h"]):
                    return component
            return None

        def set_slider_value(component: dict, x: int) -> None:
            props = component["props"]
            minimum = props.get("min", 0)
            maximum = props.get("max", 100)
            if not isinstance(minimum, (int, float)):
                minimum = 0
            if not isinstance(maximum, (int, float)) or maximum <= minimum:
                maximum = minimum + 1
            width = max(1, component["w"] - 20)
            ratio = max(0.0, min(1.0, (x - component["x"] - 10) / width))
            props["value"] = round(minimum + ratio * (maximum - minimum))

        def handle_canvas_click(event: tk.Event) -> None:
            dragging["component_id"] = None
            component = component_at(event.x, event.y)
            if component is None:
                return
            props = component["props"]
            if not props.get("enabled", True):
                return
            kind = component["type"]
            if kind == "Button":
                props["pressed"] = not props.get("pressed", False)
            elif kind == "Checkbox":
                props["checked"] = not props.get("checked", False)
            elif kind == "Combobox":
                options = props.get("values", props.get("options", []))
                if not isinstance(options, list) or not options:
                    options = ["Option 1", "Option 2", "Option 3"]
                options = [str(option) for option in options]
                current = props.get("text")
                next_index = (options.index(current) + 1) % len(options) if current in options else 0
                props["text"] = options[next_index]
            elif kind == "Entry":
                text = simpledialog.askstring(
                    "Edit value", component.get("name", "Entry"),
                    initialvalue=props.get("text", ""), parent=preview,
                )
                if text is not None:
                    props["text"] = text
            elif kind == "Slider":
                dragging["component_id"] = component["id"]
                set_slider_value(component, event.x)
            elif kind in ("Motor", "Pump", "Indicator", "RGB Indicator", "Sensor"):
                props["state"] = not props.get("state", False)
            elif kind == "Valve":
                props["open"] = not props.get("open", False)
            elif kind == "Conveyor":
                props["state"] = not props.get("state", False)
            elif kind == "Annunciator":
                props["active"] = not props.get("active", False)
            elif kind == "Tank":
                relative_y = max(0, min(component["h"], event.y - component["y"]))
                props["value"] = round(100 * (1 - relative_y / max(1, component["h"])))
            elif kind == "Listbox":
                items = props.get("items", [])
                if isinstance(items, list) and items:
                    row_height = max(18, min(24, component["h"] // 4))
                    index = (event.y - component["y"]) // row_height
                    if 0 <= index < len(items):
                        props["selected_index"] = index
            draw_active_screen()

        def handle_canvas_drag(event: tk.Event) -> None:
            component_id = dragging["component_id"]
            if component_id is None:
                return
            component = next(
                (item for item in active_components() if item["id"] == component_id),
                None,
            )
            if component is not None:
                set_slider_value(component, event.x)
                draw_active_screen()

        def finish_canvas_drag(event: tk.Event) -> None:
            dragging["component_id"] = None

        def show_screen(screen_id: str) -> None:
            nonlocal active_screen_id
            screen = screens_by_id.get(screen_id)
            if screen is None:
                return
            parent_id = screen["parent_id"]
            if screen_selection.get(parent_id) == screen_id:
                active_screen_id = screen_id
            else:
                screen_selection[parent_id] = screen_id
                active_screen_id = screen_id
                if parent_id is None:
                    visited = {screen_id}
                    while True:
                        child_id = screen_selection.get(active_screen_id)
                        child = screens_by_id.get(child_id)
                        if (child is None or child["parent_id"] != active_screen_id
                                or child_id in visited):
                            break
                        active_screen_id = child_id
                        visited.add(child_id)
            render_navigation()
            draw_active_screen()

        canvas.bind("<Button-1>", handle_canvas_click)
        canvas.bind("<B1-Motion>", handle_canvas_drag)
        canvas.bind("<ButtonRelease-1>", finish_canvas_drag)
        roots = [screen for screen in screens if screen["parent_id"] is None]
        if roots:
            show_screen(roots[0]["screen_id"])
        self.log_status("Runtime preview opened")

    def validate_project(self) -> None:
        from core.project_validator import validate_project
        errors = validate_project(self.project)
        if hasattr(self, "console"):
            self.console.insert("end", "\n[VALIDATION] " + ("Project is valid" if not errors else "; ".join(errors)))
            self.console.see("end")

    def show_tag_browser(self) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("Tag Browser")
        dialog.geometry("620x360")
        dialog.configure(bg="#111827")
        search = ttk.Entry(dialog, style="Dark.TEntry")
        search.pack(fill="x", padx=10, pady=10)
        search.insert(0, "Search tags")
        tree = ttk.Treeview(dialog, columns=("value", "quality", "source"), show="headings")
        tree.heading("#0", text="Tag")
        tree.heading("value", text="Value")
        tree.heading("quality", text="Quality")
        tree.heading("source", text="Source")
        tree.column("#0", width=260)
        tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        for tag_id, value in self.project.tags.items():
            tree.insert("", "end", text=tag_id, values=(value, "GOOD", "manual"))

        def refresh_tags(event=None) -> None:
            query = search.get().strip()
            if query == "Search tags":
                query = ""
            for item in tree.get_children():
                tree.delete(item)
            needle = query.lower()
            for tag_id, value in self.project.tags.items():
                if needle and needle not in tag_id.lower():
                    continue
                tree.insert("", "end", text=tag_id, values=(value, "GOOD", "manual"))

        search.bind("<FocusIn>", lambda event: search.delete(0, "end")
                    if search.get() == "Search tags" else None)
        search.bind("<KeyRelease>", refresh_tags)

    def show_alarm_dashboard(self) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("Alarm Dashboard")
        dialog.geometry("760x380")
        dialog.configure(bg="#111827")

        toolbar = tk.Frame(dialog, bg="#111827")
        toolbar.pack(fill="x", padx=10, pady=8)
        tk.Label(toolbar, text="ACTIVE ALARM DASHBOARD", bg="#111827", fg="#60a5fa",
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        priority_filter = ttk.Combobox(toolbar, values=("All", "1", "2", "3", "4"),
                                       state="readonly", width=8)
        priority_filter.set("All")
        priority_filter.pack(side="right", padx=(6, 0))
        tk.Label(toolbar, text="Priority", bg="#111827", fg="#94a3b8").pack(side="right")
        tree = ttk.Treeview(dialog, columns=("priority", "state", "source"), show="headings")
        tree.heading("#0", text="Alarm")
        tree.heading("priority", text="Priority")
        tree.heading("state", text="State")
        tree.heading("source", text="Source")
        tree.column("#0", width=280)
        tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        for alarm in self.project.alarms:
            tree.insert("", "end", text=alarm.get("name", alarm.get("alarm_id", "Alarm")),
                        values=(alarm.get("priority", 3),
                                alarm.get("state", "NORMAL"),
                                alarm.get("source_tag", "")))

        controls = tk.Frame(dialog, bg="#111827")
        controls.pack(fill="x", padx=10, pady=(0, 10))
        tk.Button(controls, text="Acknowledge", bg="#2563eb", fg="white", relief="flat",
                  command=lambda: self._alarm_action(tree, "acknowledge")).pack(side="left", padx=(0, 6))
        tk.Button(controls, text="Silence", bg="#7c2d12", fg="white", relief="flat",
                  command=lambda: self._alarm_action(tree, "silence")).pack(side="left")

    def _alarm_action(self, tree: ttk.Treeview, action: str) -> None:
        selection = tree.selection()
        if not selection:
            self.log_status(f"Select an alarm to {action}")
            return
        alarm_name = tree.item(selection[0], "text")
        self.log_status(f"{action.title()} requested for {alarm_name}")

    def show_station_manager(self) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("Operator Stations")
        dialog.geometry("620x300")
        dialog.configure(bg="#111827")
        tree = ttk.Treeview(dialog, columns=("monitor", "kiosk"), show="headings")
        tree.heading("#0", text="Station")
        tree.heading("monitor", text="Monitor")
        tree.heading("kiosk", text="Kiosk")
        tree.column("#0", width=300)
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        tree.insert("", "end", text="Station 1 - Main Console", values=("0", "Enabled"))

    def show_connection_health(self) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("Connection Health")
        dialog.geometry("620x300")
        dialog.configure(bg="#111827")
        tree = ttk.Treeview(dialog, columns=("protocol", "state", "errors"), show="headings")
        tree.heading("#0", text="Connection")
        tree.heading("protocol", text="Protocol")
        tree.heading("state", text="State")
        tree.heading("errors", text="Errors")
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        tree.insert("", "end", text="Tag Simulator", values=("Simulator", "Connected", "0"))

    def show_runtime_diagnostics(self) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("Runtime Diagnostics")
        dialog.geometry("620x360")
        dialog.configure(bg="#111827")
        text = tk.Text(dialog, bg="#090e18", fg="#94a3b8", relief="flat",
                       font=("Consolas", 9))
        text.pack(fill="both", expand=True, padx=10, pady=10)
        text.insert("1.0", "Runtime: READY\n"
                           f"Tags: {len(self.project.tags)}\n"
                           f"Alarms: {len(self.project.alarms)}\n"
                           f"Components: {len(self.project.components)}\n"
                           f"Screens: {len(self.project.screens)}\n"
                           "Watchdog: OK\n")
        text.configure(state="disabled")

    def _layout_profile_changed(self, event=None) -> None:
        name = self.layout_profile.get()
        profile = getattr(self.project, "layout_profiles", {}).get(name)
        if not profile:
            return
        self.project.width = int(profile["width"])
        self.project.height = int(profile["height"])
        self._draw_canvas()
        self.log_status(f"Responsive profile: {name}")

    def assign_selected_event(self) -> None:
        component = self._get_selected()
        if component is None:
            self.log_status("Select a component before assigning an event")
            return
        assignment = {
            "component_id": component["id"],
            "event_name": self.event_name.get(),
            "function_name": self.event_function.get().strip(),
        }
        if not assignment["function_name"]:
            self.log_status("Enter a backend function name")
            return
        self._snapshot_before_change()
        self.project.events = [
            item for item in getattr(self.project, "events", [])
            if not (item.get("component_id") == component["id"]
                    and item.get("event_name") == assignment["event_name"])
        ]
        self.project.events.append(assignment)
        self.log_status(
            f"{assignment['event_name']} assigned to {assignment['function_name']}"
        )

    def assign_selected_binding(self) -> None:
        component = self._get_selected()
        if component is None:
            self.log_status("Select a component before assigning a binding")
            return
        tag_id = self.binding_tag.get().strip()
        if not tag_id:
            self.log_status("Enter a tag ID")
            return
        binding = {
            "component_id": component["id"],
            "property_name": self.binding_property.get(),
            "tag_id": tag_id,
            "read_only": True,
            "update_rate": 0.1,
            "deadband": 0.0,
        }
        self._snapshot_before_change()
        self.project.bindings = [
            item for item in getattr(self.project, "bindings", [])
            if not (item.get("component_id") == component["id"]
                    and item.get("property_name") == binding["property_name"])
        ]
        self.project.bindings.append(binding)
        self.log_status(f"Bound {binding['property_name']} to {tag_id}")

    def log_status(self, message: str = "Runtime stopped") -> None:
        if hasattr(self, "console"):
            self.console.insert("end", f"\n[{__import__('datetime').datetime.now().strftime('%H:%M:%S')}] {message}")
            self.console.see("end")
        self.status_label.config(text=message.upper())

    def show_help(self) -> None:
        messagebox.showinfo("Documentation", "Tkinter Studio v4.6\n\nUse the Components palette to add widgets.\nSelect components on the canvas or in the hierarchy.\nUse Properties to edit names and dimensions.")

    def show_about(self) -> None:
        messagebox.showinfo("About Tkinter Studio", "Tkinter Studio v4.6\nVisual GUI and HMI Designer")

    def close_application(self) -> None:
        self.settings.save({
            "geometry": self.geometry(),
            "grid_visible": self.grid_visible,
            "zoom": self.zoom,
        })
        self.destroy()

    def create_project_backup(self) -> None:
        if not getattr(self, "_project_path", None):
            messagebox.showinfo("Backup", "Save the project before creating a backup.")
            return
        from core.backup_restore import create_backup
        backup = create_backup(self._project_path, Path(self._project_path).parent / "backups")
        self.log_status(f"Backup created: {backup}")

    def create_deployment_archive(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".tar.gz",
            filetypes=[("Deployment archive", "*.tar.gz")],
        )
        if not path:
            return
        from core.project_packager import create_deployment_archive
        archive = create_deployment_archive(self.project, path)
        self.log_status(f"Deployment archive created: {archive}")
