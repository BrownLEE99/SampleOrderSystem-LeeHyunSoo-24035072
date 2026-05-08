# Phase 4: Views

> 역할: 콘솔 출력과 사용자 입력 수집만. 비즈니스 로직 없음.  
> 위치: `views/`  
> 의존성: `models/` (표시용 데이터 수신)

---

## 공통 규칙

| 항목 | 규칙 |
|------|------|
| 구분선 | `"=" * 60` (ANSI DIM 적용) |
| 메뉴 프롬프트 | `선택 > ` (ANSI YELLOW 적용) |
| 오류 메시지 | `[오류] 메시지` (ANSI BRED) |
| 완료 메시지 | `[완료] 메시지` (ANSI BGREEN) |
| 상태 표기 | `[RESERVED]` 등 — `badge()` 헬퍼로 색상 자동 적용 |
| 출력 | `print()` |
| 입력 | `input()` |
| 비즈니스 로직 | 금지 |
| 색상 모듈 | `from views.color import C, SEP, DASH, badge, ok, err` |

---

## 0. `views/color.py`

ANSI 색상 상수와 공통 헬퍼를 집중 관리하는 모듈.  
Windows 콘솔 ANSI 처리 활성화(`os.system("")`)를 포함한다.

```python
import os, sys
if sys.platform == "win32":
    os.system("")

class C:
    RESET = "\033[0m";  BOLD = "\033[1m";  DIM = "\033[2m"
    BRED = "\033[91m";  BGREEN = "\033[92m";  BYELLOW = "\033[93m"
    BCYAN = "\033[96m"; BWHITE = "\033[97m";  MAGENTA = "\033[35m"
    BMAGENTA = "\033[95m"; YELLOW = "\033[33m"; CYAN = "\033[36m"

SEP  = C.DIM + "=" * 60 + C.RESET   # 구분선 (DIM gray)
DASH = C.DIM + "-" * 60 + C.RESET   # 보조 구분선
```

| 헬퍼 | 반환 예시 | 설명 |
|------|-----------|------|
| `badge(status)` | `\033[93m[RESERVED]\033[0m` | 상태 배지 (색상 자동) |
| `stock_badge(label)` | `\033[92m[여유]\033[0m` | 재고 상태 배지 |
| `ok(msg)` | `\033[92m[완료]\033[0m msg` | 완료 메시지 |
| `err(msg)` | `\033[91m[오류]\033[0m msg` | 오류 메시지 |

**상태별 색상:**

| 상태 | 색상 |
|------|------|
| RESERVED | BYELLOW (밝은 노랑) |
| PRODUCING | BMAGENTA (밝은 마젠타) |
| CONFIRMED | BCYAN (밝은 하늘) |
| RELEASED | BGREEN (밝은 초록) |
| REJECTED | DIM (회색) |
| 재고 여유 | BGREEN |
| 재고 부족 | BYELLOW |
| 재고 고갈 | BRED |

---

## 1. `views/__init__.py`

```python
from views.main_view import MainView
from views.sample_view import SampleView
from views.order_view import OrderView
from views.monitoring_view import MonitoringView
from views.production_view import ProductionView
from views.release_view import ReleaseView
```

---

## 2. `views/main_view.py`

### 화면 출력 예시

```
============================================================
  S-Semi 반도체 시료 생산주문관리 시스템
  현재 시각: 2026-05-08 14:30:00
============================================================
  등록 시료:  5종  |  총 재고: 1,200 ea
  전체 주문: 42건  |  생산라인 대기:    3건
============================================================
[1] 시료 관리
[2] 시료 주문
[3] 주문 승인/거절
[4] 모니터링
[5] 생산라인 조회
[6] 출고 처리
[0] 종료
============================================================
선택 >
```

### 전체 코드

```python
from datetime import datetime


class MainView:
    def show_dashboard_and_menu(
        self,
        sample_count: int,
        total_stock: int,
        total_orders: int,
        producing_count: int,
    ) -> str:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print("=" * 60)
        print("  S-Semi 반도체 시료 생산주문관리 시스템")
        print(f"  현재 시각: {now}")
        print("=" * 60)
        print(f"  등록 시료: {sample_count:>3}종  |  총 재고: {total_stock:,} ea")
        print(f"  전체 주문: {total_orders:>3}건  |  생산라인 대기: {producing_count:>4}건")
        print("=" * 60)
        print("[1] 시료 관리")
        print("[2] 시료 주문")
        print("[3] 주문 승인/거절")
        print("[4] 모니터링")
        print("[5] 생산라인 조회")
        print("[6] 출고 처리")
        print("[0] 종료")
        print("=" * 60)
        return input("선택 > ").strip()
```

### 메서드 명세

