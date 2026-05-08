# Phase 1: Models

> 역할: 데이터 구조 정의만. 비즈니스 로직 없음.  
> 위치: `models/`  
> 의존성: 없음 (순수 데이터 클래스)

---

## 1. `models/__init__.py`

```python
from models.sample import Sample
from models.order import Order, OrderStatus
from models.production_job import ProductionJob
```

---

## 2. `models/sample.py`

### 책임
시료(Sample) 한 건의 데이터 구조를 정의한다.

### 전체 코드

```python
from dataclasses import dataclass


@dataclass
class Sample:
    sample_id: str
    name: str
    avg_production_time: float  # 분/ea
    yield_rate: float           # 0.0 < v <= 1.0
    stock: int                  # 현재 재고 수량 (ea)
```

### 필드 상세

| 필드 | 타입 | 예시 | 제약 |
|------|------|------|------|
| `sample_id` | `str` | `"S-001"` | 고유 ID, 시스템 채번 |
| `name` | `str` | `"실리콘 웨이퍼-8인치"` | 비어있지 않아야 함 |
| `avg_production_time` | `float` | `0.5` | > 0.0 (분/ea) |
| `yield_rate` | `float` | `0.92` | 0.0 < v <= 1.0 |
| `stock` | `int` | `480` | >= 0 |

### 주의사항
- 유효성 검사는 `SampleController`에서 수행. Model은 검사하지 않는다.
- `stock` 차감/증가도 Controller에서 처리 후 Repository를 통해 저장.

---

## 3. `models/order.py`

### 책임
주문(Order) 한 건의 데이터 구조와 주문 상태 열거형을 정의한다.

### 전체 코드

```python
from dataclasses import dataclass
from enum import Enum


class OrderStatus(Enum):
    RESERVED  = "RESERVED"   # 주문 접수 완료
    REJECTED  = "REJECTED"   # 주문 거절
    PRODUCING = "PRODUCING"  # 생산 중 (재고 부족으로 생산 큐 등록)
    CONFIRMED = "CONFIRMED"  # 출고 대기 (재고 확보 완료)
    RELEASED  = "RELEASED"   # 출고 완료


@dataclass
class Order:
    order_id: str    # ORD-YYYYMMDD-XXXX
    sample_id: str
    customer: str
    quantity: int
    status: str      # OrderStatus.value 문자열로 저장
    created_at: str  # ISO 8601: "2026-05-08T09:32:15"
    updated_at: str  # ISO 8601: 상태 변경 시 갱신
```

### 필드 상세

| 필드 | 타입 | 예시 | 설명 |
|------|------|------|------|
| `order_id` | `str` | `"ORD-20260508-0043"` | 자동 채번 |
| `sample_id` | `str` | `"S-001"` | 등록된 시료 ID 참조 |
| `customer` | `str` | `"삼성전자 파운드리"` | 고객명 |
| `quantity` | `int` | `200` | 주문 수량 (>= 1) |
| `status` | `str` | `"RESERVED"` | `OrderStatus.value` |
| `created_at` | `str` | `"2026-05-08T09:32:15"` | 주문 생성 시각 |
| `updated_at` | `str` | `"2026-05-08T10:15:30"` | 마지막 상태 변경 시각 |

### 상태 전이 다이어그램

```
[RESERVED] ──승인+재고충분──→ [CONFIRMED] ──출고처리──→ [RELEASED]
     │                              ↑
     │──승인+재고부족──→ [PRODUCING] ──생산완료──┘
     │
     └──거절──→ [REJECTED]
```

### `status` 필드 설계 결정
- `OrderStatus` Enum이 아닌 `str`로 저장하는 이유: JSON 직렬화 시 `.value` 변환 없이 바로 사용 가능.
- 비교 시: `order.status == OrderStatus.CONFIRMED.value`

---

## 4. `models/production_job.py`

### 책임
생산라인 큐에 등록된 생산 작업(ProductionJob) 한 건의 데이터 구조를 정의한다.

