# Phase 5: main.py

> 역할: 진입점. 의존성 조립 + 메인 루프 실행.  
> 위치: `main.py` (프로젝트 루트)  
> 의존성: 모든 Controller + View

---

## 1. 전체 구조 개요

```
main.py
├── 의존성 조립 (Repository → Controller, View 인스턴스 생성)
├── main_loop()
│   └── while True:
│       ├── production_controller.tick()      # 생산 완료 체크
│       ├── 대시보드 데이터 수집
│       ├── show_dashboard_and_menu()         # 화면 출력 + 입력 수신
│       └── 메뉴 분기
│           ├── "1" → run_sample_menu()
│           ├── "2" → run_order_menu()
│           ├── "3" → run_approval_menu()
│           ├── "4" → run_monitoring()
│           ├── "5" → run_production_view()
│           ├── "6" → run_release_menu()
│           └── "0" → break
```

---

## 2. 전체 코드

```python
import math
from models.order import OrderStatus
from repositories.sample_repository import SampleRepository
from repositories.order_repository import OrderRepository
from repositories.production_repository import ProductionRepository
from controllers.sample_controller import SampleController
from controllers.order_controller import OrderController
from controllers.production_controller import ProductionController
from controllers.release_controller import ReleaseController
from views.main_view import MainView
from views.sample_view import SampleView, PAGE_SIZE
from views.order_view import OrderView
from views.monitoring_view import MonitoringView
from views.production_view import ProductionView
from views.release_view import ReleaseView


def main() -> None:
    # 의존성 조립
    sample_repo     = SampleRepository()
    order_repo      = OrderRepository()
    production_repo = ProductionRepository()

    sample_ctrl     = SampleController(sample_repo)
    order_ctrl      = OrderController(order_repo, sample_repo, production_repo)
    production_ctrl = ProductionController(production_repo, order_repo, sample_repo)
    release_ctrl    = ReleaseController(order_repo)

    main_view       = MainView()
    sample_view     = SampleView()
    order_view      = OrderView()
    monitoring_view = MonitoringView()
    production_view = ProductionView()
    release_view    = ReleaseView()

    while True:
        production_ctrl.tick()

        samples     = sample_ctrl.get_all_samples()
        all_orders  = order_repo.find_all()
        total_stock = sum(s.stock for s in samples)
        producing   = len([o for o in all_orders if o.status == OrderStatus.PRODUCING.value])

        choice = main_view.show_dashboard_and_menu(
            sample_count=len(samples),
            total_stock=total_stock,
            total_orders=len(all_orders),
            producing_count=producing,
        )

        if choice == "1":
            run_sample_menu(sample_ctrl, sample_view)
        elif choice == "2":
            run_order_menu(order_ctrl, sample_ctrl, order_view)
        elif choice == "3":
            run_approval_menu(order_ctrl, sample_ctrl, sample_view)
        elif choice == "4":
            run_monitoring(sample_ctrl, order_repo, monitoring_view)
        elif choice == "5":
            run_production_view(production_ctrl, production_view)
        elif choice == "6":
            run_release_menu(release_ctrl, sample_ctrl, release_view)
        elif choice == "0":
            print("시스템을 종료합니다.")
            break
        else:
            print("[오류] 올바른 메뉴 번호를 입력하세요.")


# ── 시료 관리 ──────────────────────────────────────────────

def run_sample_menu(sample_ctrl: SampleController, sample_view: SampleView) -> None:
    while True:
        choice = sample_view.show_sample_menu()
        if choice == "1":
            _register_sample(sample_ctrl, sample_view)
        elif choice == "2":
            _list_samples(sample_ctrl, sample_view)
        elif choice == "3":
            _search_samples(sample_ctrl, sample_view)
        elif choice == "0":
            break
        else:
            sample_view.show_error("올바른 메뉴 번호를 입력하세요.")


def _register_sample(sample_ctrl: SampleController, sample_view: SampleView) -> None:
    raw = sample_view.input_sample_data()
    try:
        avg_time = float(raw["avg_production_time_str"])
        yield_rate = float(raw["yield_rate_str"])
        stock = int(raw["stock_str"])
        sample = sample_ctrl.register_sample(raw["name"], avg_time, yield_rate, stock)
        sample_view.show_register_result(sample)
    except ValueError as e:
        sample_view.show_error(str(e))


def _list_samples(sample_ctrl: SampleController, sample_view: SampleView) -> None:
    samples = sample_ctrl.get_all_samples()
    if not samples:
        print("  등록된 시료가 없습니다.")
        return
    page = 1
    total_pages = max(1, math.ceil(len(samples) / PAGE_SIZE))
    while True:
        action = sample_view.show_samples(samples, page, total_pages)
        if action == "N" and page < total_pages:
            page += 1
        elif action == "P" and page > 1:
            page -= 1
        elif action == "0":
            break


def _search_samples(sample_ctrl: SampleController, sample_view: SampleView) -> None:
    keyword = sample_view.input_search_keyword()
    results = sample_ctrl.search_samples(keyword)
    sample_view.show_search_result(results)


# ── 시료 주문 ──────────────────────────────────────────────

def run_order_menu(
    order_ctrl: OrderController,
    sample_ctrl: SampleController,
    order_view: OrderView,
) -> None:
    raw = order_view.input_order_data()
    try:
        quantity = int(raw["quantity_str"])
        order = order_ctrl.create_order(raw["sample_id"], raw["customer"], quantity)
        sample = sample_ctrl.get_sample_by_id(order.sample_id)
        order_view.show_order_result(order, sample.name if sample else order.sample_id)
    except ValueError as e:
        order_view.show_error(str(e))


# ── 주문 승인/거절 ─────────────────────────────────────────

def run_approval_menu(
    order_ctrl: OrderController,
    sample_ctrl: SampleController,
    sample_view: SampleView,
) -> None:
    while True:
        reserved = order_ctrl.get_reserved_orders()
        print("=" * 60)
        print("  [주문 승인/거절]")
        print("=" * 60)
        if not reserved:
            print("  처리 대기 중인 주문이 없습니다.")
            print("=" * 60)
            input("계속하려면 Enter를 누르세요...")
            return

        print(f"  {'번호':<4} {'주문번호':<22} {'시료':<8} {'고객명':<22} {'수량':>6}")
        print("-" * 60)
        for i, o in enumerate(reserved, 1):
            sample = sample_ctrl.get_sample_by_id(o.sample_id)
            name = sample.name[:20] if sample else o.sample_id
            print(f"  {i:<4} {o.order_id:<22} {o.sample_id:<8} {name:<22} {o.quantity:>5} ea")
        print("=" * 60)

        sel = input("처리할 번호 선택 (0: 돌아가기) > ").strip()
        if sel == "0":
            return
        try:
            idx = int(sel) - 1
            if not (0 <= idx < len(reserved)):
                raise ValueError
        except ValueError:
            print("[오류] 올바른 번호를 입력하세요.")
            continue

        selected_order = reserved[idx]
        print(f"\n선택된 주문: {selected_order.order_id}")
        print("[1] 승인")
        print("[2] 거절")
        print("[0] 취소")
        action = input("선택 > ").strip()

        if action == "1":
            try:
                result = order_ctrl.approve_order(selected_order.order_id)
                _show_approval_result(result)
            except ValueError as e:
                print(f"[오류] {e}")
        elif action == "2":
            try:
                order_ctrl.reject_order(selected_order.order_id)
                print(f"[완료] 주문 {selected_order.order_id}이(가) 거절되었습니다.")
            except ValueError as e:
                print(f"[오류] {e}")
        elif action == "0":
            continue
        else:
            print("[오류] 올바른 번호를 입력하세요.")


def _show_approval_result(result: dict) -> None:
    print("=" * 60)
    if result["result"] == "CONFIRMED":
        order = result["order"]
        sample = result["sample"]
        print("[완료] 주문이 승인되었습니다.")
        print(f"  결과: 재고 충분 → [CONFIRMED]")
        print(f"  주문번호: {order.order_id}")
        print(f"  재고 잔여: {sample.stock} ea")
    else:
        order = result["order"]
        job = result["job"]
        print("[완료] 주문이 승인되었습니다.")
        print(f"  결과: 재고 부족 → [PRODUCING]")
        print(f"  주문번호: {order.order_id}")
        print(f"  부족분: {job.shortage} ea  |  실생산량: {job.actual_production_qty} ea")
        print(f"  예상 생산시간: {job.total_production_time:.1f}분")
    print("=" * 60)


# ── 모니터링 ───────────────────────────────────────────────

def run_monitoring(
    sample_ctrl: SampleController,
    order_repo: OrderRepository,
    monitoring_view: MonitoringView,
) -> None:
    all_orders = order_repo.find_all()
    samples = sample_ctrl.get_all_samples()

    order_counts = {}
    for status in ("RESERVED", "PRODUCING", "CONFIRMED", "RELEASED"):
        order_counts[status] = sum(1 for o in all_orders if o.status == status)

    stock_status = []
    for s in samples:
        active_demand = sum(
            o.quantity for o in all_orders
            if o.sample_id == s.sample_id
            and o.status in (
                OrderStatus.RESERVED.value,
                OrderStatus.PRODUCING.value,
                OrderStatus.CONFIRMED.value,
            )
        )
        if s.stock == 0:
            label = "고갈"
        elif s.stock < active_demand:
            label = "부족"
        else:
            label = "여유"
        stock_status.append({"sample": s, "label": label})

    monitoring_view.show_monitoring(order_counts, stock_status)


# ── 생산라인 조회 ──────────────────────────────────────────

def run_production_view(
    production_ctrl: ProductionController,
    production_view: ProductionView,
) -> None:
    status = production_ctrl.get_production_status()
    production_view.show_production_status(status)


# ── 출고 처리 ──────────────────────────────────────────────

def run_release_menu(
    release_ctrl: ReleaseController,
    sample_ctrl: SampleController,
    release_view: ReleaseView,
) -> None:
    while True:
        confirmed = release_ctrl.get_confirmed_orders()
        sample_names = {
            s.sample_id: s.name for s in sample_ctrl.get_all_samples()
        }
        release_view.show_confirmed_orders(confirmed, sample_names)

        if not confirmed:
            input("계속하려면 Enter를 누르세요...")
            return

        sel = release_view.input_order_selection(confirmed)
        if sel == "0":
            return

        try:
            idx = int(sel) - 1
            if not (0 <= idx < len(confirmed)):
                raise ValueError
        except ValueError:
            release_view.show_error("올바른 번호를 입력하세요.")
            continue

        order_id = confirmed[idx].order_id
        try:
            order = release_ctrl.release_order(order_id)
            release_view.show_release_result(order)
        except ValueError as e:
            release_view.show_error(str(e))
        return


if __name__ == "__main__":
    main()
```

