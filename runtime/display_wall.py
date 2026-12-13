"""Display-wall arrangement and read-only presentation configuration."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class WallPanel:
    panel_id: str
    screen_name: str
    x: int = 0
    y: int = 0
    width: int = 800
    height: int = 600


@dataclass
class DisplayWall:
    wall_id: str
    name: str
    panels: list[WallPanel] = field(default_factory=list)
    read_only: bool = True

    def add_panel(self, panel: WallPanel) -> None:
        if any(existing.panel_id == panel.panel_id for existing in self.panels):
            raise ValueError(f"Duplicate panel ID: {panel.panel_id}")
        self.panels.append(panel)

    def remove_panel(self, panel_id: str) -> bool:
        for index, panel in enumerate(self.panels):
            if panel.panel_id == panel_id:
                del self.panels[index]
                return True
        return False
