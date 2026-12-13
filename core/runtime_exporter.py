"""Generate standalone Tkinter runtime source without UI dependencies."""

from __future__ import annotations

import json
from pathlib import Path

from core.project import Project


def build_runtime_screens(project: Project) -> list[dict[str, object]]:
    """Resolve each screen's component references to canonical project components."""
    components = {
        component.get("id"): component
        for component in project.components
        if isinstance(component, dict) and isinstance(component.get("id"), str)
    }
    screens = getattr(project, "screens", None)
    if not isinstance(screens, list) or not screens:
        return [{
            "screen_id": "screen-main",
            "name": "Main Screen",
            "parent_id": None,
            "components": list(components.values()),
        }]

    result = []
    used_ids: set[str] = set()
    for index, screen in enumerate(screens, start=1):
        if not isinstance(screen, dict):
            continue
        screen_id = screen.get("screen_id")
        if not isinstance(screen_id, str) or not screen_id.strip() or screen_id in used_ids:
            screen_id = f"screen-export-{index}"
            while screen_id in used_ids:
                screen_id += "-copy"
        used_ids.add(screen_id)
        name = screen.get("name")
        name = name if isinstance(name, str) and name.strip() else f"Screen {index}"
        members = screen.get("components", [])
        if not isinstance(members, list):
            members = []
        resolved = []
        for member in members:
            component_id = member.get("id") if isinstance(member, dict) else member
            component = components.get(component_id) if isinstance(component_id, str) else None
            if component is not None and component not in resolved:
                resolved.append(component)
        result.append({
            "screen_id": screen_id,
            "name": name,
            "parent_id": screen.get("parent_id"),
            "components": resolved,
        })

    return result or [{
        "screen_id": "screen-main",
        "name": "Main Screen",
        "parent_id": None,
        "components": list(components.values()),
    }]


