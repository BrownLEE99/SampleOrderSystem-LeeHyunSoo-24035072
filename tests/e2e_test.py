"""
E2E 테스트 — 실제 컨트롤러/레포지터리 스택을 임시 파일로 구동.
data/ 실데이터를 건드리지 않음.
"""
import json
import os
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from repositories.sample_repository import SampleRepository
from repositories.order_repository import OrderRepository
from repositories.production_repository import ProductionRepository
from controllers.sample_controller import SampleController
from controllers.order_controller import OrderController
from controllers.production_controller import ProductionController
from controllers.release_controller import ReleaseController
from models.order import OrderStatus
from models.production_job import ProductionJobStatus


# ── 헬퍼: 임시 파일 경로를 주입한 레포지터리 생성 ────────────────────────

def _make_repos(tmpdir: str):
    sample_repo = SampleRepository.__new__(SampleRepository)
    order_repo  = OrderRepository.__new__(OrderRepository)
    prod_repo   = ProductionRepository.__new__(ProductionRepository)

    for repo, filename in [
        (sample_repo, "samples.json"),
        (order_repo,  "orders.json"),
        (prod_repo,   "production_queue.json"),
    ]:
        path = os.path.join(tmpdir, filename)
        repo._filepath = path
        repo._ensure_file()

    return sample_repo, order_repo, prod_repo


def _make_controllers(tmpdir: str):
    sample_repo, order_repo, prod_repo = _make_repos(tmpdir)
    sample_ctrl  = SampleController(sample_repo)
    order_ctrl   = OrderController(order_repo, sample_repo, prod_repo)
    prod_ctrl    = ProductionController(prod_repo, order_repo, sample_repo)
    release_ctrl = ReleaseController(order_repo)
    return sample_ctrl, order_ctrl, prod_ctrl, release_ctrl


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO 1: 시료 등록 및 조회
# ─────────────────────────────────────────────────────────────────────────────

class TestSampleScenario(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.sample_ctrl, *_ = _make_controllers(self.tmpdir)

    def test_register_sample_creates_sample_with_correct_id(self):
        s = self.sample_ctrl.register_sample("Alpha", 1.0, 0.9, 100)
        self.assertEqual(s.sample_id, "S-001")
        self.assertEqual(s.name, "Alpha")

    def test_register_multiple_samples_increments_id(self):
        self.sample_ctrl.register_sample("Alpha", 1.0, 0.9, 100)
        s2 = self.sample_ctrl.register_sample("Beta", 2.0, 0.8, 50)
        self.assertEqual(s2.sample_id, "S-002")

    def test_register_sample_invalid_yield_rate_raises(self):
        with self.assertRaises(ValueError):
            self.sample_ctrl.register_sample("Bad", 1.0, 0.0, 10)

    def test_register_sample_negative_stock_raises(self):
        with self.assertRaises(ValueError):
            self.sample_ctrl.register_sample("Bad", 1.0, 0.9, -1)

    def test_register_sample_zero_production_time_raises(self):
        with self.assertRaises(ValueError):
            self.sample_ctrl.register_sample("Bad", 0.0, 0.9, 10)

    def test_get_all_samples_returns_all(self):
        self.sample_ctrl.register_sample("Alpha", 1.0, 0.9, 100)
        self.sample_ctrl.register_sample("Beta", 2.0, 0.8, 50)
        self.assertEqual(len(self.sample_ctrl.get_all_samples()), 2)

    def test_search_samples_by_name(self):
        self.sample_ctrl.register_sample("AlphaX", 1.0, 0.9, 100)
        self.sample_ctrl.register_sample("BetaY",  2.0, 0.8, 50)
        results = self.sample_ctrl.search_samples("alpha")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].name, "AlphaX")

    def test_search_samples_by_id(self):
        self.sample_ctrl.register_sample("Alpha", 1.0, 0.9, 100)
        results = self.sample_ctrl.search_samples("S-001")
        self.assertEqual(len(results), 1)


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO 2: 주문 생성
# ─────────────────────────────────────────────────────────────────────────────

