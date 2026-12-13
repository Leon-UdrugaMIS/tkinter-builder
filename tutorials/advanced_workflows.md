# Advanced Workflows and State Machines

## Workflow model

A workflow is a named sequence of nodes. Nodes may call actions, evaluate
conditions and publish events.

```python
from automation.workflow_engine import Workflow, WorkflowEngine

engine = WorkflowEngine()
engine.register_action("inspect", lambda: "inspection complete")
engine.add_workflow(Workflow(
    "maintenance-start",
    "Maintenance Startup",
    nodes=[
        {"type": "Start"},
        {"type": "If", "condition": True, "action": "inspect"},
        {"type": "End"},
    ],
))

print(engine.start("maintenance-start"))
print(engine.history)
```

## Node types

### Start and End

Start initializes execution. End completes execution.

### If

If executes or skips its branch according to a condition.

```python
{"type": "If", "condition": temperature > 70, "action": "raise_alarm"}
```

Do not place output commands directly in a workflow branch. Use the configured
Output Engine command path.

### Compare

Compare one value to another using a configured operator:

- Equal
- Not equal
- Less than
- Less than or equal
- Greater than
- Greater than or equal

### AND, OR and NOT

Use these nodes to combine safe boolean conditions.

### Set variable

Set application runtime state. Variables are separate from Tag Database values.

### Set tag

Set a tag only when the tag is writable and permissions allow it.

### Delay

Delay a workflow without blocking the Tkinter UI. A production implementation
should schedule the continuation in a background task.

### Loop

Loops require:

- Maximum iteration count
- Exit condition
- Timeout
- Cancellation handling

Never allow an unbounded loop to block UI or output processing.

### Call function

Call a function through `FunctionRegistry` and validate parameters before
execution.

### Alarm nodes

Activate or resolve alarms through `AlarmEngine`.

### Execute output

The node must name a configured output command. It must not contain a raw
MQTT, Modbus or HTTP payload.

### Emit event

Publish through `EventBus` for decoupled observers.

### Parallel

Parallel branches are independent and must join before workflow completion.

### State machine

Send a named event to a state machine.

### Log

Write a structured event to the central journal and logger.

## Workflow validation

A workflow should be rejected if:

- It has no Start or End node.
- A branch has no valid target.
- A function is not registered.
- A tag is unknown or read-only.
- A command is unknown.
- A loop has no bound or timeout.
- A node uses a dangerous output without confirmation rules.

## State machine example

```python
from automation.state_machine import StateMachine

motor = StateMachine("IDLE")
motor.add_transition("IDLE", "START", "STARTING", lambda: True)
motor.add_transition("STARTING", "RUNNING_FEEDBACK", "RUNNING", lambda: True)
motor.add_transition("RUNNING", "STOP", "STOPPING", lambda: True)
motor.add_transition("STOPPING", "STOPPED_FEEDBACK", "IDLE", lambda: True)
motor.add_transition("IDLE", "FAULT", "FAULT", lambda: True)

print(motor.send("START"))
print(motor.send("RUNNING_FEEDBACK"))
motor.reset()
```

## Entry and exit actions

Every state may have entry and exit actions:

- Entry: validate feedback and announce state.
- Exit: cancel timers or clear transient state.
- Error: enter a fault state and inhibit further outputs.

## Breakpoints and stepping

The visual editor should support:

- Breakpoint on node
- Step one node
- Step over branch
- Continue
- Inspect variables
- Inspect tags
- Inspect state
- Inspect execution history
- Cancel workflow
