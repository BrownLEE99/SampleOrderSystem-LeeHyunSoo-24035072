# CLAUDE.md — Agent 개발 지침

## 프로젝트 개요

반도체 시료 생산주문관리 시스템 (S-Semi).
Python + JSON 파일 기반의 콘솔 애플리케이션.
MVC 아키텍처로 구성되며, 시료 등록/주문/승인/생산/출고의 전체 흐름을 관리한다.

---

## 기술 스택

- Python 3.10+
- 데이터 저장: JSON 파일 (`data/` 디렉토리)
- 외부 라이브러리: **표준 라이브러리만 사용** (json, datetime, math, os, uuid, collections, dataclasses)
- 테스트: unittest

---

## 아키텍처 원칙

### MVC 역할 분리

| 레이어 | 위치 | 역할 |
|--------|------|------|
| Model | `models/` | 데이터 구조 정의만. 비즈니스 로직 없음 |
| Repository | `repositories/` | JSON 파일 CRUD. 데이터 접근만 담당 |
| Controller | `controllers/` | 비즈니스 로직 처리. View/Repository 사이 조정 |
| View | `views/` | 콘솔 출력과 사용자 입력 수집만. 로직 없음 |

**절대 금지:**
- View에서 비즈니스 로직 실행
- Controller에서 직접 JSON 파일 읽기/쓰기
- Model에서 Repository 호출

---

## 디렉토리 구조

```
SampleOrderSystem/
├── main.py
├── models/
│   ├── sample.py
│   ├── order.py
│   └── production_job.py
├── repositories/
│   ├── base_repository.py
│   ├── sample_repository.py
│   ├── order_repository.py
│   └── production_repository.py
├── controllers/
│   ├── sample_controller.py
│   ├── order_controller.py
│   ├── production_controller.py
│   └── release_controller.py
├── views/
│   ├── main_view.py
│   ├── sample_view.py
│   ├── order_view.py
│   ├── monitoring_view.py
│   ├── production_view.py
│   └── release_view.py
├── data/
│   ├── samples.json
│   ├── orders.json
│   └── production_queue.json
└── tests/
    ├── test_sample_controller.py
    ├── test_order_controller.py
    └── test_production_controller.py
```

---

## 코딩 컨벤션

- 파일명: `snake_case.py`
- 클래스명: `PascalCase`
- 함수/변수명: `snake_case`
- 상수: `UPPER_SNAKE_CASE`
- Model은 `@dataclass` 사용
- OrderStatus는 `Enum` 사용
- 타입 힌트 필수 (함수 파라미터, 반환값)
- docstring 금지 — 함수명과 타입 힌트로 의도를 표현
- 인라인 주석은 비즈니스 규칙이 비자명할 때만 허용

---

## 핵심 비즈니스 로직

### 주문 상태 전이 규칙

```
RESERVED → CONFIRMED   : 승인 + 재고 >= 주문량  → 재고에서 주문량 차감
RESERVED → PRODUCING   : 승인 + 재고 < 주문량   → 생산 큐 등록
RESERVED → REJECTED    : 거절
PRODUCING → CONFIRMED  : 생산 완료 감지 시 자동 전환
CONFIRMED → RELEASED   : 출고 처리 실행
```

상태 전이는 반드시 `OrderController`에서만 수행한다.

### 생산량 계산

```python
import math

shortage = quantity - stock                          # 부족분
actual_qty = math.ceil(shortage / (yield_rate * 0.9))  # 실 생산량
total_time = avg_production_time * actual_qty        # 총 생산시간(분)
```

### 생산 완료 판정 (시뮬레이션)

백그라운드 스레드 없이 시간 기반으로 판정한다.

```python
from datetime import datetime

elapsed = (datetime.now() - started_at).total_seconds() / 60  # 경과 시간(분)
is_done = elapsed >= total_production_time
```

메뉴 진입 시점마다 `ProductionController.tick()`을 호출해 완료된 작업을 처리한다.

### 주문번호 채번

```python
from datetime import datetime

date_str = datetime.now().strftime("%Y%m%d")
sequence = str(len(orders) + 1).zfill(4)
order_id = f"ORD-{date_str}-{sequence}"
```

### 재고 상태 판정 (모니터링)

```python
active_demand = sum(
    o.quantity for o in orders
    if o.sample_id == sample_id
    and o.status in ("RESERVED", "PRODUCING", "CONFIRMED")
)

if stock == 0:
    status = "고갈"
elif stock < active_demand:
    status = "부족"
else:
    status = "여유"
```

---

## 데이터 저장 규칙

- 모든 JSON 파일은 `data/` 디렉토리에 위치
- 애플리케이션 시작 시 파일이 없으면 빈 배열 `[]`로 초기화
- 쓰기는 항상 전체 리스트를 덮어쓰는 방식 (atomic write 불필요)
- datetime은 ISO 8601 문자열로 저장: `"2026-04-16T09:32:15"`
- `base_repository.py`에 공통 load/save 로직 구현, 각 Repository가 상속

---

## 입력 유효성 검사 규칙

- 숫자 입력: 범위 벗어나거나 비숫자 입력 시 오류 메시지 + 재입력
- 시료 ID: 존재하지 않는 ID 입력 시 오류
- 주문 수량: 1 이상의 정수만 허용
- 수율: 0.0 초과 1.0 이하 실수
- 평균 생산시간: 0.0 초과 실수
- 유효성 검사 로직은 View가 아닌 Controller에서 처리

---

## View 작성 규칙

- `print()`로 콘솔 출력
- `input()`으로 사용자 입력 수집
- 구분선: `=` 문자 60개 (`"=" * 60`)
- 상태 표기: `[RESERVED]`, `[CONFIRMED]` 등 대괄호 사용
- 숫자 메뉴 선택: `선택 > ` 프롬프트 사용
- 오류 메시지: `[오류] 메시지` 형식
- 성공 메시지: `[완료] 메시지` 형식

---

## 테스트 작성 규칙

- 테스트 파일: `tests/test_<대상>.py`
- 실제 JSON 파일 사용 금지 — `unittest.mock.MagicMock`으로 Repository mocking
- 테스트 케이스 명명: `test_<동작>_<조건>_<기대결과>`
  - 예: `test_approve_order_with_sufficient_stock_sets_confirmed`
- 각 Controller의 핵심 분기마다 테스트 케이스 작성 필수:
  - 재고 충분 시 승인 → CONFIRMED
  - 재고 부족 시 승인 → PRODUCING + 생산 큐 등록
  - 거절 → REJECTED
  - 생산 완료 감지 → CONFIRMED 전환

---

## 실행 방법

```bash
python main.py
```

데이터 초기화:
```bash
# data/ 디렉토리의 JSON 파일 삭제 후 재실행하면 빈 상태로 시작
```

테스트 실행:
```bash
python -m unittest discover tests
```

---

## 개발 순서 (권장)

1. `models/` — 데이터 클래스 및 Enum 정의
2. `repositories/` — JSON CRUD 구현
3. `controllers/` — 비즈니스 로직 구현
4. `views/` — 콘솔 UI 구현
5. `main.py` — 메인 루프 연결
6. `tests/` — Controller 단위 테스트

---

## 주의사항

- `math.ceil` import 누락 주의 (생산량 계산 필수)
- datetime 비교 시 문자열이 아닌 `datetime` 객체로 변환 후 처리
- JSON 저장 시 `dataclass`는 `asdict()` 사용, datetime은 `.isoformat()` 변환
- 생산라인은 단일 큐로 동작 — 동시 처리 없음 (FIFO 순차 처리)
- REJECTED 주문은 모니터링 집계에서 제외