class TestOrderCreationScenario(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.sample_ctrl, self.order_ctrl, *_ = _make_controllers(self.tmpdir)
        self.sample = self.sample_ctrl.register_sample("Alpha", 1.0, 0.9, 100)

    def test_create_order_returns_reserved_status(self):
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 10)
        self.assertEqual(order.status, OrderStatus.RESERVED.value)
        self.assertTrue(order.order_id.startswith("ORD-"))

    def test_create_order_invalid_sample_id_raises(self):
        with self.assertRaises(ValueError):
            self.order_ctrl.create_order("S-999", "CustA", 10)

    def test_create_order_zero_quantity_raises(self):
        with self.assertRaises(ValueError):
            self.order_ctrl.create_order(self.sample.sample_id, "CustA", 0)

    def test_create_order_empty_customer_raises(self):
        with self.assertRaises(ValueError):
            self.order_ctrl.create_order(self.sample.sample_id, "   ", 5)

    def test_order_id_sequence_increments(self):
        o1 = self.order_ctrl.create_order(self.sample.sample_id, "A", 1)
        o2 = self.order_ctrl.create_order(self.sample.sample_id, "B", 1)
        seq1 = int(o1.order_id.split("-")[-1])
        seq2 = int(o2.order_id.split("-")[-1])
        self.assertEqual(seq2, seq1 + 1)


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO 3: 주문 승인 — 재고 충분 → CONFIRMED
# ─────────────────────────────────────────────────────────────────────────────

class TestApproveWithSufficientStock(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.sample_ctrl, self.order_ctrl, *_ = _make_controllers(self.tmpdir)
        self.sample = self.sample_ctrl.register_sample("Alpha", 1.0, 0.9, 100)

    def test_approve_order_sufficient_stock_sets_confirmed(self):
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 30)
        result = self.order_ctrl.approve_order(order.order_id)
        self.assertEqual(result["result"], "CONFIRMED")
        self.assertEqual(result["order"].status, OrderStatus.CONFIRMED.value)

    def test_approve_order_deducts_stock(self):
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 30)
        result = self.order_ctrl.approve_order(order.order_id)
        self.assertEqual(result["sample"].stock, 70)

    def test_approve_already_confirmed_order_raises(self):
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 10)
        self.order_ctrl.approve_order(order.order_id)
        with self.assertRaises(ValueError):
            self.order_ctrl.approve_order(order.order_id)

    def test_approve_nonexistent_order_raises(self):
        with self.assertRaises(ValueError):
            self.order_ctrl.approve_order("ORD-99999999-0000")


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO 4: 주문 승인 — 재고 부족 → PRODUCING + 생산 큐 등록
# ─────────────────────────────────────────────────────────────────────────────

class TestApproveWithInsufficientStock(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.sample_ctrl, self.order_ctrl, self.prod_ctrl, _ = _make_controllers(self.tmpdir)
        # stock=5, 주문량=20 → 부족
        self.sample = self.sample_ctrl.register_sample("Alpha", 0.01, 0.9, 5)

    def test_approve_order_insufficient_stock_sets_producing(self):
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 20)
        result = self.order_ctrl.approve_order(order.order_id)
        self.assertEqual(result["result"], "PRODUCING")
        self.assertEqual(result["order"].status, OrderStatus.PRODUCING.value)

    def test_approve_order_creates_production_job(self):
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 20)
        result = self.order_ctrl.approve_order(order.order_id)
        job = result["job"]
        self.assertIsNotNone(job)
        self.assertEqual(job.order_id, order.order_id)
        self.assertEqual(job.shortage, 15)  # 20 - 5

    def test_approve_order_production_job_status_is_running_when_queue_empty(self):
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 20)
        result = self.order_ctrl.approve_order(order.order_id)
        self.assertEqual(result["job"].status, ProductionJobStatus.RUNNING)

    def test_approve_second_order_when_first_running_creates_waiting_job(self):
        o1 = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 20)
        o2 = self.order_ctrl.create_order(self.sample.sample_id, "CustB", 20)
        self.order_ctrl.approve_order(o1.order_id)
        result2 = self.order_ctrl.approve_order(o2.order_id)
        self.assertEqual(result2["job"].status, ProductionJobStatus.WAITING)

    def test_actual_production_qty_formula(self):
        import math
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 20)
        result = self.order_ctrl.approve_order(order.order_id)
        job = result["job"]
        expected_actual = math.ceil(15 / (0.9 * 0.9))
        self.assertEqual(job.actual_production_qty, expected_actual)


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO 5: 주문 거절 → REJECTED
# ─────────────────────────────────────────────────────────────────────────────

