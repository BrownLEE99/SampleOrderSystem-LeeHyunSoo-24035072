# PLAN.md — 반도체 시료 생산주문관리 시스템 구현 계획

## 구현 전략 요약

PRD의 MVC 아키텍처를 엄격히 준수한다.
개발 순서: Model → Repository → Controller → View → main.py → Tests

---

## [완료] Phase 1: Models (데이터 구조)

### 1-1. `models/sample.py`

```python
@dataclass
class Sample:
    sample_id: str
    name: str
    avg_production_time: float
    yield_rate: float
    stock: int
```

### 1-2. `models/order.py`

```python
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
    status: str          # OrderStatus.value 로 저장
    created_at: str      # ISO 8601
    updated_at: str      # ISO 8601
```

### 1-3. `models/production_job.py`

```python
@dataclass
class ProductionJob:
    queue_id: str
    order_id: str
    sample_id: str
    shortage: int
    actual_production_qty: int
    total_production_time: float   # 분(min)
    enqueued_at: str               # ISO 8601
    started_at: str | None         # 처리 시작 시각
    status: str                    # "WAITING" | "RUNNING"
```

---

## [완료] Phase 2: Repositories (JSON CRUD)

### 2-1. `repositories/base_repository.py`

공통 load/save 추상화.

```python
class BaseRepository:
    def __init__(self, filepath: str): ...
    def _load(self) -> list[dict]: ...   # 파일 없으면 [] 반환
    def _save(self, data: list[dict]) -> None: ...
```

### 2-2. `repositories/sample_repository.py`

| 메서드 | 설명 |
|--------|------|
| `find_all() -> list[Sample]` | 전체 시료 반환 |
| `find_by_id(sample_id) -> Sample \| None` | ID로 조회 |
| `save(sample) -> None` | 추가 또는 갱신 (sample_id 기준) |

### 2-3. `repositories/order_repository.py`

| 메서드 | 설명 |
|--------|------|
| `find_all() -> list[Order]` | 전체 주문 반환 |
| `find_by_status(status) -> list[Order]` | 상태별 필터 |
| `find_by_id(order_id) -> Order \| None` | ID로 조회 |
| `save(order) -> None` | 추가 또는 갱신 (order_id 기준) |

### 2-4. `repositories/production_repository.py`

| 메서드 | 설명 |
|--------|------|
| `find_all() -> list[ProductionJob]` | 전체 큐 반환 |
| `find_running() -> ProductionJob \| None` | RUNNING 상태 1건 |
| `find_waiting() -> list[ProductionJob]` | WAITING 목록 (enqueued_at 오름차순) |
| `save(job) -> None` | 추가 또는 갱신 |

---

## [완료] Phase 3: Controllers (비즈니스 로직)

### 3-1. `controllers/sample_controller.py`

| 메서드 | 설명 |
|--------|------|
| `register_sample(name, avg_time, yield_rate, stock) -> Sample` | 유효성 검사 후 등록 |
| `get_all_samples() -> list[Sample]` | 전체 조회 |
| `search_samples(keyword) -> list[Sample]` | 이름/ID 검색 |
| `get_sample_by_id(sample_id) -> Sample \| None` | ID 조회 |

**유효성 검사:**
- `yield_rate`: 0.0 < v <= 1.0
- `avg_production_time`: v > 0.0
- `stock`: v >= 0 (정수)

### 3-2. `controllers/order_controller.py`

| 메서드 | 설명 |
|--------|------|
| `create_order(sample_id, customer, quantity) -> Order` | 주문 생성 (RESERVED) |
| `get_reserved_orders() -> list[Order]` | 승인 대기 주문 조회 |
| `approve_order(order_id) -> dict` | 승인 처리 (재고 분기) |
| `reject_order(order_id) -> Order` | 거절 처리 |

**승인 로직:**
```
재고 >= 주문량  →  CONFIRMED,  stock -= quantity
재고 < 주문량   →  PRODUCING,  생산 큐 등록
```

**주문번호 채번:**
```python
date_str  = datetime.now().strftime("%Y%m%d")
sequence  = str(len(all_orders) + 1).zfill(4)
order_id  = f"ORD-{date_str}-{sequence}"
```