### 전체 코드

```python
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ProductionJobStatus(str, Enum):
    WAITING = "WAITING"
    RUNNING = "RUNNING"
    DONE    = "DONE"


@dataclass
class ProductionJob:
    queue_id: str               # PQ-YYYYMMDD-XXXX
    order_id: str               # 연결된 주문 ID
    sample_id: str              # 생산할 시료 ID
    shortage: int               # 부족분 = 주문량 - 승인 시점 재고
    actual_production_qty: int  # 실 생산량 = ceil(shortage / (yield_rate * 0.9))
    total_production_time: float  # 총 생산시간(분) = avg_production_time * actual_qty
    enqueued_at: str            # 큐 등록 시각 (ISO 8601)
    started_at: Optional[str]   # 생산 시작 시각 (ISO 8601), WAITING 중에는 None
    status: ProductionJobStatus  # WAITING | RUNNING | DONE
```

### 필드 상세

| 필드 | 타입 | 예시 | 설명 |
|------|------|------|------|
| `queue_id` | `str` | `"PQ-20260508-0001"` | 자동 채번 |
| `order_id` | `str` | `"ORD-20260508-0043"` | 연결된 주문 |
| `sample_id` | `str` | `"S-003"` | 생산할 시료 |
| `shortage` | `int` | `170` | 주문량 - 승인 시점 재고 |
| `actual_production_qty` | `int` | `206` | 수율 버퍼 포함 실 생산량 |
| `total_production_time` | `float` | `165.0` | 분 단위 |
| `enqueued_at` | `str` | `"2026-05-08T09:35:00"` | FIFO 정렬 기준 |
| `started_at` | `str \| None` | `"2026-05-08T09:40:00"` | 완료 판정 기준 시각 |
| `status` | `ProductionJobStatus` | `"RUNNING"` | `WAITING` / `RUNNING` / `DONE` |

### `status` 상태 의미

| 값 | 의미 | `started_at` |
|----|------|--------------|
| `"WAITING"` | 큐에 대기 중, 아직 처리 시작 전 | `None` |
| `"RUNNING"` | 현재 생산 중 (항상 1건 이하) | ISO 8601 문자열 |
| `"DONE"` | 생산 완료 (tick()에서 _complete_job 후 전환) | ISO 8601 문자열 |

### 생산량 계산 공식 (참고)

```python
import math

shortage              = quantity - stock
actual_production_qty = math.ceil(shortage / (yield_rate * 0.9))
total_production_time = avg_production_time * actual_production_qty
```

- 수율 오차 10% 버퍼(`* 0.9`)를 포함하여 실제로 필요한 것보다 더 많이 생산.
- 계산은 `ProductionController`에서 수행하고 이 모델에는 결과값만 저장.

---

## 5. JSON 직렬화 / 역직렬화 패턴

Repository에서 `dataclass ↔ dict` 변환 시 사용하는 패턴 (Model 코드에는 포함하지 않음).

### dict → dataclass (역직렬화)

```python
from dataclasses import asdict
from models.sample import Sample

def _to_sample(d: dict) -> Sample:
    return Sample(**d)
```

### dataclass → dict (직렬화)

```python
from dataclasses import asdict

def _from_sample(sample: Sample) -> dict:
    return asdict(sample)
```

### `Optional[str]` 필드 주의사항

`ProductionJob.started_at`은 `None`일 수 있음.  
JSON에서는 `null`로 저장되며 역직렬화 시 그대로 `None`으로 복원됨.

---

## 6. 구현 체크리스트

- [x] `models/__init__.py` 작성
- [x] `models/sample.py` — `Sample` dataclass 정의
- [x] `models/order.py` — `OrderStatus` Enum + `Order` dataclass 정의
- [x] `models/production_job.py` — `ProductionJob` dataclass 정의
- [x] 모든 필드에 타입 힌트 적용 확인
- [x] docstring 없음 확인 (함수명/타입으로 의도 표현)
- [x] 비즈니스 로직 없음 확인