class TestRejectOrder(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.sample_ctrl, self.order_ctrl, *_ = _make_controllers(self.tmpdir)
        self.sample = self.sample_ctrl.register_sample("Alpha", 1.0, 0.9, 100)

    def test_reject_reserved_order_sets_rejected(self):
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 10)
        rejected = self.order_ctrl.reject_order(order.order_id)
        self.assertEqual(rejected.status, OrderStatus.REJECTED.value)

    def test_reject_confirmed_order_raises(self):
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 10)
        self.order_ctrl.approve_order(order.order_id)
        with self.assertRaises(ValueError):
            self.order_ctrl.reject_order(order.order_id)

    def test_reject_nonexistent_order_raises(self):
        with self.assertRaises(ValueError):
            self.order_ctrl.reject_order("ORD-00000000-0000")


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO 6: 생산 완료 감지 → CONFIRMED 전환 (tick)
# ─────────────────────────────────────────────────────────────────────────────

class TestProductionTick(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.sample_ctrl, self.order_ctrl, self.prod_ctrl, _ = _make_controllers(self.tmpdir)
        # avg_production_time 매우 짧게 (0.001분 = 0.06초)
        self.sample = self.sample_ctrl.register_sample("Alpha", 0.001, 0.9, 0)

    def _backdate_running_job(self, minutes: float) -> None:
        """실행중인 job의 started_at을 과거로 조정해 생산 완료 상태를 만든다."""
        sample_repo, order_repo, prod_repo = _make_repos(self.tmpdir)
        job = prod_repo.find_running()
        if job:
            past = datetime.now() - timedelta(minutes=minutes)
            job.started_at = past.isoformat(timespec="seconds")
            prod_repo.save(job)

    def test_tick_completes_job_and_sets_order_confirmed(self):
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 10)
        self.order_ctrl.approve_order(order.order_id)

        # 생산 시간이 지난 것처럼 backdating
        _, order_repo, prod_repo = _make_repos(self.tmpdir)
        job = prod_repo.find_running()
        job.started_at = (datetime.now() - timedelta(minutes=100)).isoformat(timespec="seconds")
        prod_repo.save(job)

        completed = self.prod_ctrl.tick()
        self.assertIn(order.order_id, completed)

        _, order_repo2, _ = _make_repos(self.tmpdir)
        updated_order = order_repo2.find_by_id(order.order_id)
        self.assertEqual(updated_order.status, OrderStatus.CONFIRMED.value)

    def test_tick_starts_next_waiting_job_after_completion(self):
        import math
        o1 = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 10)
        o2 = self.order_ctrl.create_order(self.sample.sample_id, "CustB", 10)
        self.order_ctrl.approve_order(o1.order_id)
        self.order_ctrl.approve_order(o2.order_id)

        # o1 job을 완료 상태로 backdating
        _, _, prod_repo = _make_repos(self.tmpdir)
        running = prod_repo.find_running()
        running.started_at = (datetime.now() - timedelta(minutes=100)).isoformat(timespec="seconds")
        prod_repo.save(running)

        self.prod_ctrl.tick()

        # o2 job이 RUNNING이 되어야 함
        _, _, prod_repo2 = _make_repos(self.tmpdir)
        new_running = prod_repo2.find_running()
        self.assertIsNotNone(new_running)
        self.assertEqual(new_running.order_id, o2.order_id)

    def test_tick_no_running_job_does_nothing(self):
        completed = self.prod_ctrl.tick()
        self.assertEqual(completed, [])

    def test_tick_stock_updated_after_production(self):
        import math
        # stock=0, quantity=10, yield=0.9 → actual = ceil(10/(0.9*0.9)) = 14
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 10)
        self.order_ctrl.approve_order(order.order_id)

        _, _, prod_repo = _make_repos(self.tmpdir)
        job = prod_repo.find_running()
        job.started_at = (datetime.now() - timedelta(minutes=100)).isoformat(timespec="seconds")
        prod_repo.save(job)

        self.prod_ctrl.tick()

        sample_repo, _, _ = _make_repos(self.tmpdir)
        updated_sample = sample_repo.find_by_id(self.sample.sample_id)
        # 잉여: actual_qty - order.quantity
        expected_actual = math.ceil(10 / (0.9 * 0.9))
        self.assertEqual(updated_sample.stock, expected_actual - 10)


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO 7: 출고 처리 CONFIRMED → RELEASED
# ─────────────────────────────────────────────────────────────────────────────

