from dataclasses import dataclass


@dataclass
class Sample:
    sample_id: str
    name: str
    avg_production_time: float  # 분/ea
    yield_rate: float           # 0.0 < v <= 1.0
    stock: int                  # 현재 재고 수량 (ea)
