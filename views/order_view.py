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
