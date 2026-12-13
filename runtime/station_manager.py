"""Independent operator station and session management."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Iterable


@dataclass
class Station:
    station_id: str
    name: str
    monitor: int = 0
    kiosk: bool = False
    permissions: set[str] = None
    enabled: bool = True
    kiosk_mode: str = "standard"
    layout_profile: str = "Desktop"
    screen_permissions: set[str] = None

    def __post_init__(self) -> None:
        if self.permissions is None:
            self.permissions = set()
        if self.screen_permissions is None:
            self.screen_permissions = set()


class StationManager:
    def __init__(self, session_timeout: float = 1800) -> None:
        self.session_timeout = session_timeout
        self.stations: dict[str, Station] = {}
        self.sessions: dict[str, dict] = {}

    def add_station(self, station: Station) -> None:
        if not station.enabled:
            raise ValueError("A station must be enabled when added")
        self.stations[station.station_id] = station

    def remove_station(self, station_id: str) -> None:
        self.stations.pop(station_id, None)
        for session_id, session in list(self.sessions.items()):
            if session["station_id"] == station_id:
                del self.sessions[session_id]

    def login(self, station_id: str, username: str, permissions: Iterable[str]) -> str:
        station = self.stations.get(station_id)
        if station is None:
            raise KeyError(f"Unknown station: {station_id}")
        if not station.enabled:
            raise PermissionError("Station is disabled")
        session_id = f"{station_id}:{username}:{time.time_ns()}"
        self.sessions[session_id] = {
            "station_id": station_id,
            "username": username,
            "permissions": set(permissions),
            "expires": time.time() + self.session_timeout,
        }
        return session_id

    def session(self, session_id: str) -> dict | None:
        session = self.sessions.get(session_id)
        if session is None:
            return None
        if time.time() >= session["expires"]:
            del self.sessions[session_id]
            return None
        station = self.stations.get(session["station_id"])
        if station is None or not station.enabled:
            del self.sessions[session_id]
            return None
        return dict(session)

    def logout(self, session_id: str) -> bool:
        return self.sessions.pop(session_id, None) is not None

    def has_permission(self, session_id: str, permission: str) -> bool:
        session = self.session(session_id)
        if session is None:
            return False
        station = self.stations[session["station_id"]]
        return permission in session["permissions"] and permission in station.permissions
