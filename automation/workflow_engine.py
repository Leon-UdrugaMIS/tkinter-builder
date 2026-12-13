"""Small deterministic workflow engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable


@dataclass
class Workflow:
    workflow_id: str
    name: str
    enabled: bool = True
    nodes: list[dict] = field(default_factory=list)
    state: str = "STOPPED"


class WorkflowEngine:
    def __init__(self) -> None:
        self.workflows: dict[str, Workflow] = {}
        self._actions: dict[str, Callable[[], object]] = {}

    def add_workflow(self, workflow: Workflow) -> None:
        self.workflows[workflow.workflow_id] = workflow

    def register_action(self, name: str, action: Callable[[], object]) -> None:
        self._actions[name] = action

    def start(self, workflow_id: str) -> list[object]:
        workflow = self.workflows.get(workflow_id)
        if workflow is None:
            raise KeyError(f"Unknown workflow: {workflow_id}")
        if not workflow.enabled:
            return []
        workflow.state = "RUNNING"
        results: list[object] = []
        for node in workflow.nodes:
            action_name = node.get("action")
            if action_name and action_name in self._actions:
                results.append(self._actions[action_name]())
            elif action_name:
                raise KeyError(f"Unknown workflow action: {action_name}")
        workflow.state = "COMPLETED"
        return results

    def stop(self, workflow_id: str) -> None:
        workflow = self.workflows.get(workflow_id)
        if workflow:
            workflow.state = "STOPPED"
