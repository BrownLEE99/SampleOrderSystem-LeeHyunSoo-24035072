# 리팩토링 진행 보고서

> 최초 작성: 2026-05-08  
> 참조: [CODE_SMELL.md](./CODE_SMELL.md) · [PLAN.md](./PLAN.md)

---

## Phase 1 · 타입 안전성 확보 ✅

**커밋:** `2f4a4c4` — `refactor(phase1): 타입 안전성 확보`  
**완료일:** 2026-05-08  
**테스트:** 168개 전체 통과

### 변경 내용

#### CS-01 · ProductionJobStatus Enum 추가

`models/production_job.py`에 `ProductionJobStatus(str, Enum)` 신규 추가.  
`str` 믹스인으로 선언해 JSON 직렬화(asdict → json.dump)와 기존 문자열 비교 테스트 모두 무중단 호환.

| 파일 | 변경 |
|------|------|
| `models/production_job.py` | `ProductionJobStatus` 정의, `status` 필드 타입 `str` → `ProductionJobStatus` |
| `controllers/production_controller.py` | `"DONE"`, `"RUNNING"` 리터럴 → Enum 참조 |
| `controllers/order_controller.py` | `"WAITING"`, `"RUNNING"` 리터럴 → Enum 참조 |
| `repositories/production_repository.py` | `find_running`, `find_waiting` 내 문자열 비교 → Enum 비교 |

#### CS-02 · PRODUCTION_EFFICIENCY_FACTOR 상수 추출

`controllers/order_controller.py` 모듈 상단에 상수 선언.  
생산량 계산 공식에서 `0.9` 매직 넘버 제거.

```python
# before
actual_qty = math.ceil(shortage / (sample.yield_rate * 0.9))

# after
PRODUCTION_EFFICIENCY_FACTOR: float = 0.9
actual_qty = math.ceil(shortage / (sample.yield_rate * PRODUCTION_EFFICIENCY_FACTOR))
```

#### CS-07 · _complete_job 타입 힌트 추가

`controllers/production_controller.py:_complete_job` 파라미터 `job` → `job: ProductionJob`.  
CS-01에서 `ProductionJob` import가 추가되어 한 줄 수정으로 완료.

#### CS-08 · Order.status 타입 명시

`models/order.py`에 `OrderStatusLiteral` 타입 alias 추가.  
`status: str` 필드 → `status: OrderStatusLiteral`로 허용 값 범위를 타입 레벨에서 표현.

---

## Phase 2 · 중복 제거 ✅

**커밋:** `331a625` — `refactor(phase2): 중복 제거`  
**완료일:** 2026-05-08  
**테스트:** 168개 전체 통과

### 변경 내용

#### CS-05 · datetime 유틸 함수 추출

`utils/datetime_utils.py` 신규 생성. `now_str()` / `parse_dt()` 두 함수로 중복 패턴 통일.

| 파일 | 제거된 중복 패턴 |
|------|-----------------|
| `controllers/order_controller.py` | `datetime.now().isoformat(timespec="seconds")` × 3 → `now_str()` |
| `controllers/production_controller.py` | `isoformat` × 2, `fromisoformat` × 2 → 유틸 함수 |
| `controllers/release_controller.py` | `datetime.now().isoformat(timespec="seconds")` × 1 → `now_str()` |

`release_controller.py`는 `datetime` import가 완전히 제거됨.

#### CS-06 · 프로그레스 바 상수 추출

`views/production_view.py` 모듈 상단에 `_PROGRESS_BAR_WIDTH = 20` 추가.  
진행률 계수 `5` (= 100/20) 제거, 수식을 `progress * _PROGRESS_BAR_WIDTH / 100`으로 관계를 명시.

```python
# before
filled = int(progress / 5)
'░' * (20 - filled)

# after
filled = int(progress * _PROGRESS_BAR_WIDTH / 100)
'░' * (_PROGRESS_BAR_WIDTH - filled)
```

#### CS-09 · UI 컬럼 너비 상수 추출

`main.py` 상단에 `COL_CUSTOMER = 20`, `COL_ORDER_ID = 22` 추가.  
승인/거절 메뉴의 주문 목록 출력부에서 하드코딩된 숫자 제거.

---

## Phase 3 · 아키텍처 정합성 ✅

**커밋:** `d6c37df` — `refactor(phase3): 아키텍처 정합성 개선`  
**완료일:** 2026-05-08  
**테스트:** 173개 전체 통과 (Phase 3에서 5개 신규 추가)

### 변경 내용

#### CS-03 · main.py 집계 로직 → 컨트롤러 이동

`OrderController`와 `SampleController`에 집계 메서드를 추가하고, `main.py`에서 직접 Repository를 호출하던 코드를 제거했다.

| 추가 메서드 | 위치 | 설명 |
|-------------|------|------|
| `OrderController.get_all_orders()` | `order_controller.py` | Repository 직접 참조를 컨트롤러 위임으로 교체 |
| `OrderController.count_by_status()` | `order_controller.py` | 상태별 주문 건수 `dict[str, int]` 반환 |
| `SampleController.total_stock()` | `sample_controller.py` | 전체 시료 재고 합계 반환 |

`main.py` 변경:
- `all_orders = order_repo.find_all()` → `order_ctrl.get_all_orders()`
- `len([o for o in all_orders if o.status == ...])` → `order_ctrl.count_by_status()[...]`
- `run_monitoring(sample_ctrl, order_repo, ...)` → `run_monitoring(sample_ctrl, order_ctrl, ...)`

`run_monitoring` 시그니처가 `OrderRepository` → `OrderController`로 변경되어 CLAUDE.md 아키텍처 원칙에 부합.

#### CS-04 · approve_order() 분리

`approve_order()`의 45줄짜리 본문을 두 private 메서드로 위임했다.

```
approve_order()                  ← 유효성 검사 + 분기 (12줄)
├── _approve_with_stock()        ← 재고 차감 + CONFIRMED 전환 (8줄)
└── _approve_with_production()   ← 생산량 계산 + 잡 생성 + PRODUCING 전환 (20줄)
```

public 인터페이스(`approve_order`)가 유지되므로 기존 호출부·테스트 변경 없음.

---

## 전체 완료 요약

| Phase | 커밋 | 대상 CS | 테스트 |
|-------|------|---------|--------|
| Phase 1 · 타입 안전성 | `2f4a4c4` | CS-01, CS-02, CS-07, CS-08 | 168개 통과 |
| Phase 2 · 중복 제거 | `331a625` | CS-05, CS-06, CS-09 | 168개 통과 |
| Phase 3 · 아키텍처 | `d6c37df` | CS-03, CS-04 | 173개 통과 |
