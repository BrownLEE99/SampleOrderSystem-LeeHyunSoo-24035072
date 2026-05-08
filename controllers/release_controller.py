from datetime import datetime
from models.order import Order, OrderStatus
from repositories.order_repository import OrderRepository


class ReleaseController:
    def __init__(self, order_repo: OrderRepository) -> None:
        self._order_repo = order_repo

    def get_confirmed_orders(self) -> list[Order]:
        return self._order_repo.find_by_status(OrderStatus.CONFIRMED.value)

    def release_order(self, order_id: str) -> Order:
        order = self._order_repo.find_by_id(order_id)
        if order is None:
            raise ValueError(f"존재하지 않는 주문번호입니다: {order_id}")
        if order.status != OrderStatus.CONFIRMED.value:
            raise ValueError(f"CONFIRMED 상태인 주문만 출고 처리할 수 있습니다. 현재 상태: {order.status}")

        order.status = OrderStatus.RELEASED.value
        order.updated_at = datetime.now().isoformat(timespec="seconds")
        self._order_repo.save(order)
        return order
