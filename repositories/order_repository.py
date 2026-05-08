from dataclasses import asdict
from models.order import Order
from repositories.base_repository import BaseRepository


class OrderRepository(BaseRepository):
    def __init__(self) -> None:
        super().__init__("data/orders.json")

    def find_all(self) -> list[Order]:
        return [Order(**d) for d in self._load()]

    def find_by_id(self, order_id: str) -> Order | None:
        for d in self._load():
            if d["order_id"] == order_id:
                return Order(**d)
        return None

    def find_by_status(self, status: str) -> list[Order]:
        return [Order(**d) for d in self._load() if d["status"] == status]

    def save(self, order: Order) -> None:
        data = self._load()
        for i, d in enumerate(data):
            if d["order_id"] == order.order_id:
                data[i] = asdict(order)
                self._save(data)
                return
        data.append(asdict(order))
        self._save(data)
