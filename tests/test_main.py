import unittest
from unittest.mock import MagicMock, patch, call


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _make_sample(sample_id="S-001", name="웨이퍼-A", stock=500):
    from models.sample import Sample
    return Sample(sample_id, name, 0.5, 0.9, stock)


def _make_order(order_id="ORD-001", sample_id="S-001", status="RESERVED", quantity=100, customer="고객A"):
    from models.order import Order
    return Order(order_id, sample_id, customer, quantity, status,
                 "2026-05-08T09:00:00", "2026-05-08T09:00:00")


# ---------------------------------------------------------------------------
# run_order_menu
# ---------------------------------------------------------------------------

class TestRunOrderMenu(unittest.TestCase):

    def test_run_order_menu_converts_quantity_str_to_int(self):
        from main import run_order_menu
        order_ctrl = MagicMock()
        sample_ctrl = MagicMock()
        order_view = MagicMock()

        order_view.input_order_data.return_value = {
            "sample_id": "S-001", "customer": "삼성전자", "quantity_str": "150"
        }
        order_ctrl.create_order.return_value = _make_order(quantity=150)
        sample_ctrl.get_sample_by_id.return_value = _make_sample()

        run_order_menu(order_ctrl, sample_ctrl, order_view)

        order_ctrl.create_order.assert_called_once_with("S-001", "삼성전자", 150)

    def test_run_order_menu_shows_error_when_quantity_is_not_integer(self):
        from main import run_order_menu
        order_ctrl = MagicMock()
        sample_ctrl = MagicMock()
        order_view = MagicMock()

        order_view.input_order_data.return_value = {
            "sample_id": "S-001", "customer": "고객", "quantity_str": "abc"
        }

        run_order_menu(order_ctrl, sample_ctrl, order_view)

        order_view.show_error.assert_called_once()
        order_ctrl.create_order.assert_not_called()

    def test_run_order_menu_shows_error_when_controller_raises(self):
        from main import run_order_menu
        order_ctrl = MagicMock()
        sample_ctrl = MagicMock()
        order_view = MagicMock()

        order_view.input_order_data.return_value = {
            "sample_id": "S-999", "customer": "고객", "quantity_str": "100"
        }
        order_ctrl.create_order.side_effect = ValueError("존재하지 않는 시료 ID입니다")

        run_order_menu(order_ctrl, sample_ctrl, order_view)

        order_view.show_error.assert_called_once()


# ---------------------------------------------------------------------------
# run_monitoring (stock label logic)
# ---------------------------------------------------------------------------