| 메서드 | 파라미터 | 반환 | 설명 |
|--------|----------|------|------|
| `show_dashboard_and_menu(sample_count, total_stock, total_orders, producing_count)` | `int, int, int, int` | `str` | 대시보드 출력 + 메뉴 입력 수신 |

---

## 3. `views/sample_view.py`

### 하위 메뉴 화면

```
============================================================
  [시료 관리]
============================================================
[1] 시료 등록
[2] 시료 조회
[3] 시료 검색
[0] 돌아가기
선택 >
```

### 시료 목록 화면 (페이지네이션)

```
============================================================
  [시료 목록]  (페이지 1 / 3)
============================================================
  ID      시료명                    생산시간   수율    재고
  S-001   실리콘 웨이퍼-8인치        0.5분/ea  92.0%   480 ea
  S-002   GaN 기판-4인치             1.2분/ea  88.0%     0 ea
  S-003   SiC 웨이퍼-6인치           0.8분/ea  90.0%    50 ea
  ...
============================================================
[N] 다음 페이지  [P] 이전 페이지  [0] 돌아가기
선택 >
```

### 전체 코드

```python
from models.sample import Sample

PAGE_SIZE = 10


class SampleView:
    def show_sample_menu(self) -> str:
        print("=" * 60)
        print("  [시료 관리]")
        print("=" * 60)
        print("[1] 시료 등록")
        print("[2] 시료 조회")
        print("[3] 시료 검색")
        print("[0] 돌아가기")
        return input("선택 > ").strip()

    def input_sample_data(self) -> dict:
        print("=" * 60)
        print("  [시료 등록]")
        print("=" * 60)
        name = input("시료명: ").strip()
        avg_time_str = input("평균 생산시간 (분/ea): ").strip()
        yield_str = input("수율 (예: 0.92): ").strip()
        stock_str = input("초기 재고 수량 (ea): ").strip()
        return {
            "name": name,
            "avg_production_time_str": avg_time_str,
            "yield_rate_str": yield_str,
            "stock_str": stock_str,
        }

    def show_samples(self, samples: list[Sample], page: int, total_pages: int) -> str:
        print("=" * 60)
        print(f"  [시료 목록]  (페이지 {page} / {total_pages})")
        print("=" * 60)
        print(f"  {'ID':<8} {'시료명':<22} {'생산시간':>10} {'수율':>7} {'재고':>8}")
        print("-" * 60)
        start = (page - 1) * PAGE_SIZE
        end = start + PAGE_SIZE
        for s in samples[start:end]:
            print(
                f"  {s.sample_id:<8} {s.name:<22} "
                f"{s.avg_production_time:>7.1f}분/ea "
                f"{s.yield_rate * 100:>5.1f}% "
                f"{s.stock:>6} ea"
            )
        print("=" * 60)
        nav = []
        if page < total_pages:
            nav.append("[N] 다음")
        if page > 1:
            nav.append("[P] 이전")
        nav.append("[0] 돌아가기")
        print("  " + "  ".join(nav))
        return input("선택 > ").strip().upper()

    def input_search_keyword(self) -> str:
        print("=" * 60)
        print("  [시료 검색]")
        print("=" * 60)
        return input("검색어 (시료명 또는 ID): ").strip()

    def show_search_result(self, samples: list[Sample]) -> None:
        if not samples:
            print("[오류] 검색 결과가 없습니다.")
            return
        print("=" * 60)
        print(f"  검색 결과: {len(samples)}건")
        print("-" * 60)
        for s in samples:
            print(f"  {s.sample_id}  {s.name}  재고: {s.stock} ea")
        print("=" * 60)

    def show_register_result(self, sample: Sample) -> None:
        print(f"[완료] 시료가 등록되었습니다. ID: {sample.sample_id} / {sample.name}")

    def show_error(self, message: str) -> None:
        print(f"[오류] {message}")
```

### 페이지네이션 처리 방식

View는 전체 목록을 받아 `PAGE_SIZE = 10` 기준으로 슬라이싱. Controller는 전체 목록만 반환.

```python
total_pages = max(1, math.ceil(len(samples) / PAGE_SIZE))
```

---

## 4. `views/order_view.py`

### 주문 입력 화면

```
============================================================
  [시료 주문]
============================================================
시료 ID (예: S-001): S-003
고객명: 서울대학교 반도체연구실
주문 수량 (ea): 150
============================================================
[완료] 주문이 접수되었습니다.
  주문번호: ORD-20260508-0007
  시료: S-003 / SiC 웨이퍼-6인치
  고객: 서울대학교 반도체연구실
  수량: 150 ea
  상태: [RESERVED]
  접수일시: 2026-05-08T09:32:15
============================================================
```

### 전체 코드

