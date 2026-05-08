from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ProductionJobStatus(str, Enum):
    WAITING = "WAITING"
    RUNNING = "RUNNING"
    DONE    = "DONE"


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
    status: ProductionJobStatus
