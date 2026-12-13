# Multi-Station Deployment

Each station should have an independent session and station permission set.

```python
from runtime.station_manager import Station, StationManager

stations = StationManager(session_timeout=1800)
stations.add_station(Station(
    "main-console",
    "Main Operator",
    monitor=0,
    kiosk=True,
    permissions={"operator", "acknowledge"},
))
session = stations.login("main-console", "operator", {"operator"})
print(stations.has_permission(session, "operator"))
```

Station permissions and operator permissions must both allow an operation.
