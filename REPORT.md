# S-Semi 개발 작업 보고서

**프로젝트**: 반도체 시료 생산주문관리 시스템 (S-Semi)
**작업일**: 2026-05-08
**최종 테스트**: 173개 전원 통과 (OK)
**E2E 테스트**: 41개 전원 통과 (OK) — 2026-05-08

---

## 개요

Python + JSON 파일 기반의 콘솔 애플리케이션을 TDD 방식으로 전체 구현하고, 이후 발견된 버그 3건을 수정, UI 색상 개선까지 완료했다.

---

## Phase 1 — 프로젝트 초기화 (커밋: `2bebf6e`)

- PRD.md, CLAUDE.md, PLAN.md 작성
- Phase별 상세 설계 문서 작성 (`docs/phase/phase1~6.md`)
- 테스트 스켈레톤 및 `.gitignore` 세팅

---

## Phase 1 — Models (커밋: `e4a479` → `52f969c`)

**RED**: 모델 단위 테스트 19개 작성
**GREEN**: `@dataclass` 기반 모델 3개 구현

| 파일 | 클래스 | 주요 필드 |
|------|--------|-----------|
| `models/sample.py` | `Sample` | id, name, stock, yield_rate, avg_production_time |
| `models/order.py` | `Order`, `OrderStatus` | id, sample_id, customer, quantity, status(Enum) |
| `models/production_job.py` | `ProductionJob` | id, order_id, sample_id, actual_production_qty, total_production_time |

---

## Phase 2 — Repositories (커밋: `da90068` → `6390b11`)

**RED**: Repository 단위 테스트 23개 작성
**GREEN**: JSON CRUD 구현

| 파일 | 기능 |
|------|------|
| `repositories/base_repository.py` | 공통 load/save, 파일 없으면 `[]` 초기화 |
| `repositories/sample_repository.py` | find_by_id, save, find_all |
| `repositories/order_repository.py` | find_by_id, save, find_all, find_by_status |
| `repositories/production_repository.py` | find_running, find_waiting, find_all, save |

---

## Phase 3 — Controllers (커밋: `dd45dbd` → `976f769`)

**RED**: Controller 단위 테스트 36개 작성 (Repository MagicMock)
**GREEN**: 비즈니스 로직 4개 Controller 구현

### 핵심 상태 전이 로직

```
RESERVED → CONFIRMED : 승인 + 재고 >= 주문량 → stock 차감
RESERVED → PRODUCING : 승인 + 재고 < 주문량  → 생산 큐 등록
RESERVED → REJECTED  : 거절
PRODUCING → CONFIRMED: tick() 호출 시 생산 완료 감지 → 자동 전환
CONFIRMED → RELEASED : 출고 처리
```

### 생산량 계산식

```python
shortage = quantity - stock
actual_qty = math.ceil(shortage / (yield_rate * 0.9))
total_time = avg_production_time * actual_qty
```

---

## Phase 4 — Views (커밋: `3f048f2` → `7584a58`)

**RED**: View 단위 테스트 30개 작성
**GREEN**: 콘솔 UI 6개 View 구현

| 파일 | 역할 |
|------|------|
| `views/main_view.py` | 메인 메뉴 출력 |
| `views/sample_view.py` | 시료 등록·목록 |
| `views/order_view.py` | 주문 접수·목록 |
| `views/monitoring_view.py` | 재고 현황 대시보드 |
| `views/production_view.py` | 생산 현황·진행률 바 |
| `views/release_view.py` | 출고 처리 |

---

## Phase 5 — main.py (커밋: `09a0599` → `ba727fe`)

**RED**: main.py 단위 테스트 22개 작성
**GREEN**: 메인 루프 및 메뉴 핸들러 구현

- 메뉴 진입마다 `ProductionController.tick()` 호출로 생산 완료 자동 처리
- 각 메뉴 핸들러 (`run_sample_menu`, `run_order_menu`, `run_approval_menu`, `run_monitoring`, `run_production_view`, `run_release_menu`) 구현

---

## Phase 6 — 전용 테스트 보강 (커밋: `5021048` → `dfbbc42`)

