# Phase 2: Repositories

> 역할: JSON 파일 CRUD. 데이터 접근만 담당.  
> 위치: `repositories/`  
> 의존성: `models/` (dataclass 타입 반환)

---

## 1. `repositories/__init__.py`

```python
from repositories.sample_repository import SampleRepository
from repositories.order_repository import OrderRepository
from repositories.production_repository import ProductionRepository
```

---

## 2. `repositories/base_repository.py`

### 책임
JSON 파일 읽기/쓰기 공통 로직을 제공한다. 모든 Repository가 이 클래스를 상속한다.

### 전체 코드

```python
import json
import os


class BaseRepository:
    def __init__(self, filepath: str) -> None:
        self._filepath = filepath
        self._ensure_file()

    def _ensure_file(self) -> None:
        os.makedirs(os.path.dirname(self._filepath), exist_ok=True)
        if not os.path.exists(self._filepath):
            with open(self._filepath, "w", encoding="utf-8") as f:
                json.dump([], f)

    def _load(self) -> list[dict]:
        with open(self._filepath, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save(self, data: list[dict]) -> None:
        with open(self._filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
```

### 설계 포인트

| 항목 | 결정 | 이유 |
|------|------|------|
| 파일 초기화 | 없으면 `[]`로 생성 | 최초 실행 시 오류 없이 동작 |
| 인코딩 | `utf-8` | 한글 시료명, 고객명 처리 |
| `ensure_ascii=False` | 한글을 유니코드 이스케이프 없이 저장 | JSON 가독성 |
| `indent=2` | 들여쓰기 2칸 | 파일 직접 편집 시 가독성 |
| 쓰기 방식 | 전체 리스트 덮어쓰기 | PRD 요구사항; atomic write 불필요 |

---

## 3. `repositories/sample_repository.py`

### 책임
`data/samples.json` 파일을 통해 `Sample` 객체를 CRUD한다.

### 파일 경로
```
data/samples.json
```

### 전체 코드

```python
from dataclasses import asdict
from models.sample import Sample
from repositories.base_repository import BaseRepository


class SampleRepository(BaseRepository):
    def __init__(self) -> None:
        super().__init__("data/samples.json")

    def find_all(self) -> list[Sample]:
        return [Sample(**d) for d in self._load()]

    def find_by_id(self, sample_id: str) -> Sample | None:
        for d in self._load():
            if d["sample_id"] == sample_id:
                return Sample(**d)
        return None

    def save(self, sample: Sample) -> None:
        data = self._load()
        for i, d in enumerate(data):
            if d["sample_id"] == sample.sample_id:
                data[i] = asdict(sample)
                self._save(data)
                return
        data.append(asdict(sample))
        self._save(data)
```

### 메서드 명세

| 메서드 | 파라미터 | 반환 | 설명 |
|--------|----------|------|------|
| `find_all()` | — | `list[Sample]` | 전체 시료 목록 |
| `find_by_id(sample_id)` | `str` | `Sample \| None` | ID 일치 시료, 없으면 `None` |
| `save(sample)` | `Sample` | `None` | `sample_id` 기준 upsert |

### `save()` 동작 흐름

```
1. 전체 데이터 로드
2. sample_id 일치 항목 탐색
   ├─ 존재 → 해당 인덱스 덮어쓰기
   └─ 없음 → 끝에 append
3. 전체 저장
```

---

## 4. `repositories/order_repository.py`

### 책임
`data/orders.json` 파일을 통해 `Order` 객체를 CRUD한다.

### 파일 경로
```
data/orders.json
```

### 전체 코드

```python
from dataclasses import asdict
from models.order import Order
from repositories.base_repository import BaseRepository


class OrderRepository(BaseRepository):
    def __init__(self) -> None:
        super().__init__("data/orders.json")

    def find_all(self) -> list[Order]:
        return [Order(**d) for d in self._load()]

    def find_by_id(self, order_id: str) -> Order | None:
        for d in self._load():
            if d["order_id"] == order_id:
                return Order(**d)
        return None

    def find_by_status(self, status: str) -> list[Order]:
        return [Order(**d) for d in self._load() if d["status"] == status]

    def save(self, order: Order) -> None:
        data = self._load()
        for i, d in enumerate(data):
            if d["order_id"] == order.order_id:
                data[i] = asdict(order)
                self._save(data)
                return
        data.append(asdict(order))
        self._save(data)
```

### 메서드 명세

| 메서드 | 파라미터 | 반환 | 설명 |
|--------|----------|------|------|
| `find_all()` | — | `list[Order]` | 전체 주문 목록 |
| `find_by_id(order_id)` | `str` | `Order \| None` | ID 일치 주문 |
| `find_by_status(status)` | `str` | `list[Order]` | 상태 문자열로 필터링 |
| `save(order)` | `Order` | `None` | `order_id` 기준 upsert |