class TestReleaseScenario(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.sample_ctrl, self.order_ctrl, _, self.release_ctrl = _make_controllers(self.tmpdir)
        self.sample = self.sample_ctrl.register_sample("Alpha", 1.0, 0.9, 100)

    def _confirm_order(self, qty: int) -> str:
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", qty)
        self.order_ctrl.approve_order(order.order_id)
        return order.order_id

    def test_release_confirmed_order_sets_released(self):
        order_id = self._confirm_order(10)
        released = self.release_ctrl.release_order(order_id)
        self.assertEqual(released.status, OrderStatus.RELEASED.value)

    def test_release_reserved_order_raises(self):
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 5)
        with self.assertRaises(ValueError):
            self.release_ctrl.release_order(order.order_id)

    def test_release_nonexistent_order_raises(self):
        with self.assertRaises(ValueError):
            self.release_ctrl.release_order("ORD-00000000-9999")

    def test_get_confirmed_orders_returns_only_confirmed(self):
        oid1 = self._confirm_order(5)
        oid2 = self._confirm_order(3)
        self.release_ctrl.release_order(oid1)

        confirmed = self.release_ctrl.get_confirmed_orders()
        ids = [o.order_id for o in confirmed]
        self.assertNotIn(oid1, ids)
        self.assertIn(oid2, ids)


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO 8: 전체 워크플로 통합 시나리오
# ─────────────────────────────────────────────────────────────────────────────