Controller별 독립 테스트 파일 3개, 41개 케이스 추가

| 파일 | 케이스 수 | 주요 커버리지 |
|------|-----------|---------------|
| `tests/test_sample_controller.py` | 13 | 등록, 중복 ID, 수율 범위 검증, total_stock 등 |
| `tests/test_order_controller.py` | 18 | 재고 충분/부족 분기, REJECTED, 존재하지 않는 주문, count_by_status 등 |
| `tests/test_production_controller.py` | 10 | tick 완료 감지, DONE 상태 건너뜀, 큐 없을 때 |

---

## 버그 수정

### BUG-1: 승인 메뉴 시료명 오표시 (커밋: `99d86ac`)

- **증상**: 주문 승인 목록에 시료명이 출력되어야 할 자리에 잘못된 값이 표시됨
- **원인**: `run_approval_menu`에서 `sample_ctrl.get_sample_by_id` 호출 후 시료명을 표시하던 로직이 `o.customer`가 아닌 잘못된 변수를 참조
- **수정**: `sample_ctrl` 호출 제거, `o.customer[:20]` 직접 출력으로 단순화
- **테스트**: 고객명/시료명 출력 검증 케이스 추가

---

### BUG-2: 생산 완료 시 시료 재고 미반영 (커밋: `984677b`)

- **증상**: 생산이 완료돼도 `Sample.stock`이 증가하지 않음
- **원인**: `ProductionController._complete_job()`에서 주문 상태만 `CONFIRMED`로 변경하고 `sample.stock` 갱신 코드가 누락됨
- **수정**:
  ```python
  sample.stock += job.actual_production_qty - order.quantity
  self._sample_repo.save(sample)
  ```
- **테스트**: `stock=30, actual_qty=206, quantity=200 → 완료 후 stock=36` 케이스 추가

---

### BUG-3: 모니터링 재고 부족 이중 계산 (커밋: `852352b`)

- **증상**: CONFIRMED 상태 주문이 `active_demand`에 포함되어 재고가 실제보다 부족하게 표시됨
- **원인**: `active_demand` 집계 시 `CONFIRMED` 주문도 합산 → CONFIRMED 처리 시 이미 `stock`에서 차감됐으므로 이중 계산 발생
- **수정**: `active_demand` 기준을 `RESERVED`, `PRODUCING`으로 한정
  ```python
  # Before: ("RESERVED", "PRODUCING", "CONFIRMED")
  # After:  ("RESERVED", "PRODUCING")
  ```
- **테스트**: CONFIRMED 주문 제외 검증 케이스 21개 추가

---

## UI 개선 — ANSI 색상 적용 (커밋: `5fb5dda`)

`views/color.py` 모듈 신규 추가 후 전체 View에 색상 적용

| 요소 | 색상 |
|------|------|
| 구분선 | DIM 회색 |
| 제목/섹션 | 굵은 CYAN |
| 메뉴 번호 | 밝은 노랑, [0] 종료는 빨강 |
| 대시보드 수치 | 노랑, 생산 대기: 마젠타 |
| `[완료]` | 밝은 초록 |
| `[오류]` | 밝은 빨강 |
| 상태 배지 | RESERVED=노랑, PRODUCING=마젠타, CONFIRMED=하늘, RELEASED=초록, REJECTED=DIM |
| 재고 레이블 | 여유=초록, 부족=노랑, 고갈=빨강 |
| 진행률 바 | 채워진 부분 CYAN, 빈 부분 DIM |

---

## 최종 테스트 결과

```
Ran 173 tests in 0.37s
OK
```

| Phase | 테스트 파일 | 케이스 수 |
|-------|-------------|-----------|
| Phase 1 | test_models.py | 19 |
| Phase 2 | test_repositories.py | 23 |
| Phase 3 | test_controllers.py | 36 |
| Phase 4 | test_views.py | 30 |
| Phase 5 | test_main.py | 24 |
| Phase 6 | test_sample/order/production_controller.py | 41 |
| **합계** | | **173** |

---

## E2E 테스트 (2026-05-08)

