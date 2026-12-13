# Component Configuration

## General

Set the component name, display text and unique object ID.

## Position and layout

- Position components with absolute X/Y coordinates.
- Set width and height.
- Use anchored layout for left, right, top or bottom movement.
- Use grid layout for evenly spaced components.
- Choose Compact, Tablet, Desktop or Large responsive profiles.

## Behaviour

Independent properties include:

- `enabled`: permits interaction.
- `visible`: hides or shows the component.
- `locked`: prevents designer movement.
- `read_only`: prevents runtime value changes.
- `clickable`: controls click acceptance.
- `focusable`: controls keyboard focus.

Disabled components remain visible but should use a distinguishable appearance.
Designer locking is separate from runtime disabling.

## Behaviour exercise

1. Select a Button.
2. Enable `enabled` for normal interaction.
3. Disable `read_only` if the component exposes a value.
4. Enable `clickable` and `focusable`.
5. Enable `locked` while arranging surrounding components.
6. Clear `visible` to hide the component from runtime preview.

## Data bindings

Open the **Bindings** panel and configure:

- Component property
- Source tag
- Read/write permission
- Conversion expression
- Formatting
- Limits
- Quality handling
- Update rate
- Deadband

Example Gauge binding:

```text
Component: Temperature Gauge
Property: value
Tag: plant.line1.motor1.temperature
Unit: °C
Minimum: 0
Maximum: 120
Deadband: 0.5
Read-only: enabled
```

Two-way bindings must be explicitly permitted. The binding engine must reject
read-only writes.

## Quality handling

The component should show a distinct result for:

- `GOOD`
- `UNCERTAIN`
- `BAD`
- `STALE`
- `DISCONNECTED`

BAD, STALE and DISCONNECTED values must not silently appear as valid live values.
