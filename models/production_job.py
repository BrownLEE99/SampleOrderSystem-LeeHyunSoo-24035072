from dataclasses import dataclass
from typing import Optional


@dataclass
class ProductionJob:
    queue_id: str
    order_id: str
    sample_id: str
    shortage: int
    actual_production_qty: int
    total_production_time: float
    enqueued_at: str
    started_at: Optional[str]
    status: str  # "WAITING" | "RUNNING"
