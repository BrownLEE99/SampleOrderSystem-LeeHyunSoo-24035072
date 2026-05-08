# Code Smell 분석 보고서

> 분석 일자: 2026-05-08  
> 대상 브랜치: master  
> 분석 범위: `models/`, `repositories/`, `controllers/`, `views/`, `main.py`

---

## HIGH

### CS-01 · ProductionJobStatus Enum 부재

| 항목 | 내용 |
|------|------|
| 파일 | `models/production_job.py`, `controllers/production_controller.py:15,20`, `controllers/order_controller.py:77` |
| 문제 | `"WAITING"`, `"RUNNING"`, `"DONE"` 상태가 Enum 없이 리터럴 문자열로 여러 파일에 산재 |
| 영향 | 오타 시 런타임까지 버그가 드러나지 않음. `OrderStatus`는 Enum인데 `ProductionJob` 상태만 예외 |

```python
# 현재
if d["status"] == "RUNNING":   # production_controller.py:15
    job.status = "DONE"        # production_controller.py:49

# 목표
if job.status == ProductionJobStatus.RUNNING:
    job.status = ProductionJobStatus.DONE
```

---

### CS-02 · 생산량 계산 매직 넘버 `0.9`

| 항목 | 내용 |
|------|------|
| 파일 | `controllers/order_controller.py:69` |
| 문제 | 안전 효율 계수 `0.9`가 이름 없이 계산식 안에 하드코딩 |
| 영향 | 장비 변경 등으로 수치 조정 시 묻혀있는 숫자를 찾아야 함. 비즈니스 규칙이 코드에서 보이지 않음 |

```python
# 현재
actual_qty = math.ceil(shortage / (sample.yield_rate * 0.9))

# 목표
PRODUCTION_EFFICIENCY_FACTOR = 0.9
actual_qty = math.ceil(shortage / (sample.yield_rate * PRODUCTION_EFFICIENCY_FACTOR))
```

---

### CS-03 · `main.py`에 비즈니스 집계 로직 누수

| 항목 | 내용 |
|------|------|
| 파일 | `main.py:40–42`, `main.py:240–252` |
| 문제 | 대시보드 메트릭 계산(총 재고, 상태별 주문 건수)이 `main.py`에 있음. 같은 집계 로직이 `run_monitoring()`에도 중복 |
| 영향 | 아키텍처 원칙(Controller에서 비즈니스 로직) 위반. 동일 로직이 두 곳에 있어 한쪽만 수정되는 드리프트 위험 |

```python
# main.py:40–42 — 컨트롤러가 아닌 진입점에서 직접 집계
all_orders = order_repo.find_all()
producing = len([o for o in all_orders if o.status == OrderStatus.PRODUCING.value])
```

---

## MEDIUM

### CS-04 · `approve_order()` 메서드 과부하

| 항목 | 내용 |
|------|------|
| 파일 | `controllers/order_controller.py:50–95` |
| 문제 | 재고 체크, 재고 차감, 생산량 계산, 생산 잡 생성, 상태 전이 5가지 책임이 45줄 단일 메서드에 집중 |
| 영향 | 두 분기(재고 충분 / 부족)를 독립적으로 테스트하기 어려움. 생산량 계산 로직 변경 시 영향 범위가 큼 |

분리 후 구조:
```
approve_order()
├── _approve_with_stock()      # 재고 차감 + CONFIRMED 전환
└── _approve_with_production() # 생산량 계산 + 잡 생성 + PRODUCING 전환
```

---

### CS-05 · datetime 처리 코드 반복

| 항목 | 내용 |
|------|------|
| 파일 | `controllers/order_controller.py:30,33,58,73,105`, `controllers/production_controller.py:27,38,58,67,71,85,91`, `controllers/release_controller.py:21` |
| 문제 | `datetime.now().isoformat(timespec="seconds")` / `datetime.fromisoformat(...)` 패턴이 컨트롤러 3개에 반복 |
| 영향 | `timespec` 인자 등 세부 포맷 변경 시 모든 호출부를 수정해야 함 |

```python
# 중복 패턴 예시
now = datetime.now().isoformat(timespec="seconds")           # 여러 곳
started_at = datetime.fromisoformat(running.started_at)      # 여러 곳
```

---

### CS-06 · 프로그레스 바 매직 넘버

| 항목 | 내용 |
|------|------|
| 파일 | `views/production_view.py:20` |
| 문제 | 바 너비 `20`과 진행률 계수 `5` (= 100/20) 가 하드코딩. 둘의 관계가 코드에서 명시되지 않음 |
| 영향 | 바 너비 변경 시 `5`도 함께 바꿔야 한다는 사실을 모르면 버그 발생 |

```python
# 현재
filled = int(progress / 5)
'░' * (20 - filled)

# 목표
PROGRESS_BAR_WIDTH = 20
filled = int(progress * PROGRESS_BAR_WIDTH / 100)
'░' * (PROGRESS_BAR_WIDTH - filled)
```

---

## LOW

### CS-07 · `_complete_job()` 파라미터 타입 힌트 누락

| 항목 | 내용 |
|------|------|
| 파일 | `controllers/production_controller.py:37` |
| 문제 | `def _complete_job(self, job)` — `job` 파라미터에 타입 힌트 없음. 동일 파일 내 다른 메서드와 불일치 |

---

### CS-08 · `order.py` status 필드 타입 불명확

| 항목 | 내용 |
|------|------|
| 파일 | `models/order.py:19` |
| 문제 | `status: str` 필드 주석이 `OrderStatus.value 문자열로 저장`이라고 설명하지만 Enum 강제가 아님. 허용 값 범위가 타입에서 드러나지 않음 |

---

### CS-09 · 컬럼 너비 매직 넘버

| 항목 | 내용 |
|------|------|
| 파일 | `main.py:164` |
| 문제 | `o.customer[:20]`, `:<22` 등 UI 컬럼 너비가 코드 곳곳에 산재. 숫자의 의미가 불명확 |

---

## 요약

| ID | 심각도 | 파일 | 핵심 문제 |
|----|--------|------|-----------|
| CS-01 | HIGH | `production_job.py` 외 | `ProductionJobStatus` Enum 없음 |
| CS-02 | HIGH | `order_controller.py:69` | 매직 넘버 `0.9` |
| CS-03 | HIGH | `main.py:40–252` | 비즈니스 집계 로직 누수 |
| CS-04 | MEDIUM | `order_controller.py:50–95` | God Method |
| CS-05 | MEDIUM | controllers 3개 | datetime 처리 중복 |
| CS-06 | MEDIUM | `production_view.py:20` | 프로그레스 바 매직 넘버 |
| CS-07 | LOW | `production_controller.py:37` | 타입 힌트 누락 |
| CS-08 | LOW | `models/order.py:19` | status 필드 타입 불명확 |
| CS-09 | LOW | `main.py:164` | UI 컬럼 너비 매직 넘버 |
