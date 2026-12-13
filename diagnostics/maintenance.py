"""Equipment maintenance plans and work orders."""

from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class WorkOrder:
    work_order_id: str
    equipment_id: str
    description: str
    status: str = "OPEN"
    assignee: str = ""
    completed_at: float | None = None


@dataclass
class MaintenancePlan:
    equipment_id: str
    description: str
    interval_hours: float
    operating_hours: float = 0.0
    due_at_hours: float = field(init=False)

    def __post_init__(self) -> None:
        self.due_at_hours = self.operating_hours + self.interval_hours

    def update_hours(self, hours: float) -> None:
        self.operating_hours += max(0, hours)

    def is_due(self) -> bool:
        return self.operating_hours >= self.due_at_hours


class MaintenanceManager:
    def __init__(self) -> None:
        self.plans: dict[str, MaintenancePlan] = {}
        self.work_orders: dict[str, WorkOrder] = {}

    def add_plan(self, plan: MaintenancePlan) -> None:
        self.plans[plan.equipment_id] = plan

    def due_plans(self) -> list[MaintenancePlan]:
        return [plan for plan in self.plans.values() if plan.is_due()]

    def create_work_order(self, work_order_id: str, equipment_id: str,
                          description: str, assignee: str = "") -> WorkOrder:
        if work_order_id in self.work_orders:
            raise KeyError(f"Duplicate work order: {work_order_id}")
        order = WorkOrder(work_order_id, equipment_id, description, assignee=assignee)
        self.work_orders[work_order_id] = order
        return order

    def complete_work_order(self, work_order_id: str) -> bool:
        order = self.work_orders.get(work_order_id)
        if order is None:
            return False
        order.status = "COMPLETED"
        order.completed_at = time.time()
        return True
