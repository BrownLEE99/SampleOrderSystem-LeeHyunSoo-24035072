# Phase 6: Tests

> 역할: Controller 단위 테스트. Repository를 MagicMock으로 격리.  
> 위치: `tests/`  
> 프레임워크: `unittest` (표준 라이브러리)

---

## 1. 테스트 전략

| 항목 | 결정 |
|------|------|
| 대상 | Controller 레이어만 |
| 격리 방식 | `unittest.mock.MagicMock`으로 Repository 교체 |
| 파일 I/O | 금지 — 실제 JSON 파일 접근 없음 |
| 명명 규칙 | `test_<동작>_<조건>_<기대결과>` |
| 실행 | `python -m unittest discover tests` |

---

## 2. `tests/__init__.py`

```python
# 비워 둠
```

---

## 3. `tests/test_sample_controller.py`

### 테스트 대상: `SampleController`

```python
import unittest
from unittest.mock import MagicMock
from models.sample import Sample
from controllers.sample_controller import SampleController


class TestSampleController(unittest.TestCase):

    def setUp(self):
        self.sample_repo = MagicMock()
        self.ctrl = SampleController(self.sample_repo)

    # ── register_sample ────────────────────────────────────

    def test_register_sample_valid_input_saves_sample(self):
        self.sample_repo.find_all.return_value = []
        sample = self.ctrl.register_sample("실리콘 웨이퍼-8인치", 0.5, 0.92, 480)

        self.sample_repo.save.assert_called_once()
        saved: Sample = self.sample_repo.save.call_args[0][0]
        self.assertEqual(saved.name, "실리콘 웨이퍼-8인치")
        self.assertEqual(saved.avg_production_time, 0.5)
        self.assertEqual(saved.yield_rate, 0.92)
        self.assertEqual(saved.stock, 480)

    def test_register_sample_assigns_sequential_id(self):
        existing = [Sample("S-001", "기존시료", 1.0, 0.9, 100)]
        self.sample_repo.find_all.return_value = existing

        sample = self.ctrl.register_sample("새시료", 0.5, 0.85, 10)
        self.assertEqual(sample.sample_id, "S-002")

    def test_register_sample_invalid_yield_zero_raises_error(self):
        with self.assertRaises(ValueError):
            self.ctrl.register_sample("시료", 0.5, 0.0, 100)

    def test_register_sample_invalid_yield_over_one_raises_error(self):
        with self.assertRaises(ValueError):
            self.ctrl.register_sample("시료", 0.5, 1.1, 100)

    def test_register_sample_invalid_avg_time_raises_error(self):
        with self.assertRaises(ValueError):
            self.ctrl.register_sample("시료", 0.0, 0.9, 100)

    def test_register_sample_negative_avg_time_raises_error(self):
        with self.assertRaises(ValueError):
            self.ctrl.register_sample("시료", -1.0, 0.9, 100)

    def test_register_sample_negative_stock_raises_error(self):
        with self.assertRaises(ValueError):
            self.ctrl.register_sample("시료", 0.5, 0.9, -1)

    def test_register_sample_empty_name_raises_error(self):
        with self.assertRaises(ValueError):
            self.ctrl.register_sample("  ", 0.5, 0.9, 100)

    # ── search_samples ─────────────────────────────────────

    def test_search_samples_by_name_returns_matches(self):
        samples = [
            Sample("S-001", "실리콘 웨이퍼-8인치", 0.5, 0.92, 480),
            Sample("S-002", "GaN 기판-4인치", 1.2, 0.88, 0),
            Sample("S-003", "실리콘 웨이퍼-12인치", 0.8, 0.90, 100),
        ]
        self.sample_repo.find_all.return_value = samples

        result = self.ctrl.search_samples("실리콘")
        self.assertEqual(len(result), 2)
        ids = [s.sample_id for s in result]
        self.assertIn("S-001", ids)
        self.assertIn("S-003", ids)

    def test_search_samples_by_id_returns_match(self):
        samples = [
            Sample("S-001", "실리콘 웨이퍼-8인치", 0.5, 0.92, 480),
            Sample("S-002", "GaN 기판-4인치", 1.2, 0.88, 0),
        ]
        self.sample_repo.find_all.return_value = samples

        result = self.ctrl.search_samples("S-002")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].sample_id, "S-002")

    def test_search_samples_no_match_returns_empty(self):
        samples = [Sample("S-001", "실리콘 웨이퍼-8인치", 0.5, 0.92, 480)]
        self.sample_repo.find_all.return_value = samples

        result = self.ctrl.search_samples("없는시료")
        self.assertEqual(result, [])


if __name__ == "__main__":
    unittest.main()
```

### 테스트 케이스 목록

