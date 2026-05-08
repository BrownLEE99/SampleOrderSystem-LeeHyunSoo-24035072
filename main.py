import math
from models.order import OrderStatus

COL_CUSTOMER = 20
COL_ORDER_ID = 22
from views.color import C, SEP, DASH, badge, ok, err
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

        samples    = sample_ctrl.get_all_samples()
        all_orders = order_repo.find_all()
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
            print(f"\n{C.DIM}시스템을 종료합니다.{C.RESET}")
            break
        else:
            print(err("올바른 메뉴 번호를 입력하세요."))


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
        avg_time   = float(raw["avg_production_time_str"])
        yield_rate = float(raw["yield_rate_str"])
        stock      = int(raw["stock_str"])
        sample = sample_ctrl.register_sample(raw["name"], avg_time, yield_rate, stock)
        sample_view.show_register_result(sample)
    except ValueError as e:
        sample_view.show_error(str(e))


def _list_samples(sample_ctrl: SampleController, sample_view: SampleView) -> None:
    samples = sample_ctrl.get_all_samples()
    if not samples:
        print(f"  {C.DIM}등록된 시료가 없습니다.{C.RESET}")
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
        order  = order_ctrl.create_order(raw["sample_id"], raw["customer"], quantity)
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
        print(SEP)
        print(f"  {C.BOLD}{C.CYAN}[ 주문 승인/거절 ]{C.RESET}")
        print(SEP)
        if not reserved:
            print(f"  {C.DIM}처리 대기 중인 주문이 없습니다.{C.RESET}")
            print(SEP)
            input(f"{C.DIM}계속하려면 Enter를 누르세요...{C.RESET}")
            return

        print(f"  {C.DIM}{'번호':<4} {'주문번호':<{COL_ORDER_ID}} {'시료':<8} {'고객명':<{COL_ORDER_ID}} {'수량':>6}{C.RESET}")
        print(DASH)
        for i, o in enumerate(reserved, 1):
            print(
                f"  {C.BYELLOW}{i:<4}{C.RESET}"
                f" {C.BWHITE}{o.order_id:<{COL_ORDER_ID}}{C.RESET}"
                f" {C.BYELLOW}{o.sample_id:<8}{C.RESET}"
                f" {o.customer[:COL_CUSTOMER]:<{COL_ORDER_ID}}"
                f" {C.BYELLOW}{o.quantity:>5} ea{C.RESET}"
            )
        print(SEP)

        sel = input(f"{C.YELLOW}처리할 번호 선택 (0: 돌아가기) > {C.RESET}").strip()
        if sel == "0":
            return
        try:
            idx = int(sel) - 1
            if not (0 <= idx < len(reserved)):
                raise ValueError
        except ValueError:
            print(err("올바른 번호를 입력하세요."))
            continue

        selected_order = reserved[idx]
        print(f"\n  선택된 주문: {C.BWHITE}{selected_order.order_id}{C.RESET}")
        print(f"  {C.BGREEN}[1]{C.RESET}  승인")
        print(f"  {C.BRED}[2]{C.RESET}  거절")
        print(f"  {C.DIM}[0]{C.RESET}  취소")
        action = input(f"{C.YELLOW}선택 > {C.RESET}").strip()

        if action == "1":
            try:
                result = order_ctrl.approve_order(selected_order.order_id)
                _show_approval_result(result)
            except ValueError as e:
                print(err(str(e)))
            return
        elif action == "2":
            try:
                order_ctrl.reject_order(selected_order.order_id)
                print(ok(f"주문 {C.BWHITE}{selected_order.order_id}{C.RESET}이(가) 거절되었습니다."))
            except ValueError as e:
                print(err(str(e)))
            return
        elif action == "0":
            continue
        else:
            print(err("올바른 번호를 입력하세요."))


def _show_approval_result(result: dict) -> None:
    print(SEP)
    if result["result"] == "CONFIRMED":
        order  = result["order"]
        sample = result["sample"]
        print(ok("주문이 승인되었습니다."))
        print(f"  결과      : 재고 충분 → {badge('CONFIRMED')}")
        print(f"  주문번호  : {C.BWHITE}{order.order_id}{C.RESET}")
        print(f"  재고 잔여 : {C.BGREEN}{sample.stock} ea{C.RESET}")
    else:
        order = result["order"]
        job   = result["job"]
        print(ok("주문이 승인되었습니다."))
        print(f"  결과      : 재고 부족 → {badge('PRODUCING')}")
        print(f"  주문번호  : {C.BWHITE}{order.order_id}{C.RESET}")
        print(
            f"  부족분    : {C.BRED}{job.shortage} ea{C.RESET}"
            f"  |  실생산량: {C.BGREEN}{job.actual_production_qty} ea{C.RESET}"
        )
        print(f"  예상시간  : {C.BYELLOW}{job.total_production_time:.1f}분{C.RESET}")
    print(SEP)


# ── 모니터링 ───────────────────────────────────────────────

def run_monitoring(
    sample_ctrl: SampleController,
    order_repo: OrderRepository,
    monitoring_view: MonitoringView,
) -> None:
    all_orders = order_repo.find_all()
    samples    = sample_ctrl.get_all_samples()

    order_counts: dict = {}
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
        confirmed    = release_ctrl.get_confirmed_orders()
        sample_names = {s.sample_id: s.name for s in sample_ctrl.get_all_samples()}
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
