from models.order import Order
from views.color import C, SEP, badge, ok, err


class OrderView:
    def input_order_data(self) -> dict:
        print(SEP)
        print(f"  {C.BOLD}{C.CYAN}[ 시료 주문 ]{C.RESET}")
        print(SEP)
        sample_id    = input(f"  {C.BWHITE}시료 ID{C.RESET} (예: S-001): ").strip()
        customer     = input(f"  {C.BWHITE}고객명{C.RESET}            : ").strip()
        quantity_str = input(f"  {C.BWHITE}주문 수량{C.RESET} (ea)    : ").strip()
        return {
            "sample_id": sample_id,
            "customer": customer,
            "quantity_str": quantity_str,
        }

    def show_order_result(self, order: Order, sample_name: str) -> None:
        print(SEP)
        print(ok("주문이 접수되었습니다."))
        print(f"  주문번호  : {C.BWHITE}{order.order_id}{C.RESET}")
        print(f"  시료      : {C.BYELLOW}{order.sample_id}{C.RESET} / {sample_name}")
        print(f"  고객      : {order.customer}")
        print(f"  수량      : {C.BYELLOW}{order.quantity} ea{C.RESET}")
        print(f"  상태      : {badge(order.status)}")
        print(f"  접수일시  : {C.DIM}{order.created_at}{C.RESET}")
        print(SEP)

    def show_error(self, message: str) -> None:
        print(err(message))
