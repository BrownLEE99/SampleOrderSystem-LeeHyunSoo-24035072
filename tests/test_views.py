import unittest
from unittest.mock import patch, call
from io import StringIO


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _capture_prints(func, *args, **kwargs):
    with patch("builtins.print") as mock_print:
        func(*args, **kwargs)
    return [str(c.args[0]) if c.args else "" for c in mock_print.call_args_list]


# ---------------------------------------------------------------------------
# MainView
# ---------------------------------------------------------------------------

class TestMainView(unittest.TestCase):

    def test_show_dashboard_and_menu_returns_user_input(self):
        from views.main_view import MainView
        with patch("builtins.print"), patch("builtins.input", return_value="1"):
            result = MainView().show_dashboard_and_menu(5, 1200, 42, 3)
        self.assertEqual(result, "1")

    def test_show_dashboard_and_menu_prints_separator_lines(self):
        from views.main_view import MainView
        lines = _capture_prints(
            lambda: [None, patch("builtins.input", return_value="0").__enter__()][0]
            or MainView().show_dashboard_and_menu(0, 0, 0, 0)
        )
        separator = "=" * 60
        self.assertGreaterEqual(sum(1 for l in lines if separator in str(l)), 3)

    def test_show_dashboard_and_menu_includes_all_menu_items(self):
        from views.main_view import MainView
        with patch("builtins.input", return_value="0"):
            lines = _capture_prints(MainView().show_dashboard_and_menu, 0, 0, 0, 0)
        joined = "\n".join(lines)
        for label in ("[1]", "[2]", "[3]", "[4]", "[5]", "[6]", "[0]"):
            self.assertIn(label, joined)


# ---------------------------------------------------------------------------
# SampleView
# ---------------------------------------------------------------------------

class TestSampleView(unittest.TestCase):

    def test_show_sample_menu_returns_user_choice(self):
        from views.sample_view import SampleView
        with patch("builtins.print"), patch("builtins.input", return_value="2"):
            result = SampleView().show_sample_menu()
        self.assertEqual(result, "2")

    def test_input_sample_data_returns_dict_with_raw_strings(self):
        from views.sample_view import SampleView
        inputs = iter(["웨이퍼-A", "0.5", "0.92", "100"])
        with patch("builtins.print"), patch("builtins.input", side_effect=inputs):
            data = SampleView().input_sample_data()
        self.assertEqual(data["name"], "웨이퍼-A")
        self.assertEqual(data["avg_production_time_str"], "0.5")
        self.assertEqual(data["yield_rate_str"], "0.92")
        self.assertEqual(data["stock_str"], "100")

    def test_show_register_result_prints_완료_prefix(self):
        from views.sample_view import SampleView
        from models.sample import Sample
        s = Sample("S-001", "웨이퍼-A", 0.5, 0.92, 100)
        lines = _capture_prints(SampleView().show_register_result, s)
        self.assertTrue(any("[완료]" in l for l in lines))

    def test_show_error_prints_오류_prefix(self):
        from views.sample_view import SampleView
        lines = _capture_prints(SampleView().show_error, "테스트 오류")
        self.assertTrue(any("[오류]" in l and "테스트 오류" in l for l in lines))

    def test_show_samples_prints_page_info(self):
        from views.sample_view import SampleView
        from models.sample import Sample
        samples = [Sample(f"S-{i:03d}", f"웨이퍼-{i}", 0.5, 0.9, 100) for i in range(1, 4)]
        with patch("builtins.input", return_value="0"):
            lines = _capture_prints(SampleView().show_samples, samples, 1, 3)
        self.assertTrue(any("페이지 1 / 3" in l for l in lines))

    def test_show_samples_returns_uppercased_input(self):
        from views.sample_view import SampleView
        from models.sample import Sample
        samples = [Sample("S-001", "웨이퍼", 0.5, 0.9, 100)]
        with patch("builtins.print"), patch("builtins.input", return_value="n"):
            result = SampleView().show_samples(samples, 1, 2)
        self.assertEqual(result, "N")

    def test_show_search_result_prints_오류_when_empty(self):
        from views.sample_view import SampleView
        lines = _capture_prints(SampleView().show_search_result, [])
        self.assertTrue(any("[오류]" in l for l in lines))

    def test_show_search_result_prints_count_when_found(self):
        from views.sample_view import SampleView
        from models.sample import Sample
        samples = [Sample("S-001", "웨이퍼", 0.5, 0.9, 100)]
        lines = _capture_prints(SampleView().show_search_result, samples)
        self.assertTrue(any("1건" in l for l in lines))

    def test_input_search_keyword_returns_stripped_input(self):
        from views.sample_view import SampleView
        with patch("builtins.print"), patch("builtins.input", return_value="  웨이퍼  "):
            result = SampleView().input_search_keyword()
        self.assertEqual(result, "웨이퍼")


