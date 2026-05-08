import unittest
from unittest.mock import MagicMock, patch
from datetime import datetime


# ---------------------------------------------------------------------------
# SampleController
# ---------------------------------------------------------------------------

class TestSampleController(unittest.TestCase):

    def _make_ctrl(self):
        from controllers.sample_controller import SampleController
        repo = MagicMock()
        repo.find_all.return_value = []
        return SampleController(repo), repo

    def test_register_sample_with_valid_inputs_returns_sample(self):
        ctrl, repo = self._make_ctrl()
        sample = ctrl.register_sample("웨이퍼-A", 0.5, 0.92, 100)
        self.assertEqual(sample.name, "웨이퍼-A")
        self.assertEqual(sample.sample_id, "S-001")
        repo.save.assert_called_once_with(sample)

    def test_register_sample_assigns_sequential_id(self):
        from models.sample import Sample
        ctrl, repo = self._make_ctrl()
        existing = Sample("S-001", "기존", 1.0, 0.9, 10)
        repo.find_all.return_value = [existing]
        sample = ctrl.register_sample("신규", 1.0, 0.9, 0)
        self.assertEqual(sample.sample_id, "S-002")

    def test_register_sample_strips_whitespace_from_name(self):
        ctrl, _ = self._make_ctrl()
        sample = ctrl.register_sample("  웨이퍼-A  ", 0.5, 0.92, 100)
        self.assertEqual(sample.name, "웨이퍼-A")

    def test_register_sample_raises_when_name_is_empty(self):
        ctrl, _ = self._make_ctrl()
        with self.assertRaises(ValueError):
            ctrl.register_sample("", 0.5, 0.92, 100)

    def test_register_sample_raises_when_avg_production_time_is_zero(self):
        ctrl, _ = self._make_ctrl()
        with self.assertRaises(ValueError):
            ctrl.register_sample("웨이퍼", 0.0, 0.92, 100)

    def test_register_sample_raises_when_yield_rate_is_zero(self):
        ctrl, _ = self._make_ctrl()
        with self.assertRaises(ValueError):
            ctrl.register_sample("웨이퍼", 0.5, 0.0, 100)

    def test_register_sample_raises_when_yield_rate_exceeds_one(self):
        ctrl, _ = self._make_ctrl()
        with self.assertRaises(ValueError):
            ctrl.register_sample("웨이퍼", 0.5, 1.1, 100)

    def test_register_sample_raises_when_stock_is_negative(self):
        ctrl, _ = self._make_ctrl()
        with self.assertRaises(ValueError):
            ctrl.register_sample("웨이퍼", 0.5, 0.92, -1)

    def test_get_all_samples_delegates_to_repo(self):
        ctrl, repo = self._make_ctrl()
        ctrl.get_all_samples()
        repo.find_all.assert_called()

    def test_get_sample_by_id_delegates_to_repo(self):
        ctrl, repo = self._make_ctrl()
        ctrl.get_sample_by_id("S-001")
        repo.find_by_id.assert_called_with("S-001")

    def test_search_samples_returns_matches_by_name(self):
        from models.sample import Sample
        ctrl, repo = self._make_ctrl()
        repo.find_all.return_value = [
            Sample("S-001", "실리콘 웨이퍼", 0.5, 0.9, 100),
            Sample("S-002", "GaAs 기판", 1.0, 0.8, 50),
        ]
        result = ctrl.search_samples("웨이퍼")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].sample_id, "S-001")

    def test_search_samples_returns_matches_by_id(self):
        from models.sample import Sample
        ctrl, repo = self._make_ctrl()
        repo.find_all.return_value = [
            Sample("S-001", "실리콘 웨이퍼", 0.5, 0.9, 100),
            Sample("S-002", "GaAs 기판", 1.0, 0.8, 50),
        ]
        result = ctrl.search_samples("S-002")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].sample_id, "S-002")


# ---------------------------------------------------------------------------
# OrderController
# ---------------------------------------------------------------------------

