# Phase 3: Controllers

> 역할: 비즈니스 로직 처리. View와 Repository 사이 조정.  
> 위치: `controllers/`  
> 의존성: `models/`, `repositories/`

---

## 1. `controllers/__init__.py`

```python
from controllers.sample_controller import SampleController
from controllers.order_controller import OrderController
from controllers.production_controller import ProductionController
from controllers.release_controller import ReleaseController
```

---

## 2. `controllers/sample_controller.py`

### 책임
시료 등록, 조회, 검색 비즈니스 로직. 입력 유효성 검사 포함.

### 전체 코드

```python
from models.sample import Sample
from repositories.sample_repository import SampleRepository


class SampleController:
    def __init__(self, sample_repo: SampleRepository) -> None:
        self._repo = sample_repo

    def register_sample(
        self,
        name: str,
        avg_production_time: float,
        yield_rate: float,
        stock: int,
    ) -> Sample:
        if not name.strip():
            raise ValueError("시료명을 입력하세요.")
        if avg_production_time <= 0:
            raise ValueError("평균 생산시간은 0보다 커야 합니다.")
        if not (0.0 < yield_rate <= 1.0):
            raise ValueError("수율은 0.0 초과 1.0 이하여야 합니다.")
        if stock < 0:
            raise ValueError("재고는 0 이상이어야 합니다.")

        all_samples = self._repo.find_all()
        sample_id = f"S-{str(len(all_samples) + 1).zfill(3)}"
        sample = Sample(
            sample_id=sample_id,
            name=name.strip(),
            avg_production_time=avg_production_time,
            yield_rate=yield_rate,
            stock=stock,
        )
        self._repo.save(sample)
        return sample

    def get_all_samples(self) -> list[Sample]:
        return self._repo.find_all()

    def total_stock(self) -> int:
        return sum(s.stock for s in self._repo.find_all())

    def get_sample_by_id(self, sample_id: str) -> Sample | None:
        return self._repo.find_by_id(sample_id)

    def search_samples(self, keyword: str) -> list[Sample]:
        keyword_lower = keyword.strip().lower()
        return [
            s for s in self._repo.find_all()
            if keyword_lower in s.name.lower() or keyword_lower in s.sample_id.lower()
        ]
```

### 메서드 명세

| 메서드 | 파라미터 | 반환 | 예외 |
|--------|----------|------|------|
| `register_sample(name, avg_time, yield_rate, stock)` | `str, float, float, int` | `Sample` | `ValueError` (유효성 실패) |
| `get_all_samples()` | — | `list[Sample]` | — |
| `total_stock()` | — | `int` | — |
| `get_sample_by_id(sample_id)` | `str` | `Sample \| None` | — |
| `search_samples(keyword)` | `str` | `list[Sample]` | — |

### 유효성 검사 규칙

| 필드 | 규칙 | 오류 메시지 |
|------|------|------------|
| `name` | 비어있지 않아야 함 | `"시료명을 입력하세요."` |
| `avg_production_time` | > 0.0 | `"평균 생산시간은 0보다 커야 합니다."` |
| `yield_rate` | 0.0 < v <= 1.0 | `"수율은 0.0 초과 1.0 이하여야 합니다."` |
| `stock` | >= 0 | `"재고는 0 이상이어야 합니다."` |

### 시료 ID 채번 규칙

```python
sample_id = f"S-{str(len(all_samples) + 1).zfill(3)}"
# 예: S-001, S-002, ..., S-010, ...
```

---

## 3. `controllers/order_controller.py`

### 책임
주문 생성, 승인(재고 분기), 거절 처리. 상태 전이의 핵심 로직.

### 전체 코드

