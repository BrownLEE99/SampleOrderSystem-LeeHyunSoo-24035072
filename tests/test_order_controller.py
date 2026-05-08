import unittest
from unittest.mock import MagicMock
from datetime import datetime
from models.sample import Sample
from models.order import Order, OrderStatus
from models.production_job import ProductionJob
from controllers.order_controller import OrderController


def _make_order(status="RESERVED", quantity=200, sample_id="S-001"):
    now = datetime.now().isoformat(timespec="seconds")
    return Order(
        order_id="ORD-20260508-0001",
        sample_id=sample_id,
        customer="테스트고객",
        quantity=quantity,
        status=status,
        created_at=now,
        updated_at=now,
    )


def _make_sample(stock=300, yield_rate=0.92, avg_time=0.5):
    return Sample(
        sample_id="S-001",
        name="실리콘 웨이퍼-8인치",
        avg_production_time=avg_time,
        yield_rate=yield_rate,
        stock=stock,
    )


class TestOrderController(unittest.TestCase):

    def setUp(self):
        self.order_repo      = MagicMock()
        self.sample_repo     = MagicMock()
        self.production_repo = MagicMock()
        self.ctrl = OrderController(
            self.order_repo, self.sample_repo, self.production_repo
        )

    def test_create_order_generates_correct_order_id_format(self):
        self.order_repo.find_all.return_value = []
        self.sample_repo.find_by_id.return_value = _make_sample()

        order = self.ctrl.create_order("S-001", "테스트고객", 100)

        today = datetime.now().strftime("%Y%m%d")
        self.assertTrue(order.order_id.startswith(f"ORD-{today}-"))
        self.assertEqual(order.order_id, f"ORD-{today}-0001")

    def test_create_order_status_is_reserved(self):
        self.order_repo.find_all.return_value = []
        self.sample_repo.find_by_id.return_value = _make_sample()

        order = self.ctrl.create_order("S-001", "테스트고객", 100)
        self.assertEqual(order.status, OrderStatus.RESERVED.value)

    def test_create_order_nonexistent_sample_raises_error(self):
        self.sample_repo.find_by_id.return_value = None
        with self.assertRaises(ValueError):
            self.ctrl.create_order("S-999", "고객", 10)

    def test_create_order_zero_quantity_raises_error(self):
        self.sample_repo.find_by_id.return_value = _make_sample()
        with self.assertRaises(ValueError):
            self.ctrl.create_order("S-001", "고객", 0)

    def test_approve_order_with_sufficient_stock_sets_confirmed(self):
        order  = _make_order(quantity=200)
        sample = _make_sample(stock=300)
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample

        result = self.ctrl.approve_order(order.order_id)

        self.assertEqual(result["result"], "CONFIRMED")
        self.assertEqual(order.status, OrderStatus.CONFIRMED.value)

    def test_approve_order_with_sufficient_stock_deducts_inventory(self):
        order  = _make_order(quantity=200)
        sample = _make_sample(stock=300)
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample

        self.ctrl.approve_order(order.order_id)

        self.assertEqual(sample.stock, 100)

    def test_approve_order_with_sufficient_stock_saves_sample_and_order(self):
        order  = _make_order(quantity=200)
        sample = _make_sample(stock=300)
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample

        self.ctrl.approve_order(order.order_id)

        self.sample_repo.save.assert_called_once_with(sample)
        self.order_repo.save.assert_called_once_with(order)

    def test_approve_order_with_insufficient_stock_sets_producing(self):
        order  = _make_order(quantity=200)
        sample = _make_sample(stock=30)
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample
        self.production_repo.find_all.return_value = []
        self.production_repo.find_running.return_value = None

        result = self.ctrl.approve_order(order.order_id)

        self.assertEqual(result["result"], "PRODUCING")
        self.assertEqual(order.status, OrderStatus.PRODUCING.value)

    def test_approve_order_with_insufficient_stock_enqueues_job(self):
        order  = _make_order(quantity=200)
        sample = _make_sample(stock=30)
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample
        self.production_repo.find_all.return_value = []
        self.production_repo.find_running.return_value = None

        result = self.ctrl.approve_order(order.order_id)

        self.production_repo.save.assert_called_once()
        job: ProductionJob = self.production_repo.save.call_args[0][0]
        self.assertEqual(job.shortage, 170)
        self.assertEqual(job.order_id, order.order_id)

    def test_approve_order_with_insufficient_stock_job_status_running_when_queue_empty(self):
        order  = _make_order(quantity=200)
        sample = _make_sample(stock=30)
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample
        self.production_repo.find_all.return_value = []
        self.production_repo.find_running.return_value = None

        result = self.ctrl.approve_order(order.order_id)

        job: ProductionJob = result["job"]
        self.assertEqual(job.status, "RUNNING")
        self.assertIsNotNone(job.started_at)

    def test_approve_order_with_insufficient_stock_job_status_waiting_when_queue_busy(self):
        order       = _make_order(quantity=200)
        sample      = _make_sample(stock=30)
        running_job = MagicMock()
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample
        self.production_repo.find_all.return_value = [running_job]
        self.production_repo.find_running.return_value = running_job

        result = self.ctrl.approve_order(order.order_id)

        job: ProductionJob = result["job"]
        self.assertEqual(job.status, "WAITING")
        self.assertIsNone(job.started_at)

    def test_approve_order_does_not_deduct_stock_when_producing(self):
        order  = _make_order(quantity=200)
        sample = _make_sample(stock=30)
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample
        self.production_repo.find_all.return_value = []
        self.production_repo.find_running.return_value = None

        self.ctrl.approve_order(order.order_id)

        self.sample_repo.save.assert_not_called()

    def test_reject_order_sets_rejected(self):
        order = _make_order()
        self.order_repo.find_by_id.return_value = order

        result = self.ctrl.reject_order(order.order_id)

        self.assertEqual(result.status, OrderStatus.REJECTED.value)
        self.order_repo.save.assert_called_once_with(order)

    def test_reject_order_nonexistent_raises_error(self):
        self.order_repo.find_by_id.return_value = None
        with self.assertRaises(ValueError):
            self.ctrl.reject_order("ORD-99999999-9999")

    def test_reject_order_non_reserved_raises_error(self):
        order = _make_order(status="CONFIRMED")
        self.order_repo.find_by_id.return_value = order
        with self.assertRaises(ValueError):
            self.ctrl.reject_order(order.order_id)

    def test_count_by_status_returns_correct_counts(self):
        now = datetime.now().isoformat(timespec="seconds")
        self.order_repo.find_all.return_value = [
            _make_order(status="RESERVED"),
            _make_order(status="RESERVED"),
            _make_order(status="PRODUCING"),
            _make_order(status="CONFIRMED"),
        ]
        counts = self.ctrl.count_by_status()
        self.assertEqual(counts["RESERVED"], 2)
        self.assertEqual(counts["PRODUCING"], 1)
        self.assertEqual(counts["CONFIRMED"], 1)
        self.assertEqual(counts["RELEASED"], 0)
        self.assertEqual(counts["REJECTED"], 0)

    def test_count_by_status_empty_orders_returns_zeros(self):
        self.order_repo.find_all.return_value = []
        counts = self.ctrl.count_by_status()
        self.assertTrue(all(v == 0 for v in counts.values()))

    def test_get_all_orders_delegates_to_repo(self):
        orders = [_make_order(), _make_order()]
        self.order_repo.find_all.return_value = orders
        result = self.ctrl.get_all_orders()
        self.assertEqual(result, orders)


if __name__ == "__main__":
    unittest.main()