```python
from models.order import Order


class OrderView:
    def input_order_data(self) -> dict:
        print("=" * 60)
        print("  [시료 주문]")
        print("=" * 60)
        sample_id = input("시료 ID (예: S-001): ").strip()
        customer = input("고객명: ").strip()
        quantity_str = input("주문 수량 (ea): ").strip()
        return {
            "sample_id": sample_id,
            "customer": customer,
            "quantity_str": quantity_str,
        }

    def show_order_result(self, order: Order, sample_name: str) -> None:
        print("=" * 60)
        print("[완료] 주문이 접수되었습니다.")
        print(f"  주문번호: {order.order_id}")
        print(f"  시료: {order.sample_id} / {sample_name}")
        print(f"  고객: {order.customer}")
        print(f"  수량: {order.quantity} ea")
        print(f"  상태: [{order.status}]")
        print(f"  접수일시: {order.created_at}")
        print("=" * 60)

    def show_error(self, message: str) -> None:
        print(f"[오류] {message}")
```

---

## 5. `views/monitoring_view.py`

### 모니터링 화면

```
============================================================
  [모니터링]
============================================================
[주문 현황]
  RESERVED  :  5건
  PRODUCING :  3건
  CONFIRMED :  8건
  RELEASED  : 26건
------------------------------------------------------------
[재고 현황]
  S-001  실리콘 웨이퍼-8인치      재고:   480 ea  [여유]
  S-002  GaN 기판-4인치           재고:     0 ea  [고갈]
  S-003  SiC 웨이퍼-6인치         재고:    50 ea  [부족]
============================================================
```

### 전체 코드

```python
from models.sample import Sample


class MonitoringView:
    def show_monitoring(
        self,
        order_counts: dict,
        stock_status: list[dict],
    ) -> None:
        print("=" * 60)
        print("  [모니터링]")
        print("=" * 60)
        print("[주문 현황]")
        for status in ("RESERVED", "PRODUCING", "CONFIRMED", "RELEASED"):
            count = order_counts.get(status, 0)
            print(f"  {status:<12}: {count:>3}건")
        print("-" * 60)
        print("[재고 현황]")
        for item in stock_status:
            s: Sample = item["sample"]
            label: str = item["label"]  # "여유" | "부족" | "고갈"
            print(f"  {s.sample_id:<8} {s.name:<22} 재고: {s.stock:>5} ea  [{label}]")
        print("=" * 60)
        input("계속하려면 Enter를 누르세요...")
```

### `stock_status` 파라미터 구조

```python
[
    {"sample": Sample, "label": "여유"},
    {"sample": Sample, "label": "고갈"},
    {"sample": Sample, "label": "부족"},
]
```

재고 상태 레이블 계산은 `main.py` 또는 별도 헬퍼에서 처리 (View 외부).

---

## 6. `views/production_view.py`

### 생산라인 화면

```
============================================================
  [생산라인 조회]
============================================================
[현재 생산 중]
  주문번호  : ORD-20260508-0012
  시료      : S-003 / SiC 웨이퍼-6인치
  주문량    : 200 ea  |  부족분: 170 ea  |  실생산량: 206 ea
  진행률    : ████████████░░░░░░░░  72.3%
  완료 예정 : 2026-05-08 16:45:00
------------------------------------------------------------
[대기 목록]  (3건)
  #1  ORD-20260508-0015  S-001 / 실리콘 웨이퍼-8인치  100 ea
       → 예상완료: 2026-05-08 17:10:00
  #2  ORD-20260508-0018  S-002 / GaN 기판-4인치        50 ea
       → 예상완료: 2026-05-08 18:00:00
============================================================
```

### 전체 코드

```python
class ProductionView:
    def show_production_status(self, status: dict) -> None:
        print("=" * 60)
        print("  [생산라인 조회]")
        print("=" * 60)

        running = status["running"]
        if running is None:
            print("  현재 생산 중인 작업이 없습니다.")
        else:
            job = running["job"]
            order = running["order"]
            sample = running["sample"]
            progress = running["progress"]
            est_end = running["estimated_end"]

            filled = int(progress / 5)
            bar = "█" * filled + "░" * (20 - filled)

            print("[현재 생산 중]")
            print(f"  주문번호  : {order.order_id}")
            print(f"  시료      : {sample.sample_id} / {sample.name}")
            print(f"  주문량    : {order.quantity} ea  |  부족분: {job.shortage} ea  |  실생산량: {job.actual_production_qty} ea")
            print(f"  진행률    : {bar}  {progress:.1f}%")
            print(f"  완료 예정 : {est_end}")

        waiting_list = status["waiting"]
        print("-" * 60)
        if not waiting_list:
            print("  대기 중인 작업이 없습니다.")
        else:
            print(f"[대기 목록]  ({len(waiting_list)}건)")
            for item in waiting_list:
                job = item["job"]
                order = item["order"]
                sample = item["sample"]
                est_end = item["estimated_end"]
                print(f"  #{item['rank']}  {order.order_id}  {sample.sample_id} / {sample.name}  {order.quantity} ea")
                print(f"       → 예상완료: {est_end}")

        print("=" * 60)
        input("계속하려면 Enter를 누르세요...")
```

