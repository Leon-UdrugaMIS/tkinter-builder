"""Deterministic project test-case runner."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable


@dataclass
class TestCase:
    test_id: str
    name: str
    setup: Callable[[], None] | None = None
    action: Callable[[], object] | None = None
    expected: object = None
    teardown: Callable[[], None] | None = None


@dataclass
class TestReport:
    passed: int = 0
    failed: int = 0
    execution_time: float = 0.0
    results: list[dict] = field(default_factory=list)


class TestEngine:
    def __init__(self) -> None:
        self.cases: dict[str, TestCase] = {}

    def add_case(self, test_case: TestCase) -> None:
        if not test_case.test_id:
            raise ValueError("Test ID is required")
        self.cases[test_case.test_id] = test_case

    def run(self) -> TestReport:
        report = TestReport()
        started = time.monotonic()
        for test_id, test_case in self.cases.items():
            case_started = time.monotonic()
            error = ""
            actual = None
            try:
                if test_case.setup:
                    test_case.setup()
                actual = test_case.action() if test_case.action else None
                passed = actual == test_case.expected
            except Exception as exc:
                passed = False
                error = f"{type(exc).__name__}: {exc}"
            finally:
                if test_case.teardown:
                    try:
                        test_case.teardown()
                    except Exception as exc:
                        passed = False
                        error = f"{type(exc).__name__}: {exc}"
            elapsed = time.monotonic() - case_started
            if passed:
                report.passed += 1
            else:
                report.failed += 1
            report.results.append({
                "test_id": test_id,
                "name": test_case.name,
                "passed": passed,
                "actual": actual,
                "expected": test_case.expected,
                "error": error,
                "execution_time": elapsed,
            })
        report.execution_time = time.monotonic() - started
        return report