class TestRunMonitoring(unittest.TestCase):

    def _run(self, stock, active_orders_qty):
        from main import run_monitoring
        sample_ctrl = MagicMock()
        order_ctrl = MagicMock()
        monitoring_view = MagicMock()

        sample = _make_sample(stock=stock)
        sample_ctrl.get_all_samples.return_value = [sample]

        orders = [_make_order(status="RESERVED", quantity=q)
                  for q in active_orders_qty]
        order_ctrl.get_all_orders.return_value = orders
        order_ctrl.count_by_status.return_value = {}

        run_monitoring(sample_ctrl, order_ctrl, monitoring_view)

        stock_status = monitoring_view.show_monitoring.call_args[0][1]
        return stock_status[0]["label"]

    def test_run_monitoring_labels_여유_when_stock_exceeds_demand(self):
        label = self._run(stock=500, active_orders_qty=[100])
        self.assertEqual(label, "여유")

    def test_run_monitoring_labels_부족_when_stock_less_than_demand(self):
        label = self._run(stock=50, active_orders_qty=[100])
        self.assertEqual(label, "부족")

    def test_run_monitoring_labels_고갈_when_stock_is_zero(self):
        label = self._run(stock=0, active_orders_qty=[100])
        self.assertEqual(label, "고갈")

    def test_run_monitoring_excludes_confirmed_orders_from_demand(self):
        from main import run_monitoring
        sample_ctrl = MagicMock()
        order_ctrl = MagicMock()
        monitoring_view = MagicMock()

        # CONFIRMED 승인 시 stock이 이미 차감됐으므로 active_demand에 포함하면 이중계산
        sample = _make_sample(stock=50)
        sample_ctrl.get_all_samples.return_value = [sample]

        orders = [
            _make_order(status="CONFIRMED", quantity=1000),
            _make_order(status="RESERVED", quantity=10),
        ]
        order_ctrl.get_all_orders.return_value = orders
        order_ctrl.count_by_status.return_value = {}

        run_monitoring(sample_ctrl, order_ctrl, monitoring_view)

        stock_status = monitoring_view.show_monitoring.call_args[0][1]
        self.assertEqual(stock_status[0]["label"], "여유")  # 10 < 50

    def test_run_monitoring_excludes_rejected_orders_from_demand(self):
        from main import run_monitoring
        from models.order import Order
        sample_ctrl = MagicMock()
        order_ctrl = MagicMock()
        monitoring_view = MagicMock()

        sample = _make_sample(stock=50)
        sample_ctrl.get_all_samples.return_value = [sample]

        # REJECTED는 수요에서 제외되어야 함
        orders = [
            _make_order(status="REJECTED", quantity=1000),
            _make_order(status="RESERVED", quantity=10),
        ]
        order_ctrl.get_all_orders.return_value = orders
        order_ctrl.count_by_status.return_value = {}

        run_monitoring(sample_ctrl, order_ctrl, monitoring_view)

        stock_status = monitoring_view.show_monitoring.call_args[0][1]
        self.assertEqual(stock_status[0]["label"], "여유")

    def test_run_monitoring_passes_correct_order_counts(self):
        from main import run_monitoring
        sample_ctrl = MagicMock()
        order_ctrl = MagicMock()
        monitoring_view = MagicMock()

        sample_ctrl.get_all_samples.return_value = []
        order_ctrl.get_all_orders.return_value = []
        order_ctrl.count_by_status.return_value = {
            "RESERVED": 2, "CONFIRMED": 1, "PRODUCING": 0,
            "RELEASED": 0, "REJECTED": 0,
        }

        run_monitoring(sample_ctrl, order_ctrl, monitoring_view)

        order_counts = monitoring_view.show_monitoring.call_args[0][0]
        self.assertEqual(order_counts["RESERVED"], 2)
        self.assertEqual(order_counts["CONFIRMED"], 1)
        self.assertEqual(order_counts.get("PRODUCING", 0), 0)


# ---------------------------------------------------------------------------
# run_approval_menu
# ---------------------------------------------------------------------------