class TestOrderController(unittest.TestCase):

    def _make_ctrl(self, stock=500):
        from controllers.order_controller import OrderController
        from models.sample import Sample
        order_repo = MagicMock()
        sample_repo = MagicMock()
        production_repo = MagicMock()
        order_repo.find_all.return_value = []
        sample_repo.find_by_id.return_value = Sample("S-001", "웨이퍼", 0.5, 0.9, stock)
        production_repo.find_all.return_value = []
        production_repo.find_running.return_value = None
        ctrl = OrderController(order_repo, sample_repo, production_repo)
        return ctrl, order_repo, sample_repo, production_repo

    def test_create_order_with_valid_inputs_returns_order(self):
        ctrl, order_repo, _, _ = self._make_ctrl()
        order = ctrl.create_order("S-001", "삼성전자", 100)
        self.assertEqual(order.sample_id, "S-001")
        self.assertEqual(order.customer, "삼성전자")
        self.assertEqual(order.quantity, 100)
        self.assertEqual(order.status, "RESERVED")
        order_repo.save.assert_called_once()

    def test_create_order_raises_when_customer_is_empty(self):
        ctrl, _, _, _ = self._make_ctrl()
        with self.assertRaises(ValueError):
            ctrl.create_order("S-001", "", 100)

    def test_create_order_raises_when_quantity_is_zero(self):
        ctrl, _, _, _ = self._make_ctrl()
        with self.assertRaises(ValueError):
            ctrl.create_order("S-001", "고객", 0)

    def test_create_order_raises_when_sample_not_found(self):
        ctrl, _, sample_repo, _ = self._make_ctrl()
        sample_repo.find_by_id.return_value = None
        with self.assertRaises(ValueError):
            ctrl.create_order("S-999", "고객", 100)

    def test_approve_order_with_sufficient_stock_sets_confirmed(self):
        from models.order import Order
        ctrl, order_repo, sample_repo, _ = self._make_ctrl(stock=500)
        order = Order("ORD-001", "S-001", "고객", 100, "RESERVED",
                      "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        order_repo.find_by_id.return_value = order
        result = ctrl.approve_order("ORD-001")
        self.assertEqual(result["result"], "CONFIRMED")
        self.assertEqual(order.status, "CONFIRMED")
        sample_repo.save.assert_called_once()

    def test_approve_order_with_sufficient_stock_deducts_stock(self):
        from models.order import Order
        ctrl, order_repo, sample_repo, _ = self._make_ctrl(stock=500)
        order = Order("ORD-001", "S-001", "고객", 100, "RESERVED",
                      "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        order_repo.find_by_id.return_value = order
        ctrl.approve_order("ORD-001")
        saved_sample = sample_repo.save.call_args[0][0]
        self.assertEqual(saved_sample.stock, 400)

    def test_approve_order_with_insufficient_stock_sets_producing(self):
        from models.order import Order
        ctrl, order_repo, _, production_repo = self._make_ctrl(stock=50)
        order = Order("ORD-001", "S-001", "고객", 200, "RESERVED",
                      "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        order_repo.find_by_id.return_value = order
        result = ctrl.approve_order("ORD-001")
        self.assertEqual(result["result"], "PRODUCING")
        self.assertEqual(order.status, "PRODUCING")
        production_repo.save.assert_called_once()

    def test_approve_order_with_insufficient_stock_registers_production_job(self):
        import math
        from models.order import Order
        ctrl, order_repo, _, production_repo = self._make_ctrl(stock=50)
        order = Order("ORD-001", "S-001", "고객", 200, "RESERVED",
                      "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        order_repo.find_by_id.return_value = order
        result = ctrl.approve_order("ORD-001")
        job = result["job"]
        self.assertEqual(job.shortage, 150)
        expected_qty = math.ceil(150 / (0.9 * 0.9))
        self.assertEqual(job.actual_production_qty, expected_qty)

    def test_approve_order_with_no_running_job_sets_job_running(self):
        from models.order import Order
        ctrl, order_repo, _, production_repo = self._make_ctrl(stock=0)
        production_repo.find_running.return_value = None
        order = Order("ORD-001", "S-001", "고객", 100, "RESERVED",
                      "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        order_repo.find_by_id.return_value = order
        result = ctrl.approve_order("ORD-001")
        self.assertEqual(result["job"].status, "RUNNING")

    def test_approve_order_with_existing_running_job_sets_job_waiting(self):
        from models.order import Order
        from models.production_job import ProductionJob
        ctrl, order_repo, _, production_repo = self._make_ctrl(stock=0)
        existing_job = ProductionJob("PQ-001", "ORD-000", "S-001",
                                     50, 60, 30.0, "2026-05-08T08:00:00",
                                     "2026-05-08T08:05:00", "RUNNING")
        production_repo.find_running.return_value = existing_job
        order = Order("ORD-001", "S-001", "고객", 100, "RESERVED",
                      "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        order_repo.find_by_id.return_value = order
        result = ctrl.approve_order("ORD-001")
        self.assertEqual(result["job"].status, "WAITING")

    def test_approve_order_raises_when_order_not_found(self):
        ctrl, order_repo, _, _ = self._make_ctrl()
        order_repo.find_by_id.return_value = None
        with self.assertRaises(ValueError):
            ctrl.approve_order("ORD-999")

    def test_approve_order_raises_when_status_is_not_reserved(self):
        from models.order import Order
        ctrl, order_repo, _, _ = self._make_ctrl()
        order = Order("ORD-001", "S-001", "고객", 100, "CONFIRMED",
                      "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        order_repo.find_by_id.return_value = order
        with self.assertRaises(ValueError):
            ctrl.approve_order("ORD-001")

    def test_reject_order_sets_rejected(self):
        from models.order import Order
        ctrl, order_repo, _, _ = self._make_ctrl()
        order = Order("ORD-001", "S-001", "고객", 100, "RESERVED",
                      "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        order_repo.find_by_id.return_value = order
        result = ctrl.reject_order("ORD-001")
        self.assertEqual(result.status, "REJECTED")
        order_repo.save.assert_called_once()

    def test_reject_order_raises_when_order_not_found(self):
        ctrl, order_repo, _, _ = self._make_ctrl()
        order_repo.find_by_id.return_value = None
        with self.assertRaises(ValueError):
            ctrl.reject_order("ORD-999")

    def test_reject_order_raises_when_status_is_not_reserved(self):
        from models.order import Order
        ctrl, order_repo, _, _ = self._make_ctrl()
        order = Order("ORD-001", "S-001", "고객", 100, "PRODUCING",
                      "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        order_repo.find_by_id.return_value = order
        with self.assertRaises(ValueError):
            ctrl.reject_order("ORD-001")


# ---------------------------------------------------------------------------
# ProductionController
# ---------------------------------------------------------------------------

class TestProductionController(unittest.TestCase):

    def _make_ctrl(self):
        from controllers.production_controller import ProductionController
        production_repo = MagicMock()
        order_repo = MagicMock()
        sample_repo = MagicMock()
        production_repo.find_running.return_value = None
        production_repo.find_waiting.return_value = []
        return ProductionController(production_repo, order_repo, sample_repo), \
               production_repo, order_repo, sample_repo

    def test_tick_returns_empty_list_when_no_running_job(self):
        ctrl, _, _, _ = self._make_ctrl()
        result = ctrl.tick()
        self.assertEqual(result, [])

    def test_tick_does_not_complete_job_when_not_enough_time_elapsed(self):
        from models.production_job import ProductionJob
        ctrl, production_repo, order_repo, _ = self._make_ctrl()
        now_str = datetime.now().isoformat(timespec="seconds")
        job = ProductionJob("PQ-001", "ORD-001", "S-001",
                            100, 120, 9999.0,   # 매우 긴 생산시간
                            now_str, now_str, "RUNNING")
        production_repo.find_running.return_value = job
        result = ctrl.tick()
        self.assertEqual(result, [])
        order_repo.save.assert_not_called()

    def test_tick_completes_job_and_sets_order_confirmed_when_elapsed(self):
        from models.production_job import ProductionJob
        from models.order import Order
        ctrl, production_repo, order_repo, sample_repo = self._make_ctrl()
        old_time = "2000-01-01T00:00:00"  # 충분히 오래된 시작 시각
        job = ProductionJob("PQ-001", "ORD-001", "S-001",
                            100, 120, 0.001,    # 극소 생산시간(이미 완료)
                            old_time, old_time, "RUNNING")
        order = Order("ORD-001", "S-001", "고객", 100, "PRODUCING",
                      old_time, old_time)
        production_repo.find_running.return_value = job
        order_repo.find_by_id.return_value = order
        sample_repo.find_by_id.return_value = MagicMock()
        result = ctrl.tick()
        self.assertIn("ORD-001", result)
        self.assertEqual(order.status, "CONFIRMED")
        order_repo.save.assert_called()

    def test_tick_starts_next_waiting_job_after_completion(self):
        from models.production_job import ProductionJob
        from models.order import Order
        ctrl, production_repo, order_repo, sample_repo = self._make_ctrl()
        old_time = "2000-01-01T00:00:00"
        running_job = ProductionJob("PQ-001", "ORD-001", "S-001",
                                    100, 120, 0.001,
                                    old_time, old_time, "RUNNING")
        waiting_job = ProductionJob("PQ-002", "ORD-002", "S-001",
                                    50, 60, 30.0,
                                    old_time, None, "WAITING")
        order = Order("ORD-001", "S-001", "고객", 100, "PRODUCING",
                      old_time, old_time)
        production_repo.find_running.return_value = running_job
        production_repo.find_waiting.return_value = [waiting_job]
        order_repo.find_by_id.return_value = order
        sample_repo.find_by_id.return_value = MagicMock()
        ctrl.tick()
        self.assertEqual(waiting_job.status, "RUNNING")
        self.assertIsNotNone(waiting_job.started_at)

    def test_tick_starts_waiting_job_when_no_running_exists(self):
        from models.production_job import ProductionJob
        ctrl, production_repo, _, _ = self._make_ctrl()
        waiting_job = ProductionJob("PQ-001", "ORD-001", "S-001",
                                    100, 120, 60.0,
                                    "2026-05-08T09:00:00", None, "WAITING")
        production_repo.find_running.return_value = None
        production_repo.find_waiting.return_value = [waiting_job]
        ctrl.tick()
        self.assertEqual(waiting_job.status, "RUNNING")
        self.assertIsNotNone(waiting_job.started_at)


# ---------------------------------------------------------------------------
# ReleaseController
# ---------------------------------------------------------------------------

class TestReleaseController(unittest.TestCase):

    def _make_ctrl(self):
        from controllers.release_controller import ReleaseController
        order_repo = MagicMock()
        return ReleaseController(order_repo), order_repo

    def test_get_confirmed_orders_delegates_to_repo(self):
        ctrl, order_repo = self._make_ctrl()
        order_repo.find_by_status.return_value = []
        ctrl.get_confirmed_orders()
        order_repo.find_by_status.assert_called_with("CONFIRMED")

    def test_release_order_sets_released(self):
        from models.order import Order
        ctrl, order_repo = self._make_ctrl()
        order = Order("ORD-001", "S-001", "고객", 100, "CONFIRMED",
                      "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        order_repo.find_by_id.return_value = order
        result = ctrl.release_order("ORD-001")
        self.assertEqual(result.status, "RELEASED")
        order_repo.save.assert_called_once()

    def test_release_order_raises_when_order_not_found(self):
        ctrl, order_repo = self._make_ctrl()
        order_repo.find_by_id.return_value = None
        with self.assertRaises(ValueError):
            ctrl.release_order("ORD-999")

    def test_release_order_raises_when_status_is_not_confirmed(self):
        from models.order import Order
        ctrl, order_repo = self._make_ctrl()
        order = Order("ORD-001", "S-001", "고객", 100, "PRODUCING",
                      "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        order_repo.find_by_id.return_value = order
        with self.assertRaises(ValueError):
            ctrl.release_order("ORD-001")


if __name__ == "__main__":
    unittest.main()
