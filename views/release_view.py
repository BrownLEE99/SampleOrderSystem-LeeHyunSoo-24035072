from models.order import Order
from views.color import C, SEP, DASH, badge, ok, err


class ReleaseView:
    def show_confirmed_orders(self, orders: list[Order], sample_names: dict[str, str]) -> None:
        print(SEP)
        print(f"  {C.BOLD}{C.CYAN}[ 출고 처리 ]{C.RESET}")
        print(SEP)
        if not orders:
            print(f"  {C.DIM}출고 대기 중인 주문이 없습니다.{C.RESET}")
            print(SEP)
            return
        print(
            f"  {C.DIM}{'번호':<4} {'주문번호':<22} {'시료':<24} {'수량':>7}   상태{C.RESET}"
        )
        print(DASH)
        for i, o in enumerate(orders, 1):
            name = sample_names.get(o.sample_id, o.sample_id)
            print(
                f"  {C.BYELLOW}{i:<4}{C.RESET}"
                f" {C.BWHITE}{o.order_id:<22}{C.RESET}"
                f" {C.BYELLOW}{o.sample_id}{C.RESET} / {name:<16}"
                f" {C.BYELLOW}{o.quantity:>5} ea{C.RESET}"
                f"  {badge(o.status)}"
            )
        print(SEP)

    def input_order_selection(self, orders: list[Order]) -> str:
        if not orders:
            return "0"
        return input(f"{C.YELLOW}출고할 번호 선택 (0: 돌아가기) > {C.RESET}").strip()

    def show_release_result(self, order: Order) -> None:
        print(SEP)
        print(ok("출고 처리가 완료되었습니다."))
        print(f"  주문번호  : {C.BWHITE}{order.order_id}{C.RESET}")
        print(f"  상태      : {badge(order.status)}")
        print(f"  처리일시  : {C.DIM}{order.updated_at}{C.RESET}")
        print(SEP)

    def show_error(self, message: str) -> None:
        print(err(message))