def render_runtime(project: Project) -> str:
    screens = json.dumps(json.dumps(build_runtime_screens(project)))
    return f'''import tkinter as tk
from tkinter import simpledialog
import json


class ExportedApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title({json.dumps(project.name)})
        self.geometry("{project.width}x{project.height}")
        self.configure(bg="#0d1524")
        self.screen_data = json.loads({screens})
        self.screens_by_id = {{screen["screen_id"]: screen for screen in self.screen_data}}
        self.screen_selection = {{}}
        self.navigation = tk.Frame(self, bg="#0d1524")
        self.navigation.pack(fill="x")
        self.canvas = tk.Canvas(self, bg="#0d1524", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.active_screen_id = None
        self.active_components = []
        self.dragging_component_id = None
        self.canvas.bind("<Button-1>", self.handle_canvas_click)
        self.canvas.bind("<B1-Motion>", self.handle_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self.finish_canvas_drag)
        roots = [screen for screen in self.screen_data if screen["parent_id"] is None]
        if roots:
            self.show_screen(roots[0]["screen_id"])

    def selected_screen_path(self):
        roots = [screen for screen in self.screen_data if screen["parent_id"] is None]
        if not roots:
            return []
        root_ids = [screen["screen_id"] for screen in roots]
        selected = self.screen_selection.get(None)
        if selected not in root_ids:
            selected = root_ids[0]
            self.screen_selection[None] = selected
        path = [selected]
        while True:
            children = [
                screen for screen in self.screen_data
                if screen["parent_id"] == path[-1]
            ]
            selected = self.screen_selection.get(path[-1])
            child_ids = [screen["screen_id"] for screen in children]
            if selected not in child_ids:
                break
            path.append(selected)
        return path

    def render_navigation(self):
        for child in self.navigation.winfo_children():
            child.destroy()
        path = self.selected_screen_path()
        parent_id = None
        for depth in range(len(path) + 1):
            children = [
                screen for screen in self.screen_data
                if screen["parent_id"] == parent_id
            ]
            if not children:
                break
            row = tk.Frame(self.navigation, bg="#0d1524")
            row.pack(fill="x")
            selected_id = path[depth] if depth < len(path) else None
            for screen in children:
                selected = (
                    screen["screen_id"] == selected_id
                    if depth == 0 else screen["screen_id"] == self.active_screen_id
                )
                button = tk.Button(
                    row,
                    text=screen["name"],
                    bg="#334155" if selected else "#1f2937",
                    fg="#f8fafc" if selected else "#94a3b8",
                    relief="flat",
                    command=lambda screen_id=screen["screen_id"]: self.show_screen(screen_id),
                )
                button.pack(side="left")
            if selected_id is None:
                break
            parent_id = selected_id

    def show_screen(self, screen_id):
        screen = self.screens_by_id.get(screen_id)
        if screen is None:
            return
        parent_id = screen["parent_id"]
        if self.screen_selection.get(parent_id) == screen_id:
            self.active_screen_id = screen_id
        else:
            self.screen_selection[parent_id] = screen_id
            self.active_screen_id = screen_id
            if parent_id is None:
                visited = {{screen_id}}
                while True:
                    child_id = self.screen_selection.get(self.active_screen_id)
                    child = self.screens_by_id.get(child_id)
                    if (
                        child is None
                        or child["parent_id"] != self.active_screen_id
                        or child_id in visited
                    ):
                        break
                    self.active_screen_id = child_id
                    visited.add(child_id)
        self.render_navigation()
        self.active_components = self.screens_by_id[self.active_screen_id]["components"]
        self.canvas.delete("all")
        self.draw_components(self.active_components)

    def handle_canvas_click(self, event):
        self.dragging_component_id = None
        component = next(
            (
                item for item in reversed(self.active_components)
                if item["props"].get("visible", True)
                and item["x"] <= event.x <= item["x"] + item["w"]
                and item["y"] <= event.y <= item["y"] + item["h"]
            ),
            None,
        )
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
                initialvalue=props.get("text", ""), parent=self,
            )
            if text is not None:
                props["text"] = text
        elif kind == "Slider":
            self.dragging_component_id = component["id"]
            self.set_slider_value(component, event.x)
        elif kind in ("Motor", "Pump", "Indicator", "RGB Indicator", "Sensor"):
            props["state"] = not props.get("state", False)
        elif kind == "Valve":
            props["open"] = not props.get("open", False)
        elif kind in ("Conveyor", "Annunciator"):
            key = "active" if kind == "Annunciator" else "state"
            props[key] = not props.get(key, False)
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
        self.draw_components(self.active_components)

    def set_slider_value(self, component, x):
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

    def handle_canvas_drag(self, event):
        component = next(
            (
                item for item in self.active_components
                if item["id"] == self.dragging_component_id
            ),
            None,
        )
        if component is not None:
            self.set_slider_value(component, event.x)
            self.draw_components(self.active_components)

    def finish_canvas_drag(self, event):
        self.dragging_component_id = None

    def draw_components(self, components):
        canvas = self.canvas
        for component in components:
            if not component["props"].get("visible", True):
                continue
            x, y, w, h = component["x"], component["y"], component["w"], component["h"]
            props = component["props"]
            kind = component["type"]
            if kind == "Label":
                canvas.create_text(x + 8, y + h // 2,
                    text=props.get("text", component["name"]),
                    fill=props.get("text_color", "#cbd5e1"), anchor="w")
            elif kind == "Checkbox":
                size = max(12, min(18, h - 10))
                box_y = y + (h - size) // 2
                canvas.create_rectangle(x + 6, box_y, x + 6 + size, box_y + size,
                    fill="#2563eb" if props.get("checked") else "#111827",
                    outline="#60a5fa")
                if props.get("checked"):
                    canvas.create_line(x + 9, box_y + size // 2,
                        x + 6 + size // 2, box_y + size - 4,
                        x + size + 3, box_y + 4, fill="white", width=2)
                canvas.create_text(x + size + 14, y + h // 2,
                    text=props.get("text", component["name"]),
                    fill="#cbd5e1", anchor="w")
            elif kind == "Combobox":
                canvas.create_rectangle(x, y, x + w, y + h,
                    fill="#111827", outline="#475569")
                canvas.create_text(x + 10, y + h // 2,
                    text=props.get("text", "Select an option"),
                    fill="#cbd5e1", anchor="w")
                canvas.create_polygon(x + w - 20, y + h // 2 - 3,
                    x + w - 10, y + h // 2 - 3, x + w - 15, y + h // 2 + 3,
                    fill="#94a3b8", outline="")
            elif kind == "Button":
                canvas.create_rectangle(x, y, x + w, y + h,
                    fill=("#1d4ed8" if props.get("pressed") else "#2563eb")
                    if props.get("enabled", True) else "#334155",
                    outline="#60a5fa")
                canvas.create_text(x + w // 2, y + h // 2,
                    text=props.get("text", component["name"]), fill="white")
            elif kind == "Slider":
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
                canvas.create_oval(thumb_x - 7, track_y - 7,
                    thumb_x + 7, track_y + 7, fill="#e0f2fe", outline="#38bdf8", width=2)
            elif kind == "Progressbar":
                maximum = max(1, props.get("maximum", 100))
                progress = max(0, min(1, props.get("value", 0) / maximum))
                canvas.create_rectangle(x, y + h // 3, x + w, y + h * 2 // 3,
                    fill="#1e293b", outline="#475569")
                canvas.create_rectangle(x + 1, y + h // 3 + 1,
                    x + 1 + int((w - 2) * progress), y + h * 2 // 3 - 1,
                    fill="#38bdf8", outline="")
            elif kind == "Gauge":
                canvas.create_oval(x + 20, y + 20, x + w - 20, y + h - 20,
                    outline="#334155", width=10)
                canvas.create_text(x + w // 2, y + h // 2,
                    text=str(props.get("value", 50)) + props.get("unit", ""),
                    fill="white", font=("Segoe UI", 18, "bold"))
            elif kind in ("Motor", "Pump"):
                canvas.create_oval(x + w // 2 - 28, y + h // 2 - 28,
                    x + w // 2 + 28, y + h // 2 + 28,
                    fill="#334155", outline=props.get("on_color", "#22c55e"), width=3)
            elif kind == "Tank":
                canvas.create_rectangle(x + 20, y + 18, x + w - 20, y + h - 18,
                    outline="#64748b", width=2)
                level = props.get("value", 50)
                liquid_height = int((h - 36) * level / 100)
                canvas.create_rectangle(x + 22, y + h - 20 - liquid_height,
                    x + w - 22, y + h - 20, fill="#0ea5e9", outline="")
            elif kind == "Indicator":
                radius = min(w, h) // 3
                cx = x + radius + 6
                cy = y + h // 2
                color = props.get("on_color", "#22c55e") if props.get("state") else props.get("off_color", "#475569")
                canvas.create_oval(cx - radius, cy - radius, cx + radius, cy + radius,
                    fill=color, outline="#334155")
                canvas.create_text(cx + radius + 12, cy,
                    text=props.get("text", component["name"]),
                    fill="#cbd5e1", anchor="w")
            elif kind == "Annunciator":
                canvas.create_rectangle(x, y, x + w, y + h,
                    fill="#7c2d12" if props.get("active") else "#1e293b",
                    outline=props.get("default_color", "#f97316"))
                canvas.create_text(x + 38, y + h // 2,
                    text=props.get("text", component["name"]),
                    fill="#fed7aa", anchor="w")
            elif kind in ("Line Graph", "Cartesian Graph", "Trend"):
                canvas.create_rectangle(x + 8, y + 8, x + w - 8, y + h - 8,
                    fill="#111827", outline="#334155")
                canvas.create_text(x + 16, y + 16,
                    text=props.get("text", component["name"]),
                    fill="#94a3b8", anchor="w")
            elif kind in ("Panel", "Frame"):
                canvas.create_rectangle(x, y, x + w, y + h,
                    fill=props.get("bg", "#1e293b"),
                    outline=props.get("outline", "#334155"))
            elif kind == "Entry":
                canvas.create_rectangle(x, y, x + w, y + h,
                    fill="#111827", outline="#475569")
                canvas.create_text(x + 10, y + h // 2,
                    text=props.get("text", ""), fill="#94a3b8", anchor="w")
            elif kind == "Listbox":
                canvas.create_rectangle(x, y, x + w, y + h,
                    fill="#111827", outline="#475569")
                row_height = max(18, min(24, h // 4))
                items = props.get("items", [props.get("text", component["name"]), "Item 2", "Item 3"])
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
                    canvas.create_text(x + 8, item_y + row_height // 2,
                        text=str(item),
                        fill="#f8fafc" if index == selected_index else "#cbd5e1",
                        anchor="w")
            else:
                canvas.create_rectangle(x, y, x + w, y + h,
                    fill=props.get("bg", "#1e293b"),
                    outline=props.get("outline", "#334155"))
                canvas.create_text(x + w // 2, y + h // 2,
                    text=props.get("text", component["name"]), fill="#94a3b8")


if __name__ == "__main__":
    ExportedApp().mainloop()
'''


def export_runtime(project: Project, path: str | Path) -> Path:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_runtime(project), encoding="utf-8")
    return output