실제 컨트롤러·레포지터리 스택을 임시 파일로 구동해 전체 비즈니스 흐름을 검증했다.
`data/` 실데이터를 건드리지 않도록 각 테스트마다 독립 임시 디렉토리를 사용한다.

### 실행 결과

```
============================= test session starts =============================
platform win32 -- Python 3.14.4, pytest-9.0.2
collected 41 items

41 passed in 0.73s
==============================
```

### 시나리오별 케이스 목록

| 시나리오 | 케이스 수 | 검증 항목 |
|----------|-----------|-----------|
| 시료 등록/조회/검색 | 8 | ID 자동 채번, 중복 등록, 유효성 오류(수율·재고·생산시간), 이름·ID 검색 |
| 주문 생성 | 5 | RESERVED 상태, 시퀀스 증가, 존재하지 않는 시료 ID, 0 수량, 공백 고객명 |
| 승인 — 재고 충분 | 4 | CONFIRMED 전환, 재고 차감, 중복 승인 오류, 존재하지 않는 주문 |
| 승인 — 재고 부족 | 5 | PRODUCING 전환, 생산 잡 생성, 실생산량 공식, RUNNING/WAITING 큐 상태 |
| 주문 거절 | 3 | REJECTED 전환, CONFIRMED 거절 오류, 존재하지 않는 주문 |
| 생산 완료 감지 (`tick`) | 4 | CONFIRMED 자동 전환, 다음 WAITING 잡 RUNNING 시작, 빈 큐 처리, 잉여 재고 반영 |
| 출고 처리 | 4 | RELEASED 전환, RESERVED 출고 오류, 존재하지 않는 주문, confirmed 목록 필터링 |
| 통합 워크플로 | 4 | 재고 경로 전체 흐름, 생산 경로 전체 흐름, 거절 경로, 혼합 상태 count_by_status |
| 생산 상태 조회 | 4 | 빈 큐, 실행 중 잡 조회, WAITING 대기열 조회, 진행률 0~100 범위 |
| **합계** | **41** | |

### 테스트 파일

`tests/e2e_test.py`

---

## 커밋 히스토리 요약

| 커밋 | 날짜 | 내용 |
|------|------|------|
| `2bebf6e` | 2026-05-08 | 프로젝트 초기화: PRD, CLAUDE.md, PLAN, 설계 문서 |
| `e4a4790` | 2026-05-08 | RED — Phase 1 모델 테스트 19개 |
| `52f969c` | 2026-05-08 | GREEN — Phase 1 Models 구현 |
| `da90068` | 2026-05-08 | RED — Phase 2 Repository 테스트 23개 |
| `6390b11` | 2026-05-08 | GREEN — Phase 2 Repositories 구현 |
| `dd45dbd` | 2026-05-08 | RED — Phase 3 Controller 테스트 36개 |
| `976f769` | 2026-05-08 | GREEN — Phase 3 Controllers 구현 |
| `3f048f2` | 2026-05-08 | RED — Phase 4 View 테스트 30개 |
| `7584a58` | 2026-05-08 | GREEN — Phase 4 Views 구현 |
| `09a0599` | 2026-05-08 | RED — Phase 5 main.py 테스트 22개 |
| `ba727fe` | 2026-05-08 | GREEN — Phase 5 main.py 구현 |
| `5021048` | 2026-05-08 | Phase 6 — Controller 전용 테스트 35개 |
| `dfbbc42` | 2026-05-08 | docs: Phase 6 체크리스트 완료 |
| `99d86ac` | 2026-05-08 | fix: 승인 메뉴 고객명 오표시 수정 |
| `5fb5dda` | 2026-05-08 | feat: ANSI 색상 UI 개선 |
| `984677b` | 2026-05-08 | fix: 생산 완료 시 재고 미반영 버그 수정 |
| `3157360` | 2026-05-08 | docs: 버그 수정 내용 문서 반영 |
| `852352b` | 2026-05-08 | fix: 모니터링 CONFIRMED 이중 계산 수정 |
| `cd81d6b` | 2026-05-08 | docs: active_demand 수정 내용 반영 |
| `12c3aed` | 2026-05-08 | chore: .claude 폴더 트래킹 추가 |