### 3-3. `controllers/production_controller.py`

| 메서드 | 설명 |
|--------|------|
| `tick() -> list[Order]` | 완료된 작업 감지 → CONFIRMED 전환, 다음 WAITING → RUNNING |
| `get_production_status() -> dict` | 현재 RUNNING + WAITING 목록 반환 |

**생산량 계산:**
```python
shortage     = quantity - stock
actual_qty   = math.ceil(shortage / (yield_rate * 0.9))
total_time   = avg_production_time * actual_qty
```

**완료 판정:**
```python
elapsed = (datetime.now() - started_at).total_seconds() / 60
is_done = elapsed >= total_production_time
```

**큐 ID 채번:**
```python
queue_id = f"PQ-{date_str}-{str(len(all_jobs)+1).zfill(4)}"
```

### 3-4. `controllers/release_controller.py`

| 메서드 | 설명 |
|--------|------|
| `get_confirmed_orders() -> list[Order]` | 출고 대기 주문 조회 |
| `release_order(order_id) -> Order` | CONFIRMED → RELEASED 전환 |

---

## [완료] Phase 4: Views (콘솔 UI)

공통 규칙:
- 구분선: `"=" * 60`
- 프롬프트: `선택 > `
- 오류: `[오류] 메시지`
- 완료: `[완료] 메시지`

### 4-1. `views/main_view.py`

```
============================================================
  S-Semi 반도체 시료 생산주문관리 시스템
  현재 시각: 2026-05-08 14:30:00
============================================================
  등록 시료: 5종 | 총 재고: 1,200 ea
  전체 주문: 42건 | 생산라인 대기: 3건
============================================================
[1] 시료 관리
[2] 시료 주문
[3] 주문 승인/거절
[4] 모니터링
[5] 생산라인 조회
[6] 출고 처리
[0] 종료
선택 >
```

### 4-2. `views/sample_view.py`

- `show_sample_menu()` — 하위 메뉴 (등록/조회/검색/돌아가기)
- `input_sample_data() -> dict` — 등록 입력 폼
- `show_samples(samples, page, total_pages)` — 페이지네이션 목록
- `input_search_keyword() -> str`

### 4-3. `views/order_view.py`

- `show_order_menu()`
- `input_order_data() -> dict` — 시료ID/고객명/수량 입력
- `show_order_result(order)` — 접수 완료 표시

### 4-4. `views/monitoring_view.py`

```
[주문 현황]
  RESERVED  :  5건
  PRODUCING :  3건
  CONFIRMED :  8건
  RELEASED  : 26건

[재고 현황]
  S-001  실리콘 웨이퍼-8인치   재고: 480 ea  [여유]
  S-002  GaN 기판-4인치        재고:   0 ea  [고갈]
  S-003  SiC 웨이퍼-6인치      재고:  50 ea  [부족]
```

### 4-5. `views/production_view.py`

```
[현재 생산 중]
  주문번호: ORD-20260508-0012
  시료:     S-003 / SiC 웨이퍼-6인치
  주문량:   200 ea  |  부족분: 170 ea  |  실생산량: 206 ea
  진행률:   72.3%
  완료 예정: 2026-05-08 16:45:00

[대기 목록]
  #1  ORD-20260508-0015  S-001  100 ea  예상완료: 2026-05-08 17:10:00
```

### 4-6. `views/release_view.py`

- `show_confirmed_orders(orders)` — CONFIRMED 목록 표시
- `input_order_selection(orders) -> str` — 주문 번호 선택
- `show_release_result(order)` — 출고 완료 메시지

---

## [완료] Phase 5: main.py (메인 루프)

```python
def main():
    while True:
        production_controller.tick()          # 매 루프 생산 완료 체크
        choice = main_view.show_dashboard_and_menu(...)
        if choice == "1": run_sample_menu()
        elif choice == "2": run_order_menu()
        elif choice == "3": run_approval_menu()
        elif choice == "4": run_monitoring()
        elif choice == "5": run_production_view()
        elif choice == "6": run_release_menu()
        elif choice == "0": break
```

---

