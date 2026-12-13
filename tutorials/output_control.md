# Output Control

Components must not publish arbitrary hardware commands. All equipment changes must pass through `OutputEngine`.

Every command rechecks operator permission, station permission, operating mode, confirmation and interlocks.
A stale or missing interlock fails closed.

The `emergency_inhibit` property blocks configured commands. It is software protection only and is not a replacement for a physical emergency stop or safety PLC.
