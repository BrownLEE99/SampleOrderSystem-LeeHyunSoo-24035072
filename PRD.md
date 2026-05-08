# PRD.md — 반도체 시료 생산주문관리 시스템

## 1. 배경 및 목적

가상의 반도체 회사 S-Semi는 연구소·팹리스·대학 연구실 등에 반도체 시료(Sample)를 납품한다.
주문량 급증으로 엑셀·메모장 기반 관리가 한계에 달했고, 재고·공정 현황 파악이 어려워졌다.
이를 해결하기 위해 콘솔 기반의 반도체 시료 생산주문관리 시스템을 개발한다.

---

## 2. 사용자 및 역할

| 역할 | 설명 |
|------|------|
| 고객 | 시료를 이메일로 요청하는 외부 주체 (시스템 직접 사용 X) |
| 주문 담당자 | 고객 요청을 받아 주문서를 생성하고 상태를 관리 |
| 생산 담당자 | 시료를 등록하고, 주문을 승인·거절하며 생산라인을 운영 |

---

## 3. 주문 상태 흐름

```
[RESERVED] ──승인+재고충분──→ [CONFIRMED] ──출고처리──→ [RELEASED]
     │                              ↑
     │──승인+재고부족──→ [PRODUCING] ──생산완료──┘
     │
     └──거절──→ [REJECTED]  (모니터링 제외)
```

| 상태 | 의미 |
|------|------|
| RESERVED | 주문 접수 완료 |
| REJECTED | 주문 거절 (정상 흐름 외, 모니터링 제외) |
| PRODUCING | 승인 완료 + 재고 부족 → 생산 중 |
| CONFIRMED | 승인 완료 + 출고 대기 |
| RELEASED | 출고 완료 |

---

## 4. 기능 명세

### 4-1. 메인 메뉴

시스템 기동 시 표시되는 대시보드 + 메뉴 선택 화면.

표시 정보:
- 현재 시각
- 등록 시료 수, 총 재고 수량
- 전체 주문 건수, 생산라인 대기 건수

메뉴 목록:
```
[1] 시료 관리
[2] 시료 주문
[3] 주문 승인/거절
[4] 모니터링
[5] 생산라인 조회
[6] 출고 처리
[0] 종료
```

---

### 4-2. 시료 관리

시스템에 등록된 시료를 관리한다. 등록된 시료만 주문 가능하다.

**시료 속성:**

| 필드 | 타입 | 설명 |
|------|------|------|
| sample_id | str | 고유 ID (예: S-001) |
| name | str | 시료명 (예: 실리콘 웨이퍼-8인치) |
| avg_production_time | float | 개당 평균 생산시간 (분/ea) |
| yield_rate | float | 수율 (0.0 ~ 1.0, 예: 0.92) |
| stock | int | 현재 재고 수량 (ea) |

**기능:**
- 시료 등록: 위 속성 값 입력 → 저장
- 시료 조회: 전체 목록 + 현재 재고 표시 (페이지네이션 지원)
- 시료 검색: 이름 또는 sample_id로 검색

---

### 4-3. 시료 주문

고객 요청을 시스템에 주문으로 등록한다.

**입력값:**
- 시료 ID
- 고객명
- 주문 수량

**주문 속성:**

| 필드 | 타입 | 설명 |
|------|------|------|
| order_id | str | 주문번호 (예: ORD-20260416-0043) |
| sample_id | str | 주문한 시료 ID |
| customer | str | 고객명 |
| quantity | int | 주문 수량 |
| status | str | 주문 상태 |
| created_at | str | 주문 생성 일시 (ISO 8601) |
| updated_at | str | 상태 변경 일시 (ISO 8601) |

주문 등록 시 상태는 `RESERVED`, 주문번호는 `ORD-YYYYMMDD-XXXX` 형식으로 자동 채번.

---

### 4-4. 주문 승인/거절

RESERVED 상태의 주문 목록을 조회하고 승인 또는 거절 처리한다.

**승인 처리 흐름:**
1. RESERVED 주문 목록 표시
2. 처리할 주문 번호 선택
3. 재고 확인
   - 재고 >= 주문량: 즉시 `CONFIRMED` 전환, 재고에서 주문량 차감
   - 재고 < 주문량: 생산라인 큐에 자동 등록, `PRODUCING` 전환
4. 화면에 처리 결과 표시 (재고 현황, 생산 예정량 등)

**거절 처리:** 선택한 주문을 즉시 `REJECTED` 전환.

---

### 4-5. 모니터링

시스템 전체 상태를 한눈에 파악한다. REJECTED 주문은 제외.

**주문량 확인:**
- 상태별 주문 건수 표시 (RESERVED / PRODUCING / CONFIRMED / RELEASED)

**재고량 확인:**
- 시료별 현재 재고 수량
- 재고 상태 표기:
  - `여유`: 주문(RESERVED+PRODUCING) 대비 재고 충분
  - `부족`: 주문 대비 재고 수량 부족
  - `고갈`: 재고 수량 = 0