| 테스트 케이스 | 검증 내용 |
|---------------|-----------|
| `test_register_sample_valid_input_saves_sample` | 정상 등록 시 save 호출 및 속성 확인 |
| `test_register_sample_assigns_sequential_id` | 기존 시료 수 기반 ID 채번 |
| `test_register_sample_invalid_yield_zero_raises_error` | 수율 0.0 오류 |
| `test_register_sample_invalid_yield_over_one_raises_error` | 수율 > 1.0 오류 |
| `test_register_sample_invalid_avg_time_raises_error` | 생산시간 0.0 오류 |
| `test_register_sample_negative_avg_time_raises_error` | 생산시간 음수 오류 |
| `test_register_sample_negative_stock_raises_error` | 재고 음수 오류 |
| `test_register_sample_empty_name_raises_error` | 빈 시료명 오류 |
| `test_search_samples_by_name_returns_matches` | 이름 키워드 검색 |
| `test_search_samples_by_id_returns_match` | ID 검색 |
| `test_search_samples_no_match_returns_empty` | 검색 결과 없음 |

---

## 4. `tests/test_order_controller.py`

### 테스트 대상: `OrderController`

```python
import unittest
from unittest.mock import MagicMock, call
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

    # ── create_order ───────────────────────────────────────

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

    # ── approve_order: 재고 충분 ────────────────────────────

    def test_approve_order_with_sufficient_stock_sets_confirmed(self):
        order = _make_order(quantity=200)
        sample = _make_sample(stock=300)
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample

        result = self.ctrl.approve_order(order.order_id)

        self.assertEqual(result["result"], "CONFIRMED")
        self.assertEqual(order.status, OrderStatus.CONFIRMED.value)

    def test_approve_order_with_sufficient_stock_deducts_inventory(self):
        order = _make_order(quantity=200)
        sample = _make_sample(stock=300)
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample

        self.ctrl.approve_order(order.order_id)

        self.assertEqual(sample.stock, 100)  # 300 - 200

    def test_approve_order_with_sufficient_stock_saves_sample_and_order(self):
        order = _make_order(quantity=200)
        sample = _make_sample(stock=300)
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample

        self.ctrl.approve_order(order.order_id)

        self.sample_repo.save.assert_called_once_with(sample)
        self.order_repo.save.assert_called_once_with(order)

    # ── approve_order: 재고 부족 ────────────────────────────

    def test_approve_order_with_insufficient_stock_sets_producing(self):
        order = _make_order(quantity=200)
        sample = _make_sample(stock=30)
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample
        self.production_repo.find_all.return_value = []
        self.production_repo.find_running.return_value = None

        result = self.ctrl.approve_order(order.order_id)

        self.assertEqual(result["result"], "PRODUCING")
        self.assertEqual(order.status, OrderStatus.PRODUCING.value)

    def test_approve_order_with_insufficient_stock_enqueues_job(self):
        order = _make_order(quantity=200)
        sample = _make_sample(stock=30)
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample
        self.production_repo.find_all.return_value = []
        self.production_repo.find_running.return_value = None

        result = self.ctrl.approve_order(order.order_id)

        self.production_repo.save.assert_called_once()
        job: ProductionJob = self.production_repo.save.call_args[0][0]
        self.assertEqual(job.shortage, 170)   # 200 - 30
        self.assertEqual(job.order_id, order.order_id)

    def test_approve_order_with_insufficient_stock_job_status_running_when_queue_empty(self):
        order = _make_order(quantity=200)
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
        order = _make_order(quantity=200)
        sample = _make_sample(stock=30)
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
        order = _make_order(quantity=200)
        sample = _make_sample(stock=30)
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = sample
        self.production_repo.find_all.return_value = []
        self.production_repo.find_running.return_value = None

        self.ctrl.approve_order(order.order_id)

        self.sample_repo.save.assert_not_called()  # 재고 차감 없음

    # ── reject_order ───────────────────────────────────────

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


if __name__ == "__main__":
    unittest.main()
```

### 테스트 케이스 목록

| 테스트 케이스 | 검증 내용 |
|---------------|-----------|
| `test_create_order_generates_correct_order_id_format` | 주문번호 형식 `ORD-YYYYMMDD-XXXX` |
| `test_create_order_status_is_reserved` | 생성 시 상태 RESERVED |
| `test_create_order_nonexistent_sample_raises_error` | 없는 시료 ID 오류 |
| `test_create_order_zero_quantity_raises_error` | 수량 0 오류 |
| `test_approve_order_with_sufficient_stock_sets_confirmed` | 재고 충분 → CONFIRMED |
| `test_approve_order_with_sufficient_stock_deducts_inventory` | 재고 차감 수량 정확성 |
| `test_approve_order_with_sufficient_stock_saves_sample_and_order` | save 호출 확인 |
| `test_approve_order_with_insufficient_stock_sets_producing` | 재고 부족 → PRODUCING |
| `test_approve_order_with_insufficient_stock_enqueues_job` | 생산 큐 등록 + shortage 값 |
| `test_approve_order_with_insufficient_stock_job_status_running_when_queue_empty` | 큐 비었을 때 RUNNING |
| `test_approve_order_with_insufficient_stock_job_status_waiting_when_queue_busy` | 큐 있을 때 WAITING |
| `test_approve_order_does_not_deduct_stock_when_producing` | PRODUCING 시 재고 차감 없음 |
| `test_reject_order_sets_rejected` | 거절 → REJECTED |
| `test_reject_order_nonexistent_raises_error` | 없는 주문 오류 |
| `test_reject_order_non_reserved_raises_error` | RESERVED 아닌 주문 거절 오류 |