class TestFullWorkflow(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.sample_ctrl, self.order_ctrl, self.prod_ctrl, self.release_ctrl = _make_controllers(self.tmpdir)

    def test_full_flow_stock_path(self):
        """시료 등록 → 주문 → 승인(재고 충분) → 출고"""
        # 1. 시료 등록
        sample = self.sample_ctrl.register_sample("Widget", 2.0, 0.85, 200)
        self.assertEqual(len(self.sample_ctrl.get_all_samples()), 1)

        # 2. 주문 생성
        order = self.order_ctrl.create_order(sample.sample_id, "ACME Corp", 50)
        self.assertEqual(order.status, OrderStatus.RESERVED.value)

        # 3. 예약 주문 확인
        reserved = self.order_ctrl.get_reserved_orders()
        self.assertEqual(len(reserved), 1)

        # 4. 승인 (재고 200 >= 수량 50)
        result = self.order_ctrl.approve_order(order.order_id)
        self.assertEqual(result["result"], "CONFIRMED")
        self.assertEqual(result["sample"].stock, 150)

        # 5. 출고
        released = self.release_ctrl.release_order(order.order_id)
        self.assertEqual(released.status, OrderStatus.RELEASED.value)

        # 6. 최종 상태 확인
        counts = self.order_ctrl.count_by_status()
        self.assertEqual(counts[OrderStatus.RELEASED.value], 1)
        self.assertEqual(counts[OrderStatus.CONFIRMED.value], 0)

    def test_full_flow_production_path(self):
        """시료 등록 → 주문 → 승인(재고 부족) → 생산 완료 → 출고"""
        # 1. 시료 등록 (재고 0)
        sample = self.sample_ctrl.register_sample("Chip", 0.001, 0.9, 0)

        # 2. 주문 생성 (수량 10)
        order = self.order_ctrl.create_order(sample.sample_id, "TechCo", 10)

        # 3. 승인 → PRODUCING
        result = self.order_ctrl.approve_order(order.order_id)
        self.assertEqual(result["result"], "PRODUCING")

        # 4. 생산 완료 backdating 후 tick
        _, _, prod_repo = _make_repos(self.tmpdir)
        job = prod_repo.find_running()
        job.started_at = (datetime.now() - timedelta(minutes=100)).isoformat(timespec="seconds")
        prod_repo.save(job)

        completed = self.prod_ctrl.tick()
        self.assertIn(order.order_id, completed)

        # 5. 출고
        released = self.release_ctrl.release_order(order.order_id)
        self.assertEqual(released.status, OrderStatus.RELEASED.value)

    def test_full_flow_rejection_path(self):
        """주문 생성 → 거절 → REJECTED 집계"""
        sample = self.sample_ctrl.register_sample("Bolt", 1.0, 0.9, 50)
        order = self.order_ctrl.create_order(sample.sample_id, "BadCorp", 10)

        self.order_ctrl.reject_order(order.order_id)

        counts = self.order_ctrl.count_by_status()
        self.assertEqual(counts[OrderStatus.REJECTED.value], 1)
        # 거절 후 재고 변화 없음
        updated = self.sample_ctrl.get_sample_by_id(sample.sample_id)
        self.assertEqual(updated.stock, 50)

    def test_mixed_orders_count_by_status(self):
        """여러 주문 상태가 섞인 경우 count_by_status 정확성 검증"""
        sample = self.sample_ctrl.register_sample("Mix", 1.0, 0.9, 1000)

        # RESERVED 2개 생성
        o1 = self.order_ctrl.create_order(sample.sample_id, "A", 10)
        o2 = self.order_ctrl.create_order(sample.sample_id, "B", 10)
        o3 = self.order_ctrl.create_order(sample.sample_id, "C", 10)

        # o1 → CONFIRMED, o2 → REJECTED, o3 → RESERVED 유지
        self.order_ctrl.approve_order(o1.order_id)
        self.order_ctrl.reject_order(o2.order_id)

        counts = self.order_ctrl.count_by_status()
        self.assertEqual(counts[OrderStatus.CONFIRMED.value], 1)
        self.assertEqual(counts[OrderStatus.REJECTED.value], 1)
        self.assertEqual(counts[OrderStatus.RESERVED.value], 1)


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO 9: 생산 상태 조회 (get_production_status)
# ─────────────────────────────────────────────────────────────────────────────

class TestProductionStatus(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.sample_ctrl, self.order_ctrl, self.prod_ctrl, _ = _make_controllers(self.tmpdir)
        self.sample = self.sample_ctrl.register_sample("Alpha", 60.0, 0.9, 0)

    def test_production_status_empty_when_no_jobs(self):
        status = self.prod_ctrl.get_production_status()
        self.assertIsNone(status["running"])
        self.assertEqual(status["waiting"], [])

    def test_production_status_shows_running_job(self):
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 10)
        self.order_ctrl.approve_order(order.order_id)
        status = self.prod_ctrl.get_production_status()
        self.assertIsNotNone(status["running"])
        self.assertEqual(status["running"]["order"].order_id, order.order_id)

    def test_production_status_shows_waiting_queue(self):
        o1 = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 10)
        o2 = self.order_ctrl.create_order(self.sample.sample_id, "CustB", 10)
        self.order_ctrl.approve_order(o1.order_id)
        self.order_ctrl.approve_order(o2.order_id)
        status = self.prod_ctrl.get_production_status()
        self.assertEqual(len(status["waiting"]), 1)
        self.assertEqual(status["waiting"][0]["order"].order_id, o2.order_id)

    def test_production_status_progress_between_0_and_100(self):
        order = self.order_ctrl.create_order(self.sample.sample_id, "CustA", 10)
        self.order_ctrl.approve_order(order.order_id)
        status = self.prod_ctrl.get_production_status()
        progress = status["running"]["progress"]
        self.assertGreaterEqual(progress, 0.0)
        self.assertLessEqual(progress, 100.0)


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite  = unittest.TestSuite()

    test_classes = [
        TestSampleScenario,
        TestOrderCreationScenario,
        TestApproveWithSufficientStock,
        TestApproveWithInsufficientStock,
        TestRejectOrder,
        TestProductionTick,
        TestReleaseScenario,
        TestFullWorkflow,
        TestProductionStatus,
    ]
    for cls in test_classes:
        suite.addTests(loader.loadTestsFromTestCase(cls))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
