# Variables and the Tag Database

Tags are the authoritative runtime data points. Example tags:

- `plant.line1.motor1.temperature`
- `plant.line1.motor1.running`
- `plant.tank1.level`

Create tags in the project model or inspect them from **Tools > Tag Browser**.
The browser supports searching, filtering, quality display, archiving and JSON export.

Tag quality states are `GOOD`, `UNCERTAIN`, `BAD`, `STALE`, and `DISCONNECTED`.
A BAD, STALE or DISCONNECTED value must not appear as a valid current measurement.

## Build a temperature gauge

1. Add a **Gauge** component.
2. Set its display name to `Motor Temperature`.
3. Set unit to `°C`.
4. Set minimum to `0` and maximum to `120`.
5. Add the tag `plant.line1.motor1.temperature`.
6. Assign a value binding to the Gauge `value` property.
7. Set deadband to `0.5` if small updates should be ignored.
8. Start Runtime Preview and change the tag with a simulator.

## Quality handling

- `GOOD`: display the current value.
- `UNCERTAIN`: display the value with a warning indicator.
- `BAD`: display invalid-data state.
- `STALE`: display stale-data state.
- `DISCONNECTED`: display disconnected state.

Never silently treat a BAD, STALE or DISCONNECTED measurement as good.