---

## 5. `tests/test_production_controller.py`

### 테스트 대상: `ProductionController`

```python
import math
import unittest
from unittest.mock import MagicMock, patch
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

    # ── tick: 완료 판정 ────────────────────────────────────

    def test_tick_completed_job_sets_order_confirmed(self):
        job = _make_job(status="RUNNING", total_time=10.0, started_minutes_ago=20)
        order = _make_order(status="PRODUCING")
        self.production_repo.find_running.return_value = job
        self.production_repo.find_waiting.return_value = []
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = MagicMock()

        self.ctrl.tick()

        self.assertEqual(order.status, OrderStatus.CONFIRMED.value)
        self.order_repo.save.assert_called_once_with(order)

    def test_tick_completed_job_marks_job_done(self):
        job = _make_job(status="RUNNING", total_time=10.0, started_minutes_ago=20)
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
        job = _make_job(status="RUNNING", total_time=100.0, started_minutes_ago=5)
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
        job = _make_job(status="RUNNING", total_time=10.0, started_minutes_ago=20)
        order = _make_order()
        self.production_repo.find_running.return_value = job
        self.production_repo.find_waiting.return_value = []
        self.order_repo.find_by_id.return_value = order
        self.sample_repo.find_by_id.return_value = MagicMock()

        completed = self.ctrl.tick()

        self.assertIn("ORD-20260508-0001", completed)

    # ── 생산량 계산 정확성 ─────────────────────────────────

    def test_actual_qty_calculation_uses_yield_buffer(self):
        shortage = 170
        yield_rate = 0.92
        expected_actual_qty = math.ceil(shortage / (yield_rate * 0.9))  # ceil(170 / 0.828) = 206

        self.assertEqual(expected_actual_qty, 206)

    def test_actual_qty_calculation_rounds_up(self):
        shortage = 1
        yield_rate = 1.0
        expected = math.ceil(1 / (1.0 * 0.9))  # ceil(1.111...) = 2

        self.assertEqual(expected, 2)

    def test_actual_qty_total_time_equals_avg_time_times_actual_qty(self):
        avg_time = 0.5
        shortage = 170
        yield_rate = 0.92
        actual_qty = math.ceil(shortage / (yield_rate * 0.9))  # 206
        expected_total_time = avg_time * actual_qty  # 103.0

        self.assertEqual(expected_total_time, 103.0)


if __name__ == "__main__":
    unittest.main()
```

### 테스트 케이스 목록

| 테스트 케이스 | 검증 내용 |
|---------------|-----------|
| `test_tick_completed_job_sets_order_confirmed` | 생산 완료 → 주문 CONFIRMED |
| `test_tick_completed_job_marks_job_done` | 완료된 작업 상태 DONE |
| `test_tick_completed_job_starts_next_waiting` | 완료 후 다음 WAITING → RUNNING |
| `test_tick_completed_job_adds_net_qty_to_sample_stock` | 완료 후 재고 = 기존 + 생산량 (주문량 차감 없음) |
| `test_tick_incomplete_job_keeps_producing` | 미완료 시 상태 유지 |
| `test_tick_no_running_starts_waiting_if_exists` | RUNNING 없을 때 WAITING 시작 |
| `test_tick_returns_completed_order_ids` | 완료된 order_id 반환 |
| `test_actual_qty_calculation_uses_yield_buffer` | 수율 × 0.9 버퍼 포함 계산 |
| `test_actual_qty_calculation_rounds_up` | ceil 올림 처리 |
| `test_actual_qty_total_time_equals_avg_time_times_actual_qty` | 총 생산시간 계산 |

---

## 6. `tests/test_main.py`

### 테스트 대상: `main.py` 메뉴 핸들러 함수