```python
import math
from datetime import datetime
from models.order import Order, OrderStatus
from models.production_job import ProductionJob, ProductionJobStatus
from models.sample import Sample
from repositories.order_repository import OrderRepository
from repositories.sample_repository import SampleRepository
from repositories.production_repository import ProductionRepository
from utils.datetime_utils import now_str

PRODUCTION_EFFICIENCY_FACTOR: float = 0.9


class OrderController:
    def __init__(
        self,
        order_repo: OrderRepository,
        sample_repo: SampleRepository,
        production_repo: ProductionRepository,
    ) -> None:
        self._order_repo = order_repo
        self._sample_repo = sample_repo
        self._production_repo = production_repo

    def create_order(self, sample_id: str, customer: str, quantity: int) -> Order:
        if not customer.strip():
            raise ValueError("고객명을 입력하세요.")
        if quantity < 1:
            raise ValueError("주문 수량은 1 이상이어야 합니다.")
        if self._sample_repo.find_by_id(sample_id) is None:
            raise ValueError(f"존재하지 않는 시료 ID입니다: {sample_id}")

        all_orders = self._order_repo.find_all()
        date_str = datetime.now().strftime("%Y%m%d")
        sequence = str(len(all_orders) + 1).zfill(4)
        order_id = f"ORD-{date_str}-{sequence}"
        now = now_str()

        order = Order(
            order_id=order_id,
            sample_id=sample_id,
            customer=customer.strip(),
            quantity=quantity,
            status=OrderStatus.RESERVED.value,
            created_at=now,
            updated_at=now,
        )
        self._order_repo.save(order)
        return order

    def get_all_orders(self) -> list[Order]:
        return self._order_repo.find_all()

    def get_reserved_orders(self) -> list[Order]:
        return self._order_repo.find_by_status(OrderStatus.RESERVED.value)

    def count_by_status(self) -> dict[str, int]:
        counts = {status.value: 0 for status in OrderStatus}
        for o in self._order_repo.find_all():
            if o.status in counts:
                counts[o.status] += 1
        return counts

    def approve_order(self, order_id: str) -> dict:
        order = self._order_repo.find_by_id(order_id)
        if order is None:
            raise ValueError(f"존재하지 않는 주문번호입니다: {order_id}")
        if order.status != OrderStatus.RESERVED.value:
            raise ValueError(f"RESERVED 상태인 주문만 승인할 수 있습니다. 현재 상태: {order.status}")

        sample = self._sample_repo.find_by_id(order.sample_id)

        if sample.stock >= order.quantity:
            return self._approve_with_stock(order, sample)
        return self._approve_with_production(order, sample)

    def _approve_with_stock(self, order: Order, sample: Sample) -> dict:
        now = now_str()
        sample.stock -= order.quantity
        order.status = OrderStatus.CONFIRMED.value
        order.updated_at = now
        self._sample_repo.save(sample)
        self._order_repo.save(order)
        return {"result": "CONFIRMED", "order": order, "sample": sample}

    def _approve_with_production(self, order: Order, sample: Sample) -> dict:
        now = now_str()
        shortage = order.quantity - sample.stock
        actual_qty = math.ceil(shortage / (sample.yield_rate * PRODUCTION_EFFICIENCY_FACTOR))
        total_time = sample.avg_production_time * actual_qty

        all_jobs = self._production_repo.find_all()
        date_str = datetime.now().strftime("%Y%m%d")
        queue_id = f"PQ-{date_str}-{str(len(all_jobs) + 1).zfill(4)}"

        running = self._production_repo.find_running()
        job_status = ProductionJobStatus.WAITING if running is not None else ProductionJobStatus.RUNNING
        started_at = now if job_status == ProductionJobStatus.RUNNING else None

        job = ProductionJob(
            queue_id=queue_id,
            order_id=order.order_id,
            sample_id=order.sample_id,
            shortage=shortage,
            actual_production_qty=actual_qty,
            total_production_time=total_time,
            enqueued_at=now,
            started_at=started_at,
            status=job_status,
        )
        order.status = OrderStatus.PRODUCING.value
        order.updated_at = now
        self._production_repo.save(job)
        self._order_repo.save(order)
        return {"result": "PRODUCING", "order": order, "job": job, "sample": sample}

    def reject_order(self, order_id: str) -> Order:
        order = self._order_repo.find_by_id(order_id)
        if order is None:
            raise ValueError(f"존재하지 않는 주문번호입니다: {order_id}")
        if order.status != OrderStatus.RESERVED.value:
            raise ValueError(f"RESERVED 상태인 주문만 거절할 수 있습니다. 현재 상태: {order.status}")

        order.status = OrderStatus.REJECTED.value
        order.updated_at = now_str()
        self._order_repo.save(order)
        return order
```

### 메서드 명세

| 메서드 | 파라미터 | 반환 | 예외 |
|--------|----------|------|------|
| `create_order(sample_id, customer, quantity)` | `str, str, int` | `Order` | `ValueError` |
| `get_all_orders()` | — | `list[Order]` | — |
| `get_reserved_orders()` | — | `list[Order]` | — |
| `count_by_status()` | — | `dict[str, int]` | — |
| `approve_order(order_id)` | `str` | `dict` | `ValueError` |
| `reject_order(order_id)` | `str` | `Order` | `ValueError` |

### `approve_order()` 반환값 구조

**재고 충분 시 (CONFIRMED):**
```python
{
    "result": "CONFIRMED",
    "order": Order,    # 상태가 CONFIRMED로 변경된 주문
    "sample": Sample,  # 재고가 차감된 시료
}
```

