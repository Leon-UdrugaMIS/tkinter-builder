# Test Cases

Use `TestEngine` for deterministic project tests.

```python
from core.test_engine import TestEngine, TestCase

engine = TestEngine()
engine.add_case(TestCase(
    "motor-overtemperature",
    "Motor overtemperature",
    action=lambda: 95,
    expected=95,
))
report = engine.run()
print(report.passed, report.failed)
for result in report.results:
    print(result["name"], result["passed"])
```

Reports include passed tests, failed tests, execution time, actual values,
expected values and error details.
