import math
from datetime import datetime
from models.order import Order, OrderStatus

PRODUCTION_EFFICIENCY_FACTOR: float = 0.9
from models.production_job import ProductionJob, ProductionJobStatus
from repositories.order_repository import OrderRepository
from repositories.sample_repository import SampleRepository
from repositories.production_repository import ProductionRepository


class OrderController:
    def __init__(
        self,
        order_repo: OrderRepository,
        sample_repo: SampleRepository,
        production_repo: ProductionRepository,
    ) -> None:
        self._order_repo = order_repo
        self._sample_repo = sample_repo
        self._production_repo = production_repo

    def create_order(self, sample_id: str, customer: str, quantity: int) -> Order:
        if not customer.strip():
            raise ValueError("고객명을 입력하세요.")
        if quantity < 1:
            raise ValueError("주문 수량은 1 이상이어야 합니다.")
        if self._sample_repo.find_by_id(sample_id) is None:
            raise ValueError(f"존재하지 않는 시료 ID입니다: {sample_id}")

        all_orders = self._order_repo.find_all()
        date_str = datetime.now().strftime("%Y%m%d")
        sequence = str(len(all_orders) + 1).zfill(4)
        order_id = f"ORD-{date_str}-{sequence}"
        now = datetime.now().isoformat(timespec="seconds")

        order = Order(
            order_id=order_id,
            sample_id=sample_id,
            customer=customer.strip(),
            quantity=quantity,
            status=OrderStatus.RESERVED.value,
            created_at=now,
            updated_at=now,
        )
        self._order_repo.save(order)
        return order

    def get_reserved_orders(self) -> list[Order]:
        return self._order_repo.find_by_status(OrderStatus.RESERVED.value)

    def approve_order(self, order_id: str) -> dict:
        order = self._order_repo.find_by_id(order_id)
        if order is None:
            raise ValueError(f"존재하지 않는 주문번호입니다: {order_id}")
        if order.status != OrderStatus.RESERVED.value:
            raise ValueError(f"RESERVED 상태인 주문만 승인할 수 있습니다. 현재 상태: {order.status}")

        sample = self._sample_repo.find_by_id(order.sample_id)
        now = datetime.now().isoformat(timespec="seconds")

        if sample.stock >= order.quantity:
            sample.stock -= order.quantity
            order.status = OrderStatus.CONFIRMED.value
            order.updated_at = now
            self._sample_repo.save(sample)
            self._order_repo.save(order)
            return {"result": "CONFIRMED", "order": order, "sample": sample}

        shortage = order.quantity - sample.stock
        actual_qty = math.ceil(shortage / (sample.yield_rate * PRODUCTION_EFFICIENCY_FACTOR))
        total_time = sample.avg_production_time * actual_qty

        all_jobs = self._production_repo.find_all()
        date_str = datetime.now().strftime("%Y%m%d")
        queue_id = f"PQ-{date_str}-{str(len(all_jobs) + 1).zfill(4)}"

        running = self._production_repo.find_running()
        job_status = ProductionJobStatus.WAITING if running is not None else ProductionJobStatus.RUNNING
        started_at = now if job_status == ProductionJobStatus.RUNNING else None

        job = ProductionJob(
            queue_id=queue_id,
            order_id=order_id,
            sample_id=order.sample_id,
            shortage=shortage,
            actual_production_qty=actual_qty,
            total_production_time=total_time,
            enqueued_at=now,
            started_at=started_at,
            status=job_status,
        )
        order.status = OrderStatus.PRODUCING.value
        order.updated_at = now
        self._production_repo.save(job)
        self._order_repo.save(order)
        return {"result": "PRODUCING", "order": order, "job": job, "sample": sample}

    def reject_order(self, order_id: str) -> Order:
        order = self._order_repo.find_by_id(order_id)
        if order is None:
            raise ValueError(f"존재하지 않는 주문번호입니다: {order_id}")
        if order.status != OrderStatus.RESERVED.value:
            raise ValueError(f"RESERVED 상태인 주문만 거절할 수 있습니다. 현재 상태: {order.status}")

        order.status = OrderStatus.REJECTED.value
        order.updated_at = datetime.now().isoformat(timespec="seconds")
        self._order_repo.save(order)
        return order