## [완료] Phase 6: Tests

### 6-1. `tests/test_sample_controller.py`

| 테스트 케이스 | 검증 내용 |
|---------------|-----------|
| `test_register_sample_valid_input_saves_sample` | 정상 등록 |
| `test_register_sample_invalid_yield_raises_error` | 수율 범위 오류 |
| `test_register_sample_invalid_avg_time_raises_error` | 생산시간 오류 |
| `test_search_samples_by_name_returns_matches` | 이름 검색 |
| `test_search_samples_by_id_returns_match` | ID 검색 |

### 6-2. `tests/test_order_controller.py`

| 테스트 케이스 | 검증 내용 |
|---------------|-----------|
| `test_approve_order_with_sufficient_stock_sets_confirmed` | 재고 충분 → CONFIRMED |
| `test_approve_order_with_sufficient_stock_deducts_inventory` | 재고 차감 확인 |
| `test_approve_order_with_insufficient_stock_sets_producing` | 재고 부족 → PRODUCING |
| `test_approve_order_with_insufficient_stock_enqueues_job` | 생산 큐 등록 확인 |
| `test_reject_order_sets_rejected` | 거절 → REJECTED |
| `test_create_order_generates_correct_order_id` | 주문번호 형식 검증 |

### 6-3. `tests/test_production_controller.py`

| 테스트 케이스 | 검증 내용 |
|---------------|-----------|
| `test_tick_completed_job_sets_order_confirmed` | 생산 완료 → CONFIRMED |
| `test_tick_completed_job_starts_next_waiting` | 완료 후 다음 WAITING 시작 |
| `test_tick_incomplete_job_keeps_producing` | 미완료 유지 |
| `test_actual_qty_calculation_uses_yield_buffer` | 실생산량 계산 정확성 |

---

## 데이터 초기화 파일

### `data/samples.json` 초기값
```json
[]
```

### `data/orders.json` 초기값
```json
[]
```

### `data/production_queue.json` 초기값
```json
[]
```

---

## 구현 체크리스트

### Models
- [x] `models/__init__.py`
- [x] `models/sample.py` — Sample dataclass
- [x] `models/order.py` — Order dataclass + OrderStatus Enum
- [x] `models/production_job.py` — ProductionJob dataclass

### Repositories
- [x] `repositories/__init__.py`
- [x] `repositories/base_repository.py` — load/save 공통 로직
- [x] `repositories/sample_repository.py`
- [x] `repositories/order_repository.py`
- [x] `repositories/production_repository.py`

### Controllers
- [x] `controllers/__init__.py`
- [x] `controllers/sample_controller.py`
- [x] `controllers/order_controller.py`
- [x] `controllers/production_controller.py`
- [x] `controllers/release_controller.py`

### Views
- [x] `views/__init__.py`
- [x] `views/main_view.py`
- [x] `views/sample_view.py`
- [x] `views/order_view.py`
- [x] `views/monitoring_view.py`
- [x] `views/production_view.py`
- [x] `views/release_view.py`

### Entry Point
- [x] `main.py`

### Data
- [ ] `data/samples.json`
- [ ] `data/orders.json`
- [ ] `data/production_queue.json`

### Tests
- [x] `tests/__init__.py`
- [x] `tests/test_sample_controller.py`
- [x] `tests/test_order_controller.py`
- [x] `tests/test_production_controller.py`

---

## 핵심 설계 결정 사항

| 결정 | 이유 |
|------|------|
| Repository는 dict ↔ dataclass 변환 담당 | Controller가 순수 Python 객체만 다루게 하여 테스트 용이성 확보 |
| `tick()`은 메인 루프 최상단에서 호출 | 어느 메뉴 진입 전에도 생산 완료 상태가 반영되도록 보장 |
| ProductionJob의 `status` 필드 사용 | RUNNING/WAITING 구분으로 큐 내 순서 및 처리 상태 명확화 |
| 페이지네이션은 View에서 처리 | Controller는 전체 목록만 반환, View가 슬라이싱 담당 |
| 테스트에서 Repository를 MagicMock으로 대체 | 실제 파일 I/O 없이 Controller 로직만 단위 테스트 |
