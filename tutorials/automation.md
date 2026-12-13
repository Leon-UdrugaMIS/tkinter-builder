# Automation

Automation can use safe expressions or registered workflow actions.

## 1. Evaluate a condition

Use `evaluate()` for bounded conditional logic:

```python
from automation.condition_evaluator import evaluate

if evaluate("temperature > 70 and running",
            {"temperature": 75, "running": True}):
    print("Condition active")
```

Supported expression operations include arithmetic, comparisons and boolean
logic. Unsupported Python syntax is rejected.

## 2. Create a workflow

```python
from automation.workflow_engine import Workflow, WorkflowEngine

workflow = WorkflowEngine()
workflow.register_action("log-ready", lambda: "Ready")
workflow.add_workflow(Workflow(
    "startup",
    "Startup",
    nodes=[{"action": "log-ready"}],
))
print(workflow.start("startup"))
print(workflow.workflows["startup"].state)
```

## 3. Required workflow nodes

Design the workflow with:

- Start and end
- If, compare and AND/OR/NOT
- Set variable and set tag
- Delay, loop and timer
- Call backend function
- Activate and resolve alarm
- Execute output
- Emit event
- Send state-machine event
- Parallel branch
- Log

## 4. Dangerous output actions

Every Execute Output node must pass through `OutputEngine`. Workflow logic must
not bypass operator permission, station permission or interlocks.

## 5. State machines

```python
from automation.state_machine import StateMachine

motor = StateMachine("IDLE")
motor.add_transition("IDLE", "START", "STARTING", lambda: True)
motor.add_transition("STARTING", "RUNNING_FEEDBACK", "RUNNING", lambda: True)
motor.add_transition("RUNNING", "STOP", "STOPPING", lambda: True)
motor.add_transition("STOPPING", "STOPPED_FEEDBACK", "IDLE", lambda: True)
print(motor.send("START"))
```

State transitions should be guard-controlled and connected to output feedback.
