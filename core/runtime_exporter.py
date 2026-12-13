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
        return [{"name": "Main Screen", "components": list(components.values())}]

    result = []
    for index, screen in enumerate(screens, start=1):
        if not isinstance(screen, dict):
            continue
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
        result.append({"name": name, "components": resolved})

    return result or [{"name": "Main Screen", "components": list(components.values())}]


def render_runtime(project: Project) -> str:
    screens = json.dumps(json.dumps(build_runtime_screens(project)))
    return f'''import tkinter as tk
import json


class ExportedApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title({json.dumps(project.name)})
        self.geometry("{project.width}x{project.height}")
        self.configure(bg="#0d1524")
        self.screen_data = json.loads({screens})
        self.active_screen = 0
        navigation = tk.Frame(self, bg="#0d1524")
        navigation.pack(fill="x")
        for index, screen in enumerate(self.screen_data):
            button = tk.Button(
                navigation,
                text=screen["name"],
                command=lambda selected=index: self.show_screen(selected),
            )
            button.pack(side="left")
        self.canvas = tk.Canvas(self, bg="#0d1524", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.show_screen(0)

    def show_screen(self, index):
        if not 0 <= index < len(self.screen_data):
            return
        self.active_screen = index
        self.canvas.delete("all")
        self.draw_components(self.screen_data[index]["components"])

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
            elif kind == "Button":
                canvas.create_rectangle(x, y, x + w, y + h,
                    fill="#2563eb" if props.get("enabled", True) else "#334155",
                    outline="#60a5fa")
                canvas.create_text(x + w // 2, y + h // 2,
                    text=props.get("text", component["name"]), fill="white")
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