---

## 3. 메인 루프 흐름

```
while True
    │
    ├─ production_ctrl.tick()
    │   └─ RUNNING 작업 완료 여부 판정
    │       ├─ 완료 → 주문 CONFIRMED, 다음 WAITING 시작
    │       └─ 미완료 → 유지
    │
    ├─ 대시보드 데이터 수집
    │   ├─ 등록 시료 수 / 총 재고
    │   └─ 전체 주문 수 / PRODUCING 건수
    │
    ├─ show_dashboard_and_menu() → choice
    │
    └─ 메뉴 분기
        ├─ "1" → run_sample_menu()       (while 루프 내부)
        ├─ "2" → run_order_menu()        (1회성)
        ├─ "3" → run_approval_menu()     (while 루프 내부)
        ├─ "4" → run_monitoring()        (1회성, Enter 대기)
        ├─ "5" → run_production_view()   (1회성, Enter 대기)
        ├─ "6" → run_release_menu()      (while 루프 내부)
        └─ "0" → break
```

---

## 4. 데이터 흐름 요약

| 메뉴 | 읽기 | 쓰기 |
|------|------|------|
| 시료 관리 | SampleRepo | SampleRepo |
| 시료 주문 | SampleRepo, OrderRepo | OrderRepo |
| 주문 승인/거절 | OrderRepo, SampleRepo, ProductionRepo | OrderRepo, SampleRepo, ProductionRepo |
| 모니터링 | SampleRepo, OrderRepo | 없음 |
| 생산라인 조회 | ProductionRepo, OrderRepo, SampleRepo | 없음 |
| 출고 처리 | OrderRepo, SampleRepo | OrderRepo |

