# Variables and the Tag Database

Tags are the authoritative runtime data points. Example tags:

- `plant.line1.motor1.temperature`
- `plant.line1.motor1.running`
- `plant.tank1.level`

Create tags in the project model or inspect them from **Tools > Tag Browser**.

Tag quality states are `GOOD`, `UNCERTAIN`, `BAD`, `STALE`, and `DISCONNECTED`.
A BAD, STALE or DISCONNECTED value must not appear as a valid current measurement.
