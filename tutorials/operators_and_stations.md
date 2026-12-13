# Operators, Stations and Kiosk Deployment

## Operator accounts

```python
from security.authentication_engine import AuthenticationEngine

auth = AuthenticationEngine(
    session_timeout=1800,
    max_failed_attempts=5,
    lockout_seconds=300,
)
auth.add_operator("operator1", "change-me", {"operator"})
auth.add_operator("engineer1", "change-me", {"engineer", "operator"})
```

Password hashes use PBKDF2-HMAC-SHA256 with a random per-operator salt.

## Account lockout

Repeated wrong passwords increment the failed-attempt counter. When the limit is
reached, authentication is blocked until unlock or lockout expiry.

```python
auth.unlock("operator1")
```

## MFA and recovery codes

```python
auth.configure_mfa(
    "operator1",
    secret="123456",
    recovery_codes={"recovery-one", "recovery-two"},
)

print(auth.verify_mfa("operator1", "123456"))
print(auth.verify_mfa("operator1", "recovery-one"))
print(auth.verify_mfa("operator1", "recovery-one"))
```

Recovery codes should be one-time use and stored securely.

## Roles

```python
from security.permission_engine import PermissionEngine

permissions = PermissionEngine()
permissions.add_role("Viewer", {"view"})
permissions.add_role("Operator", {"view", "acknowledge", "control"})
permissions.add_role("Engineer", {"view", "acknowledge", "configure", "debug"})
permissions.add_role("Administrator", {
    "view", "acknowledge", "configure", "debug", "admin"
})
```

Use least privilege:

- Viewer: monitoring only
- Operator: approved actions
- Supervisor: alarm oversight
- Engineer: configuration and diagnostics
- Administrator: full administration
- Maintenance: maintenance and diagnostics

## Station sessions

```python
from runtime.station_manager import Station, StationManager

stations = StationManager(session_timeout=1800)
stations.add_station(Station(
    "main-console",
    "Main Operator",
    monitor=0,
    kiosk=True,
    kiosk_mode="full-screen",
    layout_profile="Desktop",
    permissions={"view", "control", "acknowledge"},
    screen_permissions={"Main Screen", "Alarm Screen"},
))

session = stations.login("main-console", "operator1", {"view", "control"})
print(stations.has_permission(session, "control"))
stations.logout(session)
```

An operation requires operator and station permission.

## Independent sessions

Stations must maintain independent:

- Login session
- Window
- Screen permissions
- Navigation history
- Layout profile
- Kiosk restrictions
- Timeout
- Runtime status

## Monitor assignment

```python
from runtime.display_manager import DisplayManager, Monitor

display = DisplayManager()
display.add_monitor(Monitor("primary", 0, 0, 1920, 1080, True))
display.add_monitor(Monitor("secondary", 1920, 0, 1920, 1080, False))
display.assign_station("main-console", "primary")
display.assign_station("alarm-wall", "secondary")
```

Monitor removal should disable or relocate affected stations and log a warning.
Negative desktop coordinates must be retained for multi-monitor layouts.

## Kiosk modes

- Standard: normal desktop window
- Full-screen: hides taskbar and maximizes window
- Restricted presentation: prevents navigation outside approved screens
- OS-managed kiosk: uses operating-system restrictions

Kiosk mode is not a security boundary. Runtime permission checks must still
operate.

## Display wall

```python
from runtime.display_wall import DisplayWall, WallPanel

wall = DisplayWall("operations-wall", "Operations")
wall.add_panel(WallPanel("process", "Main Screen", 0, 0, 1200, 675))
wall.add_panel(WallPanel("alarms", "Alarm Screen", 1200, 0, 720, 405))
wall.read_only = True
```

A display wall may show:

- Process overview
- Alarm summary
- Live graphs
- Connection health
- System status