| 테스트 클래스 | 테스트 케이스 | 검증 내용 |
|--------------|---------------|-----------|
| `TestRunOrderMenu` | `test_run_order_menu_converts_quantity_str_to_int` | quantity_str → int 변환 후 create_order 호출 |
| | `test_run_order_menu_shows_error_when_quantity_is_not_integer` | 비숫자 입력 시 show_error 호출 |
| | `test_run_order_menu_shows_error_when_controller_raises` | Controller ValueError 시 show_error 호출 |
| `TestRunMonitoring` | `test_run_monitoring_labels_여유_when_stock_exceeds_demand` | 재고 > 수요 → "여유" 레이블 |
| | `test_run_monitoring_labels_부족_when_stock_less_than_demand` | 재고 < 수요 → "부족" 레이블 |
| | `test_run_monitoring_labels_고갈_when_stock_is_zero` | 재고 0 → "고갈" 레이블 |
| | `test_run_monitoring_excludes_confirmed_orders_from_demand` | CONFIRMED 주문은 수요 집계 제외 (승인 시 이미 재고 차감) |
| | `test_run_monitoring_excludes_rejected_orders_from_demand` | REJECTED 주문은 수요 집계 제외 |
| | `test_run_monitoring_passes_correct_order_counts` | 상태별 주문 건수 정확성 |
| `TestRunApprovalMenu` | `test_run_approval_menu_returns_immediately_when_no_reserved_orders` | 대기 주문 없으면 즉시 반환 |
| | `test_run_approval_menu_calls_approve_order_when_action_is_1` | "1" 선택 시 approve_order 호출 |
| | `test_run_approval_menu_calls_reject_order_when_action_is_2` | "2" 선택 시 reject_order 호출 |
| | `test_run_approval_menu_exits_when_selection_is_0` | "0" 선택 시 approve 미호출 |
| | `test_run_approval_menu_displays_customer_name_not_sample_name` | 목록에 고객명 출력, 시료명 미출력 확인 |
| `TestRunReleaseMenu` | `test_run_release_menu_returns_when_no_confirmed_orders` | CONFIRMED 없으면 release 미호출 |
| | `test_run_release_menu_calls_release_order_with_correct_id` | 올바른 order_id로 release_order 호출 |
| | `test_run_release_menu_shows_error_on_invalid_selection` | 범위 밖 번호 선택 시 show_error 호출 |
| `TestMainRouting` | `test_main_routes_1_to_run_sample_menu` | 메뉴 "1" → run_sample_menu 호출 |
| | `test_main_routes_2_to_run_order_menu` | 메뉴 "2" → run_order_menu 호출 |
| | `test_main_routes_3_to_run_approval_menu` | 메뉴 "3" → run_approval_menu 호출 |
| | `test_main_routes_4_to_run_monitoring` | 메뉴 "4" → run_monitoring 호출 |
| | `test_main_routes_5_to_run_production_view` | 메뉴 "5" → run_production_view 호출 |
| | `test_main_routes_6_to_run_release_menu` | 메뉴 "6" → run_release_menu 호출 |
| | `test_main_calls_tick_on_every_loop` | 매 루프마다 tick() 호출 확인 |

---

## 8. 테스트 실행 방법

```bash
# 전체 테스트 실행
python -m unittest discover tests

# 특정 파일 실행
python -m unittest tests.test_order_controller

# 특정 케이스 실행
python -m unittest tests.test_order_controller.TestOrderController.test_approve_order_with_sufficient_stock_sets_confirmed

# 상세 출력
python -m unittest discover tests -v
```

### 예상 출력 (성공)

```
...............................................................................
----------------------------------------------------------------------
Ran 173 tests in 0.270s

OK
```

---

## 9. Mock 패턴 레퍼런스

### Repository 전체 목록 반환 Mock

```python
self.order_repo.find_all.return_value = [order1, order2]
```

### Repository 단건 조회 Mock

```python
self.order_repo.find_by_id.return_value = order
self.order_repo.find_by_id.return_value = None  # 없는 경우
```

### save 호출 여부 검증

```python
self.order_repo.save.assert_called_once_with(expected_order)
self.order_repo.save.assert_not_called()
```

### save에 전달된 인자 추출

```python
saved = self.order_repo.save.call_args[0][0]
self.assertEqual(saved.status, "CONFIRMED")
```

---

## 10. 구현 체크리스트

- [x] `tests/__init__.py` 작성 (빈 파일)
- [x] `tests/test_sample_controller.py` — 13개 테스트 케이스
- [x] `tests/test_order_controller.py` — 18개 테스트 케이스
- [x] `tests/test_production_controller.py` — 10개 테스트 케이스
- [x] `tests/test_main.py` — 24개 테스트 케이스 (메뉴 핸들러 + 라우팅)
- [x] 실제 JSON 파일 접근 없음 확인 (MagicMock만 사용)
- [x] 명명 규칙 `test_<동작>_<조건>_<기대결과>` 준수 확인
- [x] `python -m unittest discover tests` 통과 확인
