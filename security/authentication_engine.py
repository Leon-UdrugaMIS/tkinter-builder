"""Small, dependency-free operator authentication service."""

from __future__ import annotations

import hashlib
import hmac
import time
import os
from dataclasses import dataclass, field


@dataclass
class Operator:
    username: str
    password_hash: str
    roles: set[str] = field(default_factory=set)
    salt: str = ""


class AuthenticationEngine:
    def __init__(self, session_timeout: float = 1800) -> None:
        self.operators: dict[str, Operator] = {}
        self.session_timeout = session_timeout
        self.sessions: dict[str, tuple[str, float]] = {}

    @staticmethod
    def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
        actual_salt = salt or os.urandom(16).hex()
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), actual_salt.encode("ascii"), 100_000
        ).hex()
        return actual_salt, digest

    def add_operator(self, username: str, password: str, roles: set[str] | None = None) -> None:
        salt, digest = self.hash_password(password)
        self.operators[username] = Operator(username, digest, set(roles or {"operator"}), salt)

    def authenticate(self, username: str, password: str) -> str | None:
        operator = self.operators.get(username)
        if operator is None:
            return None
        _, candidate = self.hash_password(password, operator.salt)
        if not hmac.compare_digest(operator.password_hash, candidate):
            return None
        session_id = hashlib.sha256(f"{username}:{time.time_ns()}".encode()).hexdigest()
        self.sessions[session_id] = (username, time.time() + self.session_timeout)
        return session_id

    def session_user(self, session_id: str) -> str | None:
        session = self.sessions.get(session_id)
        if session is None:
            return None
        username, expires = session
        if time.time() >= expires:
            del self.sessions[session_id]
            return None
        return username

    def permissions(self, session_id: str) -> set[str]:
        username = self.session_user(session_id)
        if username is None:
            return set()
        return set(self.operators[username].roles)
