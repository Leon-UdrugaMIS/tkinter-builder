# Automation

Use `evaluate()` for bounded conditional logic:

```python
from automation.condition_evaluator import evaluate

if evaluate("temperature > 70 and running",
            {"temperature": 75, "running": True}):
    print("Condition active")
```