### `find_by_status()` 사용 예시

```python
# RESERVED 목록 조회
reserved = order_repo.find_by_status("RESERVED")

# CONFIRMED 목록 조회
confirmed = order_repo.find_by_status("CONFIRMED")

# OrderStatus Enum과 함께 사용 시
from models.order import OrderStatus
producing = order_repo.find_by_status(OrderStatus.PRODUCING.value)
```

---

## 5. `repositories/production_repository.py`

### 책임
`data/production_queue.json` 파일을 통해 `ProductionJob` 객체를 CRUD한다.

### 파일 경로
```
data/production_queue.json
```

### 전체 코드

```python
from dataclasses import asdict
from models.production_job import ProductionJob
from repositories.base_repository import BaseRepository


class ProductionRepository(BaseRepository):
    def __init__(self) -> None:
        super().__init__("data/production_queue.json")

    def find_all(self) -> list[ProductionJob]:
        return [ProductionJob(**d) for d in self._load()]

    def find_running(self) -> ProductionJob | None:
        for d in self._load():
            if d["status"] == "RUNNING":
                return ProductionJob(**d)
        return None

    def find_waiting(self) -> list[ProductionJob]:
        waiting = [ProductionJob(**d) for d in self._load() if d["status"] == "WAITING"]
        return sorted(waiting, key=lambda j: j.enqueued_at)

    def save(self, job: ProductionJob) -> None:
        data = self._load()
        for i, d in enumerate(data):
            if d["queue_id"] == job.queue_id:
                data[i] = asdict(job)
                self._save(data)
                return
        data.append(asdict(job))
        self._save(data)
```

### 메서드 명세

| 메서드 | 파라미터 | 반환 | 설명 |
|--------|----------|------|------|
| `find_all()` | — | `list[ProductionJob]` | 전체 큐 목록 |
| `find_running()` | — | `ProductionJob \| None` | RUNNING 작업 1건 (없으면 None) |
| `find_waiting()` | — | `list[ProductionJob]` | WAITING 목록, `enqueued_at` 오름차순 정렬 |
| `save(job)` | `ProductionJob` | `None` | `queue_id` 기준 upsert |

### FIFO 보장 방식

`find_waiting()`에서 `enqueued_at` ISO 8601 문자열을 오름차순 정렬.  
ISO 8601 형식은 사전순 = 시간순이므로 별도 datetime 파싱 없이 정렬 가능.

```python
# "2026-05-08T09:35:00" < "2026-05-08T09:40:00"  → 먼저 등록된 것이 앞
sorted(waiting, key=lambda j: j.enqueued_at)
```

---

## 6. 데이터 파일 초기값

애플리케이션 첫 실행 시 `BaseRepository._ensure_file()`이 자동으로 생성.  
수동으로 초기화하려면 각 파일을 삭제하거나 아래 내용으로 덮어쓴다.

### `data/samples.json`
```json
[]
```

### `data/orders.json`
```json
[]
```

### `data/production_queue.json`
```json
[]
```

---

## 7. 저장 형식 예시

### `data/samples.json`
```json
[
  {
    "sample_id": "S-001",
    "name": "실리콘 웨이퍼-8인치",
    "avg_production_time": 0.5,
    "yield_rate": 0.92,
    "stock": 480
  }
]
```

### `data/orders.json`
```json
[
  {
    "order_id": "ORD-20260508-0001",
    "sample_id": "S-001",
    "customer": "삼성전자 파운드리",
    "quantity": 200,
    "status": "CONFIRMED",
    "created_at": "2026-05-08T09:32:15",
    "updated_at": "2026-05-08T10:15:30"
  }
]
```

### `data/production_queue.json`
```json
[
  {
    "queue_id": "PQ-20260508-0001",
    "order_id": "ORD-20260508-0002",
    "sample_id": "S-003",
    "shortage": 170,
    "actual_production_qty": 206,
    "total_production_time": 165.0,
    "enqueued_at": "2026-05-08T09:35:00",
    "started_at": "2026-05-08T09:40:00",
    "status": "RUNNING"
  }
]
```

---

## 8. 구현 체크리스트

- [ ] `repositories/__init__.py` 작성
- [ ] `repositories/base_repository.py` — `_ensure_file`, `_load`, `_save` 구현
- [ ] `repositories/sample_repository.py` — `find_all`, `find_by_id`, `save` 구현
- [ ] `repositories/order_repository.py` — `find_all`, `find_by_id`, `find_by_status`, `save` 구현
- [ ] `repositories/production_repository.py` — `find_all`, `find_running`, `find_waiting`, `save` 구현
- [ ] `data/` 디렉토리 생성 확인 (첫 실행 시 자동 생성)
- [ ] 한글 인코딩 정상 동작 확인 (`ensure_ascii=False`)
- [ ] 비즈니스 로직 없음 확인 (순수 CRUD만)