class TestRunApprovalMenu(unittest.TestCase):

    def test_run_approval_menu_returns_immediately_when_no_reserved_orders(self):
        from main import run_approval_menu
        order_ctrl = MagicMock()
        sample_ctrl = MagicMock()
        sample_view = MagicMock()

        order_ctrl.get_reserved_orders.return_value = []

        with patch("builtins.print"), patch("builtins.input", return_value=""):
            run_approval_menu(order_ctrl, sample_ctrl, sample_view)

        order_ctrl.approve_order.assert_not_called()

    def test_run_approval_menu_calls_approve_order_when_action_is_1(self):
        from main import run_approval_menu
        order_ctrl = MagicMock()
        sample_ctrl = MagicMock()
        sample_view = MagicMock()

        order_ctrl.get_reserved_orders.return_value = [_make_order("ORD-001")]
        sample_ctrl.get_sample_by_id.return_value = _make_sample()
        order_ctrl.approve_order.return_value = {"result": "CONFIRMED",
                                                  "order": _make_order(), "sample": _make_sample()}

        inputs = iter(["1", "1"])
        with patch("builtins.print"), patch("builtins.input", side_effect=inputs):
            run_approval_menu(order_ctrl, sample_ctrl, sample_view)

        order_ctrl.approve_order.assert_called_once_with("ORD-001")

    def test_run_approval_menu_calls_reject_order_when_action_is_2(self):
        from main import run_approval_menu
        order_ctrl = MagicMock()
        sample_ctrl = MagicMock()
        sample_view = MagicMock()

        order_ctrl.get_reserved_orders.return_value = [_make_order("ORD-001")]
        sample_ctrl.get_sample_by_id.return_value = _make_sample()
        order_ctrl.reject_order.return_value = _make_order(status="REJECTED")

        inputs = iter(["1", "2"])
        with patch("builtins.print"), patch("builtins.input", side_effect=inputs):
            run_approval_menu(order_ctrl, sample_ctrl, sample_view)

        order_ctrl.reject_order.assert_called_once_with("ORD-001")

    def test_run_approval_menu_exits_when_selection_is_0(self):
        from main import run_approval_menu
        order_ctrl = MagicMock()
        sample_ctrl = MagicMock()
        sample_view = MagicMock()

        order_ctrl.get_reserved_orders.return_value = [_make_order()]
        sample_ctrl.get_sample_by_id.return_value = _make_sample()

        with patch("builtins.print"), patch("builtins.input", return_value="0"):
            run_approval_menu(order_ctrl, sample_ctrl, sample_view)

        order_ctrl.approve_order.assert_not_called()

    def test_run_approval_menu_displays_customer_name_not_sample_name(self):
        from main import run_approval_menu
        order_ctrl = MagicMock()
        sample_ctrl = MagicMock()
        sample_view = MagicMock()

        order = _make_order("ORD-001", customer="삼성전자")
        sample = _make_sample(name="실리콘웨이퍼전혀다른이름")
        order_ctrl.get_reserved_orders.return_value = [order]
        sample_ctrl.get_sample_by_id.return_value = sample

        printed_lines = []
        with patch("builtins.print", side_effect=lambda *a, **k: printed_lines.append(" ".join(str(x) for x in a))), \
             patch("builtins.input", return_value="0"):
            run_approval_menu(order_ctrl, sample_ctrl, sample_view)

        all_output = "\n".join(printed_lines)
        self.assertIn("삼성전자", all_output)
        self.assertNotIn("실리콘웨이퍼전혀다른이름", all_output)


# ---------------------------------------------------------------------------
# run_release_menu
# ---------------------------------------------------------------------------

class TestRunReleaseMenu(unittest.TestCase):

    def test_run_release_menu_returns_when_no_confirmed_orders(self):
        from main import run_release_menu
        release_ctrl = MagicMock()
        sample_ctrl = MagicMock()
        release_view = MagicMock()

        release_ctrl.get_confirmed_orders.return_value = []
        sample_ctrl.get_all_samples.return_value = []
        release_view.input_order_selection.return_value = "0"

        with patch("builtins.input", return_value=""):
            run_release_menu(release_ctrl, sample_ctrl, release_view)

        release_ctrl.release_order.assert_not_called()

    def test_run_release_menu_calls_release_order_with_correct_id(self):
        from main import run_release_menu
        release_ctrl = MagicMock()
        sample_ctrl = MagicMock()
        release_view = MagicMock()

        order = _make_order("ORD-20260508-0003", status="CONFIRMED")
        release_ctrl.get_confirmed_orders.return_value = [order]
        sample_ctrl.get_all_samples.return_value = [_make_sample()]
        release_view.input_order_selection.return_value = "1"
        release_ctrl.release_order.return_value = _make_order(status="RELEASED")

        run_release_menu(release_ctrl, sample_ctrl, release_view)

        release_ctrl.release_order.assert_called_once_with("ORD-20260508-0003")
        release_view.show_release_result.assert_called_once()

    def test_run_release_menu_shows_error_on_invalid_selection(self):
        from main import run_release_menu
        release_ctrl = MagicMock()
        sample_ctrl = MagicMock()
        release_view = MagicMock()

        order = _make_order(status="CONFIRMED")
        release_ctrl.get_confirmed_orders.return_value = [order]
        sample_ctrl.get_all_samples.return_value = []
        release_view.input_order_selection.side_effect = ["99", "0"]

        run_release_menu(release_ctrl, sample_ctrl, release_view)

        release_view.show_error.assert_called_once()