**재고 부족 시 (PRODUCING):**
```python
{
    "result": "PRODUCING",
    "order": Order,          # 상태가 PRODUCING으로 변경된 주문
    "job": ProductionJob,    # 생성된 생산 작업
    "sample": Sample,        # 변경 없는 시료 (재고 차감 없음)
}
```

### 승인 로직 흐름도

```
approve_order(order_id)
    │
    ├─ 주문 조회 (없으면 ValueError)
    ├─ 상태 RESERVED 확인 (아니면 ValueError)
    ├─ 시료 조회
    │
    ├─ sample.stock >= order.quantity ?
    │   ├─ YES → stock -= quantity
    │   │        order.status = CONFIRMED
    │   │        save(sample), save(order)
    │   │        return {"result": "CONFIRMED", ...}
    │   │
    │   └─ NO  → shortage = quantity - stock
    │            actual_qty = ceil(shortage / (yield_rate * 0.9))
    │            total_time = avg_time * actual_qty
    │            job.status = RUNNING (큐 비어있음) or WAITING
    │            order.status = PRODUCING
    │            save(job), save(order)
    │            return {"result": "PRODUCING", ...}
```

### 주문번호 채번

```python
date_str = datetime.now().strftime("%Y%m%d")
sequence = str(len(all_orders) + 1).zfill(4)
order_id = f"ORD-{date_str}-{sequence}"
# 예: ORD-20260508-0001, ORD-20260508-0043
```

---

## 4. `controllers/production_controller.py`

### 책임
생산라인 시뮬레이션 tick 처리. 완료된 작업 감지 → CONFIRMED 전환. 대기 → 실행 전환.

### 전체 코드

```python
from datetime import datetime, timedelta
from models.order import OrderStatus
from models.production_job import ProductionJob, ProductionJobStatus
from repositories.order_repository import OrderRepository
from repositories.sample_repository import SampleRepository
from repositories.production_repository import ProductionRepository
from utils.datetime_utils import now_str, parse_dt


class ProductionController:
    def __init__(
        self,
        production_repo: ProductionRepository,
        order_repo: OrderRepository,
        sample_repo: SampleRepository,
    ) -> None:
        self._production_repo = production_repo
        self._order_repo = order_repo
        self._sample_repo = sample_repo

    def tick(self) -> list:
        completed_orders = []
        running = self._production_repo.find_running()

        if running is None:
            self._start_next_waiting()
            return completed_orders

        started_at = parse_dt(running.started_at)
        elapsed = (datetime.now() - started_at).total_seconds() / 60

        if elapsed >= running.total_production_time:
            self._complete_job(running)
            completed_orders.append(running.order_id)
            self._start_next_waiting()

        return completed_orders

    def _complete_job(self, job: ProductionJob) -> None:
        now = now_str()
        order = self._order_repo.find_by_id(job.order_id)
        sample = self._sample_repo.find_by_id(job.sample_id)

        sample.stock += job.actual_production_qty - order.quantity
        self._sample_repo.save(sample)

        order.status = OrderStatus.CONFIRMED.value
        order.updated_at = now
        self._order_repo.save(order)

        job.status = ProductionJobStatus.DONE
        self._production_repo.save(job)

    def _start_next_waiting(self) -> None:
        waiting = self._production_repo.find_waiting()
        if not waiting:
            return
        next_job = waiting[0]
        next_job.status = ProductionJobStatus.RUNNING
        next_job.started_at = now_str()
        self._production_repo.save(next_job)

    def get_production_status(self) -> dict:
        running = self._production_repo.find_running()
        waiting = self._production_repo.find_waiting()

        running_info = None
        if running is not None:
            started_at = parse_dt(running.started_at)
            elapsed = (datetime.now() - started_at).total_seconds() / 60
            progress = min(elapsed / running.total_production_time * 100, 100.0)
            remaining = max(running.total_production_time - elapsed, 0)
            estimated_end = datetime.now() + timedelta(minutes=remaining)
            order = self._order_repo.find_by_id(running.order_id)
            sample = self._sample_repo.find_by_id(running.sample_id)
            running_info = {
                "job": running,
                "order": order,
                "sample": sample,
                "progress": round(progress, 1),
                "estimated_end": estimated_end.strftime("%Y-%m-%d %H:%M:%S"),
            }

        waiting_info = []
        cumulative_minutes = 0.0
        if running is not None:
            started_at = parse_dt(running.started_at)
            elapsed = (datetime.now() - started_at).total_seconds() / 60
            cumulative_minutes = max(running.total_production_time - elapsed, 0)

        for i, job in enumerate(waiting):
            cumulative_minutes += job.total_production_time
            est_end = datetime.now() + timedelta(minutes=cumulative_minutes)
            order = self._order_repo.find_by_id(job.order_id)
            sample = self._sample_repo.find_by_id(job.sample_id)
            waiting_info.append({
                "rank": i + 1,
                "job": job,
                "order": order,
                "sample": sample,
                "estimated_end": est_end.strftime("%Y-%m-%d %H:%M:%S"),
            })

        return {"running": running_info, "waiting": waiting_info}
```