---

## 5. 오류 처리 전략

- Controller가 `ValueError`를 발생시키면 `main.py`에서 catch 후 View에 전달.
- View 계층에서는 예외를 직접 발생시키지 않음.
- 잘못된 메뉴 번호는 반복문에서 재입력 유도.

```python
try:
    result = order_ctrl.approve_order(order_id)
except ValueError as e:
    print(f"[오류] {e}")
```

---

## 6. `tick()` 호출 시점

```
메인 루프 최상단에서만 호출.
서브 메뉴 루프 내부에서는 호출하지 않음.
→ 메뉴 복귀 시마다 tick이 실행되어 생산 완료 상태가 반영됨.
```

---

## 7. 구현 체크리스트

- [x] 모든 Repository/Controller/View 인스턴스 생성 확인
- [x] `production_ctrl.tick()` 메인 루프 최상단 호출 확인
- [x] 대시보드 통계 데이터 정확성 확인 (총 재고, PRODUCING 건수)
- [x] 메뉴 번호별 분기 처리 (`"1"` ~ `"6"`, `"0"`)
- [x] 잘못된 입력 시 오류 메시지 출력 확인
- [x] `if __name__ == "__main__": main()` 작성
- [x] REJECTED 주문은 생산라인 대기 건수에 미포함 확인