# ---------------------------------------------------------------------------
# OrderView
# ---------------------------------------------------------------------------

class TestOrderView(unittest.TestCase):

    def test_input_order_data_returns_dict_with_raw_strings(self):
        from views.order_view import OrderView
        inputs = iter(["S-001", "삼성전자", "100"])
        with patch("builtins.print"), patch("builtins.input", side_effect=inputs):
            data = OrderView().input_order_data()
        self.assertEqual(data["sample_id"], "S-001")
        self.assertEqual(data["customer"], "삼성전자")
        self.assertEqual(data["quantity_str"], "100")

    def test_show_order_result_prints_완료_prefix(self):
        from views.order_view import OrderView
        from models.order import Order
        o = Order("ORD-20260508-0001", "S-001", "삼성전자", 100,
                  "RESERVED", "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        lines = _capture_prints(OrderView().show_order_result, o, "실리콘 웨이퍼")
        self.assertTrue(any("[완료]" in l for l in lines))

    def test_show_order_result_includes_order_id(self):
        from views.order_view import OrderView
        from models.order import Order
        o = Order("ORD-20260508-0007", "S-001", "고객A", 50,
                  "RESERVED", "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        lines = _capture_prints(OrderView().show_order_result, o, "웨이퍼")
        self.assertTrue(any("ORD-20260508-0007" in l for l in lines))

    def test_show_order_result_includes_status_with_brackets(self):
        from views.order_view import OrderView
        from models.order import Order
        o = Order("ORD-001", "S-001", "고객", 10,
                  "RESERVED", "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        lines = _capture_prints(OrderView().show_order_result, o, "웨이퍼")
        self.assertTrue(any("[RESERVED]" in l for l in lines))

    def test_show_error_prints_오류_prefix(self):
        from views.order_view import OrderView
        lines = _capture_prints(OrderView().show_error, "수량 오류")
        self.assertTrue(any("[오류]" in l and "수량 오류" in l for l in lines))


# ---------------------------------------------------------------------------
# MonitoringView
# ---------------------------------------------------------------------------

class TestMonitoringView(unittest.TestCase):

    def test_show_monitoring_prints_all_statuses(self):
        from views.monitoring_view import MonitoringView
        counts = {"RESERVED": 5, "PRODUCING": 3, "CONFIRMED": 8, "RELEASED": 26}
        with patch("builtins.input", return_value=""):
            lines = _capture_prints(MonitoringView().show_monitoring, counts, [])
        joined = "\n".join(lines)
        for status in ("RESERVED", "PRODUCING", "CONFIRMED", "RELEASED"):
            self.assertIn(status, joined)

    def test_show_monitoring_prints_stock_labels(self):
        from views.monitoring_view import MonitoringView
        from models.sample import Sample
        stock_status = [
            {"sample": Sample("S-001", "웨이퍼-A", 0.5, 0.9, 480), "label": "여유"},
            {"sample": Sample("S-002", "웨이퍼-B", 0.5, 0.9, 0),   "label": "고갈"},
        ]
        with patch("builtins.input", return_value=""):
            lines = _capture_prints(MonitoringView().show_monitoring, {}, stock_status)
        joined = "\n".join(lines)
        self.assertIn("여유", joined)
        self.assertIn("고갈", joined)


# ---------------------------------------------------------------------------
# ProductionView
# ---------------------------------------------------------------------------

class TestProductionView(unittest.TestCase):

    def _make_running(self):
        from models.production_job import ProductionJob
        from models.order import Order
        from models.sample import Sample
        job = ProductionJob("PQ-001", "ORD-001", "S-001",
                            170, 206, 103.0, "2026-05-08T09:00:00",
                            "2026-05-08T09:05:00", "RUNNING")
        order = Order("ORD-001", "S-001", "고객", 200,
                      "PRODUCING", "2026-05-08T09:00:00", "2026-05-08T09:00:00")
        sample = Sample("S-001", "실리콘 웨이퍼", 0.5, 0.92, 0)
        return {"job": job, "order": order, "sample": sample,
                "progress": 72.3, "estimated_end": "2026-05-08 16:45:00"}

    def test_show_production_status_prints_no_job_message_when_empty(self):
        from views.production_view import ProductionView
        with patch("builtins.input", return_value=""):
            lines = _capture_prints(
                ProductionView().show_production_status,
                {"running": None, "waiting": []}
            )
        joined = "\n".join(lines)
        self.assertIn("없습니다", joined)

    def test_show_production_status_prints_running_order_id(self):
        from views.production_view import ProductionView
        status = {"running": self._make_running(), "waiting": []}
        with patch("builtins.input", return_value=""):
            lines = _capture_prints(ProductionView().show_production_status, status)
        self.assertTrue(any("ORD-001" in l for l in lines))

    def test_show_production_status_prints_progress_bar(self):
        from views.production_view import ProductionView
        status = {"running": self._make_running(), "waiting": []}
        with patch("builtins.input", return_value=""):
            lines = _capture_prints(ProductionView().show_production_status, status)
        self.assertTrue(any("72.3%" in l for l in lines))

    def test_show_production_status_prints_waiting_count(self):
        from views.production_view import ProductionView
        from models.production_job import ProductionJob
        from models.order import Order
        from models.sample import Sample
        waiting_item = {
            "rank": 1,
            "job": ProductionJob("PQ-002", "ORD-002", "S-001",
                                 50, 60, 30.0, "2026-05-08T10:00:00", None, "WAITING"),
            "order": Order("ORD-002", "S-001", "고객B", 50,
                           "PRODUCING", "2026-05-08T10:00:00", "2026-05-08T10:00:00"),
            "sample": Sample("S-001", "웨이퍼", 0.5, 0.9, 0),
            "estimated_end": "2026-05-08 17:10:00",
        }
        status = {"running": None, "waiting": [waiting_item]}
        with patch("builtins.input", return_value=""):
            lines = _capture_prints(ProductionView().show_production_status, status)
        self.assertTrue(any("1건" in l for l in lines))


# ---------------------------------------------------------------------------
# ReleaseView
# ---------------------------------------------------------------------------

class TestReleaseView(unittest.TestCase):

    def _make_order(self, order_id="ORD-001"):
        from models.order import Order
        return Order(order_id, "S-001", "고객", 100, "CONFIRMED",
                     "2026-05-08T09:00:00", "2026-05-08T10:00:00")

    def test_show_confirmed_orders_prints_없음_when_empty(self):
        from views.release_view import ReleaseView
        lines = _capture_prints(ReleaseView().show_confirmed_orders, [], {})
        self.assertTrue(any("없습니다" in l for l in lines))

    def test_show_confirmed_orders_prints_order_id(self):
        from views.release_view import ReleaseView
        orders = [self._make_order("ORD-20260508-0003")]
        lines = _capture_prints(ReleaseView().show_confirmed_orders, orders,
                                {"S-001": "실리콘 웨이퍼"})
        self.assertTrue(any("ORD-20260508-0003" in l for l in lines))

    def test_input_order_selection_returns_zero_when_no_orders(self):
        from views.release_view import ReleaseView
        result = ReleaseView().input_order_selection([])
        self.assertEqual(result, "0")

    def test_input_order_selection_returns_user_input(self):
        from views.release_view import ReleaseView
        with patch("builtins.input", return_value="1"):
            result = ReleaseView().input_order_selection([self._make_order()])
        self.assertEqual(result, "1")

    def test_show_release_result_prints_완료_prefix(self):
        from views.release_view import ReleaseView
        order = self._make_order()
        order.status = "RELEASED"
        lines = _capture_prints(ReleaseView().show_release_result, order)
        self.assertTrue(any("[완료]" in l for l in lines))

    def test_show_release_result_prints_released_status(self):
        from views.release_view import ReleaseView
        order = self._make_order()
        order.status = "RELEASED"
        lines = _capture_prints(ReleaseView().show_release_result, order)
        self.assertTrue(any("[RELEASED]" in l for l in lines))

    def test_show_error_prints_오류_prefix(self):
        from views.release_view import ReleaseView
        lines = _capture_prints(ReleaseView().show_error, "잘못된 입력")
        self.assertTrue(any("[오류]" in l and "잘못된 입력" in l for l in lines))


if __name__ == "__main__":
    unittest.main()