---

### 4-6. 생산라인 조회

생산라인의 현재 상태와 대기 큐를 표시한다.

**생산량 계산 공식:**
```
실 생산량 = ceil(부족분 / (수율 × 0.9))
총 생산시간 = 평균 생산시간 × 실 생산량
```
- 부족분 = 주문량 - 현재 재고
- 수율 오차 10% 버퍼 포함
- 생산 완료 시 주문 상태: `PRODUCING → CONFIRMED`

**표시 정보:**
- 현재 생산 중인 주문 정보 (주문번호, 시료, 주문량, 부족분, 실생산량, 진행률, 완료 예정시각)
- 대기 중인 주문 목록 (FIFO 순, 주문번호·시료·주문량·실생산량·예상완료시각)

**스케줄링 전략:** FIFO (선입선출)

> 생산라인은 시뮬레이션 방식으로 동작한다. 실제 백그라운드 스레드 없이, 메뉴 진입 시점 기준으로 경과 시간을 계산하여 생산 완료 여부를 판정한다.

---

### 4-7. 출고 처리

CONFIRMED 상태의 주문을 선택하여 출고 처리한다.

- CONFIRMED 주문 목록 표시
- 출고할 주문 선택
- 주문 상태 `CONFIRMED → RELEASED` 전환
- 처리 일시 기록

---

## 5. 데이터 모델 (JSON 파일)

### data/samples.json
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

### data/orders.json
```json
[
  {
    "order_id": "ORD-20260416-0043",
    "sample_id": "S-003",
    "customer": "삼성전자 파운드리",
    "quantity": 200,
    "status": "RESERVED",
    "created_at": "2026-04-16T09:32:15",
    "updated_at": "2026-04-16T09:32:15"
  }
]
```

### data/production_queue.json
```json
[
  {
    "queue_id": "PQ-20260416-0001",
    "order_id": "ORD-20260416-0043",
    "sample_id": "S-003",
    "shortage": 170,
    "actual_production_qty": 206,
    "total_production_time": 165.0,
    "enqueued_at": "2026-04-16T09:35:00",
    "started_at": "2026-04-16T09:40:00",
    "status": "RUNNING"
  }
]
```

---

## 6. 기술 스택

| 항목 | 선택 |
|------|------|
| 언어 | Python 3.10+ |
| 데이터 저장 | JSON 파일 (data/ 디렉토리) |
| 아키텍처 | MVC (Model / Controller / View) |
| 외부 라이브러리 | 표준 라이브러리만 사용 (json, datetime, math, os, uuid 등) |
| 테스트 | unittest (표준 라이브러리) |

---

## 7. 프로젝트 디렉토리 구조

```
SampleOrderSystem/
├── CLAUDE.md
├── PRD.md
├── README.md
├── main.py                        # 진입점
├── models/
│   ├── __init__.py
│   ├── sample.py                  # Sample 데이터 클래스
│   ├── order.py                   # Order 데이터 클래스 + OrderStatus Enum
│   └── production_job.py          # ProductionJob 데이터 클래스
├── repositories/
│   ├── __init__.py
│   ├── base_repository.py         # JSON 파일 R/W 공통 로직
│   ├── sample_repository.py
│   ├── order_repository.py
│   └── production_repository.py
├── controllers/
│   ├── __init__.py
│   ├── sample_controller.py
│   ├── order_controller.py
│   ├── production_controller.py
│   └── release_controller.py
├── views/
│   ├── __init__.py
│   ├── color.py                       # ANSI 색상 헬퍼
│   ├── main_view.py
│   ├── sample_view.py
│   ├── order_view.py
│   ├── monitoring_view.py
│   ├── production_view.py
│   └── release_view.py
├── utils/
│   └── datetime_utils.py              # now_str(), parse_dt() 공통 유틸
├── data/
│   ├── samples.json
│   ├── orders.json
│   └── production_queue.json
└── tests/
    ├── __init__.py
    ├── test_models.py
    ├── test_repositories.py
    ├── test_controllers.py
    ├── test_views.py
    ├── test_main.py
    ├── test_sample_controller.py
    ├── test_order_controller.py
    ├── test_production_controller.py
    └── e2e_test.py
```

---

## 8. 비기능 요구사항

- 데이터 영속성: 프로그램 재실행 후에도 데이터 유지
- 콘솔 기반 UI: 번호 입력 방식의 메뉴 선택
- 입력 유효성 검사: 잘못된 입력 시 오류 메시지 출력 후 재입력 유도
- 생산라인 시뮬레이션: 실시간 스레드 없이 시간 기반 계산으로 처리

---

## 9. 제출 요구사항 (미션2)

- Repository 이름: `SampleOrderSystem-본인영문이름-사번`
- Public Repository
- 포함 항목: CLAUDE.md, PRD.md, Harness, Test script, CleanCode, Commit 이력
