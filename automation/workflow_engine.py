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
        self.history: list[dict] = []
        self.cancelled_workflows: set[str] = set()
        self.execution_index: dict[str, int] = {}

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
        if workflow_id in self.cancelled_workflows:
            self.cancelled_workflows.remove(workflow_id)
        for index, node in enumerate(workflow.nodes):
            if workflow_id in self.cancelled_workflows:
                workflow.state = "CANCELLED"
                self.history.append({
                    "workflow_id": workflow_id,
                    "node_index": index,
                    "state": "CANCELLED",
                })
                return results
            self.execution_index[workflow_id] = index
            node_type = node.get("type", "")
            if node_type == "If":
                condition = node.get("condition", False)
                if not bool(condition):
                    continue
            action_name = node.get("action")
            if action_name and action_name in self._actions:
                results.append(self._actions[action_name]())
            elif action_name:
                raise KeyError(f"Unknown workflow action: {action_name}")
            self.history.append({
                "workflow_id": workflow_id,
                "node_index": index,
                "node_type": node_type or "action",
                "state": "EXECUTED",
            })
        workflow.state = "COMPLETED"
        return results

    def stop(self, workflow_id: str) -> None:
        workflow = self.workflows.get(workflow_id)
        if workflow:
            workflow.state = "STOPPED"
            self.cancelled_workflows.add(workflow_id)