### 메서드 명세

| 메서드 | 파라미터 | 반환 | 설명 |
|--------|----------|------|------|
| `tick()` | — | `list[str]` | 완료된 order_id 목록 반환 |
| `get_production_status()` | — | `dict` | 현재 생산 상태 전체 |

### `tick()` 호출 시점

```
main.py 메인 루프
    └─ while True:
           production_controller.tick()  ← 매 루프 최상단
           choice = show_dashboard_and_menu(...)
           ...
```

### 생산 완료 판정

```python
elapsed = (datetime.now() - started_at).total_seconds() / 60
is_done = elapsed >= total_production_time
```

- `started_at`은 ISO 8601 문자열 → `datetime.fromisoformat()` 변환 필수.
- 백그라운드 스레드 없이 메뉴 진입 시마다 시간 기반으로 판정.

### `get_production_status()` 반환 구조

```python
{
    "running": {
        "job": ProductionJob,
        "order": Order,
        "sample": Sample,
        "progress": 72.3,                       # % (0.0 ~ 100.0)
        "estimated_end": "2026-05-08 16:45:00",
    } | None,
    "waiting": [
        {
            "rank": 1,
            "job": ProductionJob,
            "order": Order,
            "sample": Sample,
            "estimated_end": "2026-05-08 17:10:00",
        },
        ...
    ]
}
```

---

## 5. `controllers/release_controller.py`

### 책임
CONFIRMED 상태 주문을 출고(RELEASED) 처리한다.

### 전체 코드

```python
from models.order import Order, OrderStatus
from repositories.order_repository import OrderRepository
from utils.datetime_utils import now_str


class ReleaseController:
    def __init__(self, order_repo: OrderRepository) -> None:
        self._order_repo = order_repo

    def get_confirmed_orders(self) -> list[Order]:
        return self._order_repo.find_by_status(OrderStatus.CONFIRMED.value)

    def release_order(self, order_id: str) -> Order:
        order = self._order_repo.find_by_id(order_id)
        if order is None:
            raise ValueError(f"존재하지 않는 주문번호입니다: {order_id}")
        if order.status != OrderStatus.CONFIRMED.value:
            raise ValueError(f"CONFIRMED 상태인 주문만 출고 처리할 수 있습니다. 현재 상태: {order.status}")

        order.status = OrderStatus.RELEASED.value
        order.updated_at = now_str()
        self._order_repo.save(order)
        return order
```

### 메서드 명세

| 메서드 | 파라미터 | 반환 | 예외 |
|--------|----------|------|------|
| `get_confirmed_orders()` | — | `list[Order]` | — |
| `release_order(order_id)` | `str` | `Order` | `ValueError` |

---

## 6. 의존성 주입 패턴

Controller는 생성자에서 Repository를 주입받는다. 테스트 시 Mock으로 교체 가능.

```python
# main.py에서 조립
sample_repo      = SampleRepository()
order_repo       = OrderRepository()
production_repo  = ProductionRepository()

sample_ctrl      = SampleController(sample_repo)
order_ctrl       = OrderController(order_repo, sample_repo, production_repo)
production_ctrl  = ProductionController(production_repo, order_repo, sample_repo)
release_ctrl     = ReleaseController(order_repo)
```

---

## 7. 구현 체크리스트

- [x] `controllers/__init__.py` 작성
- [x] `controllers/sample_controller.py` — 등록/조회/검색 + 유효성 검사
- [x] `controllers/order_controller.py` — 생성/승인/거절 + 상태 전이
- [x] `controllers/production_controller.py` — tick + 상태 조회
- [x] `controllers/release_controller.py` — CONFIRMED 조회 + 출고 처리
- [x] 모든 상태 전이는 Controller에서만 수행 확인
- [x] `math.ceil` import 확인 (생산량 계산 필수)
- [x] `datetime.fromisoformat()` 사용 (문자열 → datetime 변환)
- [x] View/JSON 직접 접근 없음 확인
