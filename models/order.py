from dataclasses import dataclass
from enum import Enum
from typing import Literal


class OrderStatus(Enum):
    RESERVED  = "RESERVED"
    REJECTED  = "REJECTED"
    PRODUCING = "PRODUCING"
    CONFIRMED = "CONFIRMED"
    RELEASED  = "RELEASED"


OrderStatusLiteral = Literal["RESERVED", "REJECTED", "PRODUCING", "CONFIRMED", "RELEASED"]


@dataclass
class Order:
    order_id: str
    sample_id: str
    customer: str
    quantity: int
    status: OrderStatusLiteral
    created_at: str  # ISO 8601
    updated_at: str  # ISO 8601
