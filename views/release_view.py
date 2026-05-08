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
