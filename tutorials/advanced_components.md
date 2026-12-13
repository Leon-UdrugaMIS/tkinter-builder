# Advanced Components

## Gauges

Gauges support name, unit, minimum, maximum and value regions.
For example:

- `0-40`: Green
- `40-70`: Yellow
- `70-100`: Red

Configure the display name and unit instead of exposing internal tag IDs.

## Graphs

Graphs support:

- Line and area styles
- Multiple datasets
- Axis labels
- Minimum and maximum values
- Grid divisions
- Legends
- Live updates

## Indicators

Light indicators support independent ON and OFF colors. For example:

- Power: red when ON
- Connection: blue when ON
- Running: green when ON
- Warning: yellow when ON

RGB indicators may be controlled from backend functions or data bindings.

## Industrial symbols

Motor, pump, valve, tank, pipe and sensor components support independent
visual state, tag bindings and disabled/hidden behavior.