---

## 7. `views/release_view.py`

### 출고 처리 화면

```
============================================================
  [출고 처리]
============================================================
  번호  주문번호              시료                  수량   상태
  1     ORD-20260508-0003    S-001 / 실리콘 웨이퍼  200 ea  [CONFIRMED]
  2     ORD-20260508-0007    S-003 / SiC 웨이퍼     150 ea  [CONFIRMED]
============================================================
출고할 번호 선택 (0: 돌아가기) > 1
============================================================
[완료] 출고 처리가 완료되었습니다.
  주문번호: ORD-20260508-0003
  상태: [RELEASED]
  처리일시: 2026-05-08T11:20:00
============================================================
```

### 전체 코드

```python
from models.order import Order


class ReleaseView:
    def show_confirmed_orders(self, orders: list[Order], sample_names: dict[str, str]) -> None:
        print("=" * 60)
        print("  [출고 처리]")
        print("=" * 60)
        if not orders:
            print("  출고 대기 중인 주문이 없습니다.")
            print("=" * 60)
            return
        print(f"  {'번호':<4} {'주문번호':<22} {'시료':<24} {'수량':>7}   상태")
        print("-" * 60)
        for i, o in enumerate(orders, 1):
            name = sample_names.get(o.sample_id, o.sample_id)
            print(f"  {i:<4} {o.order_id:<22} {o.sample_id} / {name:<16} {o.quantity:>5} ea  [{o.status}]")
        print("=" * 60)

    def input_order_selection(self, orders: list[Order]) -> str:
        if not orders:
            return "0"
        return input("출고할 번호 선택 (0: 돌아가기) > ").strip()

    def show_release_result(self, order: Order) -> None:
        print("=" * 60)
        print("[완료] 출고 처리가 완료되었습니다.")
        print(f"  주문번호: {order.order_id}")
        print(f"  상태: [{order.status}]")
        print(f"  처리일시: {order.updated_at}")
        print("=" * 60)

    def show_error(self, message: str) -> None:
        print(f"[오류] {message}")
```

---

## 8. 승인/거절 화면 (`main.py`에서 조합)

### 목록 표시 + 선택 입력 패턴

```
============================================================
  [주문 승인/거절]
============================================================
  번호  주문번호              시료    고객명                수량
  1     ORD-20260508-0005    S-003   서울대학교 연구실      200 ea
  2     ORD-20260508-0006    S-001   삼성전자 파운드리      100 ea
============================================================
처리할 번호 선택 (0: 돌아가기) > 1

선택된 주문: ORD-20260508-0005
[1] 승인
[2] 거절
[0] 취소
선택 >
```

승인 결과 (CONFIRMED):
```
============================================================
[완료] 주문이 승인되었습니다.
  결과: 재고 충분 → [CONFIRMED]
  재고 차감: 200 ea (잔여: 280 ea)
============================================================
```

승인 결과 (PRODUCING):
```
============================================================
[완료] 주문이 승인되었습니다.
  결과: 재고 부족 → [PRODUCING]
  부족분: 170 ea  |  실생산량: 206 ea  |  예상 생산시간: 103.0분
============================================================
```

---

## 9. 입력 유효성 검사 위임 패턴

View는 문자열 그대로 수신. 변환과 검사는 Controller 또는 `main.py`에서 처리.

```python
# main.py에서의 처리 예시
raw = order_view.input_order_data()
try:
    quantity = int(raw["quantity_str"])
    order = order_ctrl.create_order(raw["sample_id"], raw["customer"], quantity)
    sample = sample_ctrl.get_sample_by_id(order.sample_id)
    order_view.show_order_result(order, sample.name)
except ValueError as e:
    order_view.show_error(str(e))
```

---

## 10. 구현 체크리스트

- [x] `views/__init__.py` 작성
- [x] `views/main_view.py` — 대시보드 + 메뉴 선택
- [x] `views/sample_view.py` — 하위 메뉴 / 등록 폼 / 목록(페이지네이션) / 검색 결과
- [x] `views/order_view.py` — 주문 입력 폼 / 접수 결과
- [x] `views/monitoring_view.py` — 주문 현황 / 재고 현황
- [x] `views/production_view.py` — 생산 중 정보 / 대기 목록
- [x] `views/release_view.py` — CONFIRMED 목록 / 출고 완료 메시지
- [x] 비즈니스 로직 없음 확인 (순수 출력/입력만)
- [x] 구분선 `"=" * 60` 통일 확인
- [x] 오류/완료 메시지 형식 확인 (`[오류]` / `[완료]`)