# ---------------------------------------------------------------------------
# main() routing
# ---------------------------------------------------------------------------

class TestMainRouting(unittest.TestCase):

    def _run_main_with_choice(self, choice: str):
        from main import main
        with patch("main.SampleRepository"), \
             patch("main.OrderRepository"), \
             patch("main.ProductionRepository"), \
             patch("main.SampleController") as MockSC, \
             patch("main.OrderController"), \
             patch("main.ProductionController") as MockPC, \
             patch("main.ReleaseController"), \
             patch("main.MainView") as MockMV, \
             patch("main.SampleView"), \
             patch("main.OrderView"), \
             patch("main.MonitoringView"), \
             patch("main.ProductionView"), \
             patch("main.ReleaseView"), \
             patch("main.run_sample_menu") as mock_sample, \
             patch("main.run_order_menu") as mock_order, \
             patch("main.run_approval_menu") as mock_approval, \
             patch("main.run_monitoring") as mock_monitoring, \
             patch("main.run_production_view") as mock_prod, \
             patch("main.run_release_menu") as mock_release:

            MockSC.return_value.get_all_samples.return_value = []
            MockPC.return_value.tick.return_value = []
            mock_repo = MagicMock()
            mock_repo.find_all.return_value = []
            # 메뉴 선택 후 "0"으로 종료
            MockMV.return_value.show_dashboard_and_menu.side_effect = [choice, "0"]

            with patch("builtins.print"):
                main()

        return (mock_sample, mock_order, mock_approval,
                mock_monitoring, mock_prod, mock_release)

    def test_main_routes_1_to_run_sample_menu(self):
        mocks = self._run_main_with_choice("1")
        mocks[0].assert_called_once()

    def test_main_routes_2_to_run_order_menu(self):
        mocks = self._run_main_with_choice("2")
        mocks[1].assert_called_once()

    def test_main_routes_3_to_run_approval_menu(self):
        mocks = self._run_main_with_choice("3")
        mocks[2].assert_called_once()

    def test_main_routes_4_to_run_monitoring(self):
        mocks = self._run_main_with_choice("4")
        mocks[3].assert_called_once()

    def test_main_routes_5_to_run_production_view(self):
        mocks = self._run_main_with_choice("5")
        mocks[4].assert_called_once()

    def test_main_routes_6_to_run_release_menu(self):
        mocks = self._run_main_with_choice("6")
        mocks[5].assert_called_once()

    def test_main_calls_tick_on_every_loop(self):
        from main import main
        with patch("main.SampleRepository"), \
             patch("main.OrderRepository"), \
             patch("main.ProductionRepository"), \
             patch("main.SampleController") as MockSC, \
             patch("main.OrderController"), \
             patch("main.ProductionController") as MockPC, \
             patch("main.ReleaseController"), \
             patch("main.MainView") as MockMV, \
             patch("main.SampleView"), patch("main.OrderView"), \
             patch("main.MonitoringView"), patch("main.ProductionView"), \
             patch("main.ReleaseView"), patch("main.run_sample_menu"), \
             patch("main.run_order_menu"), patch("main.run_approval_menu"), \
             patch("main.run_monitoring"), patch("main.run_production_view"), \
             patch("main.run_release_menu"):

            MockSC.return_value.get_all_samples.return_value = []
            prod_ctrl = MockPC.return_value
            prod_ctrl.tick.return_value = []
            mock_repo = MagicMock()
            mock_repo.find_all.return_value = []
            MockMV.return_value.show_dashboard_and_menu.side_effect = ["1", "0"]

            with patch("builtins.print"):
                main()

            self.assertEqual(prod_ctrl.tick.call_count, 2)


if __name__ == "__main__":
    unittest.main()
