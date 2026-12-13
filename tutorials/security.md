# Operator Security

## Add an operator

```python
from security.authentication_engine import AuthenticationEngine

auth = AuthenticationEngine(session_timeout=1800)
auth.add_operator("engineer", "change-me", {"engineer", "operator"})
session = auth.authenticate("engineer", "change-me")
print(auth.permissions(session))
```

Passwords use PBKDF2 password hashing with a random salt.

## Configure roles

```python
from security.permission_engine import PermissionEngine

permissions = PermissionEngine()
permissions.add_role("Operator", {"acknowledge", "silence", "control_motor"})
permissions.add_role("Engineer", {"configure", "debug"})
print(permissions.permits({"Operator"}, "control_motor"))
```

Runtime authorization must happen inside the Output Engine or backend service,
not only in the designer UI.

## Station and operator permissions

An output command requires both:

1. The operator session permission.
2. The station permission.

Missing either permission rejects the command.

## Audit

```python
from security.security_audit import SecurityAudit

audit = SecurityAudit("logs/security.jsonl")
audit.record("login", "engineer", station="main-console")
```

Audit login, logout, alarm acknowledgement, output commands and configuration
changes.
