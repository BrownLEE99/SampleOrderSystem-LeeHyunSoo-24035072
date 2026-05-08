from dataclasses import dataclass
from enum import Enum


class OrderStatus(Enum):
    RESERVED  = "RESERVED"
    REJECTED  = "REJECTED"
    PRODUCING = "PRODUCING"
    CONFIRMED = "CONFIRMED"
    RELEASED  = "RELEASED"


@dataclass
class Order:
    order_id: str
    sample_id: str
    customer: str
    quantity: int
    status: str      # OrderStatus.value 문자열로 저장
    created_at: str  # ISO 8601
    updated_at: str  # ISO 8601
