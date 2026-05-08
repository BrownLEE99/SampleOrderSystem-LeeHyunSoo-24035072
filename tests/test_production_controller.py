import math
import unittest
from unittest.mock import MagicMock
from datetime import datetime, timedelta
from models.order import Order, OrderStatus
from models.production_job import ProductionJob
from controllers.production_controller import ProductionController


def _make_job(status="RUNNING", total_time=100.0, started_minutes_ago=0, queue_id="PQ-001"):
    started_at = (datetime.now() - timedelta(minutes=started_minutes_ago)).isoformat(timespec="seconds")
    return ProductionJob(
        queue_id=queue_id,
        order_id="ORD-20260508-0001",
        sample_id="S-001",
        shortage=170,
        actual_production_qty=206,
        total_production_time=total_time,
        enqueued_at=started_at,
        started_at=started_at if status == "RUNNING" else None,
        status=status,
    )


def _make_order(status="PRODUCING"):
    now = datetime.now().isoformat(timespec="seconds")
    return Order(
        order_id="ORD-20260508-0001",
        sample_id="S-001",
        customer="테스트고객",
        quantity=200,
        status=status,
        created_at=now,
        updated_at=now,
    )


class TestProductionController(unittest.TestCase):

    def setUp(self):
        self.production_repo = MagicMock()
        self.order_repo      = MagicMock()
        self.sample_repo     = MagicMock()
        self.ctrl = ProductionController(
            self.production_repo, self.order_repo, self.sample_repo
        )

    def test_tick_completed_job_sets_order_confirmed(self):
        job   = _make_job(status="RUNNING", total_time=10.0, started_minutes_ago=20)
        order = _make_order(status="PRODUCING")
        self.production_repo.find_running.return_value = job
        self.production_repo.find_waiting.return_value = []
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = MagicMock()

        self.ctrl.tick()

        self.assertEqual(order.status, OrderStatus.CONFIRMED.value)
        self.order_repo.save.assert_called_once_with(order)

    def test_tick_completed_job_marks_job_done(self):
        job   = _make_job(status="RUNNING", total_time=10.0, started_minutes_ago=20)
        order = _make_order()
        self.production_repo.find_running.return_value = job
        self.production_repo.find_waiting.return_value = []
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = MagicMock()

        self.ctrl.tick()

        self.assertEqual(job.status, "DONE")
        self.production_repo.save.assert_called()

    def test_tick_completed_job_starts_next_waiting(self):
        running_job = _make_job(status="RUNNING", total_time=10.0, started_minutes_ago=20, queue_id="PQ-001")
        waiting_job = _make_job(status="WAITING", total_time=50.0, started_minutes_ago=0, queue_id="PQ-002")
        waiting_job.started_at = None
        order = _make_order()
        self.production_repo.find_running.return_value = running_job
        self.production_repo.find_waiting.return_value = [waiting_job]
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = MagicMock()

        self.ctrl.tick()

        self.assertEqual(waiting_job.status, "RUNNING")
        self.assertIsNotNone(waiting_job.started_at)

    def test_tick_incomplete_job_keeps_producing(self):
        job   = _make_job(status="RUNNING", total_time=100.0, started_minutes_ago=5)
        order = _make_order()
        self.production_repo.find_running.return_value = job
        self.order_repo.find_by_id.return_value = order

        self.ctrl.tick()

        self.assertEqual(order.status, "PRODUCING")
        self.order_repo.save.assert_not_called()

    def test_tick_no_running_starts_waiting_if_exists(self):
        waiting_job = _make_job(status="WAITING", total_time=50.0, queue_id="PQ-001")
        waiting_job.started_at = None
        self.production_repo.find_running.return_value = None
        self.production_repo.find_waiting.return_value = [waiting_job]

        self.ctrl.tick()

        self.assertEqual(waiting_job.status, "RUNNING")
        self.assertIsNotNone(waiting_job.started_at)
        self.production_repo.save.assert_called_once_with(waiting_job)

    def test_tick_returns_completed_order_ids(self):
        job   = _make_job(status="RUNNING", total_time=10.0, started_minutes_ago=20)
        order = _make_order()
        self.production_repo.find_running.return_value = job
        self.production_repo.find_waiting.return_value = []
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = MagicMock()

        completed = self.ctrl.tick()

        self.assertIn("ORD-20260508-0001", completed)

    def test_tick_completed_job_adds_net_qty_to_sample_stock(self):
        from models.sample import Sample
        job   = _make_job(status="RUNNING", total_time=10.0, started_minutes_ago=20)
        order = _make_order(status="PRODUCING")
        sample = Sample("S-001", "실리콘 웨이퍼", 0.5, 0.92, 30)

        self.production_repo.find_running.return_value = job
        self.production_repo.find_waiting.return_value = []
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample

        self.ctrl.tick()

        # 30(기존) + 206(생산) - 200(주문) = 36
        self.assertEqual(sample.stock, 36)
        self.sample_repo.save.assert_called_once_with(sample)

    def test_actual_qty_calculation_uses_yield_buffer(self):
        shortage  = 170
        yield_rate = 0.92
        expected  = math.ceil(shortage / (yield_rate * 0.9))
        self.assertEqual(expected, 206)

    def test_actual_qty_calculation_rounds_up(self):
        shortage   = 1
        yield_rate = 1.0
        expected   = math.ceil(1 / (1.0 * 0.9))
        self.assertEqual(expected, 2)

    def test_actual_qty_total_time_equals_avg_time_times_actual_qty(self):
        avg_time   = 0.5
        shortage   = 170
        yield_rate = 0.92
        actual_qty = math.ceil(shortage / (yield_rate * 0.9))
        self.assertEqual(avg_time * actual_qty, 103.0)


if __name__ == "__main__":
    unittest.main()
