"""Role and permission authorization."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Role:
    name: str
    permissions: set[str] = field(default_factory=set)


class PermissionEngine:
    def __init__(self) -> None:
        self.roles: dict[str, Role] = {}

    def add_role(self, name: str, permissions: set[str] | None = None) -> None:
        if not name:
            raise ValueError("Role name is required")
        self.roles[name] = Role(name, set(permissions or set()))

    def grant(self, role_name: str, permission: str) -> None:
        role = self.roles.get(role_name)
        if role is None:
            raise KeyError(f"Unknown role: {role_name}")
        role.permissions.add(permission)

    def revoke(self, role_name: str, permission: str) -> None:
        role = self.roles.get(role_name)
        if role is not None:
            role.permissions.discard(permission)

    def permits(self, role_names: set[str], permission: str) -> bool:
        return any(
            permission in self.roles[role_name].permissions
            for role_name in role_names
            if role_name in self.roles
        )
