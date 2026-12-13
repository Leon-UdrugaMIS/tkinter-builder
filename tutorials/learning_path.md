# Recommended Learning Path

## Beginner: first application

1. [Installation and Setup](installation.md)
2. [Designer Fundamentals](designer_basics.md)
3. [Component Configuration](component_configuration.md)
4. [Variables and the Tag Database](variables_and_tags.md)
5. [Event Handling](event_handling.md)
6. [Simulation](simulation.md)

Build one Label, one Button, one Gauge and one Indicator. Preview the project
before adding backend or hardware logic.

## Intermediate: HMI and alarms

1. [Advanced Components](advanced_components.md)
2. [Alarm Configuration](alarm_configuration.md)
3. [Alarm Example Walkthrough](alarm_example_walkthrough.md)
4. [I/O and Hardware](io_connections.md)
5. [Output Control](output_control.md)
6. [Testing](testing.md)

Build a process screen with one tank, one motor, one temperature tag and one
alarm. Test the complete sequence using simulator data.

## Advanced: automation and runtime

1. [Backend Programming](backend_development.md)
2. [Automation](automation.md)
3. [Operator Security](security.md)
4. [Multi-Station Deployment](multi_station.md)
5. [Diagnostics and Maintenance](maintenance.md)

Add workflows, state machines, roles and independent station sessions.

## Release engineering

1. [Deployment](deployment.md)
2. [Complete Release Walkthrough](release_walkthrough.md)
3. [Debugging and Troubleshooting](debugging.md)

Validate, package, stage, checksum and test the export before deployment.

## Recommended project sequence

```text
Basic GUI
  -> Dashboard
  -> Industrial HMI
  -> MQTT/HTTP simulation
  -> Alarm system
  -> Machine control
  -> Multi-station application
  -> Deployment package
```
