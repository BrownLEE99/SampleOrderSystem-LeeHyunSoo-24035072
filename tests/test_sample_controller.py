import unittest
from unittest.mock import MagicMock
from models.sample import Sample
from controllers.sample_controller import SampleController


class TestSampleController(unittest.TestCase):

    def setUp(self):
        self.sample_repo = MagicMock()
        self.ctrl = SampleController(self.sample_repo)

    def test_register_sample_valid_input_saves_sample(self):
        self.sample_repo.find_all.return_value = []
        self.ctrl.register_sample("실리콘 웨이퍼-8인치", 0.5, 0.92, 480)

        self.sample_repo.save.assert_called_once()
        saved: Sample = self.sample_repo.save.call_args[0][0]
        self.assertEqual(saved.name, "실리콘 웨이퍼-8인치")
        self.assertEqual(saved.avg_production_time, 0.5)
        self.assertEqual(saved.yield_rate, 0.92)
        self.assertEqual(saved.stock, 480)

    def test_register_sample_assigns_sequential_id(self):
        self.sample_repo.find_all.return_value = [
            Sample("S-001", "기존시료", 1.0, 0.9, 100)
        ]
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

    def test_search_samples_by_name_returns_matches(self):
        self.sample_repo.find_all.return_value = [
            Sample("S-001", "실리콘 웨이퍼-8인치", 0.5, 0.92, 480),
            Sample("S-002", "GaN 기판-4인치", 1.2, 0.88, 0),
            Sample("S-003", "실리콘 웨이퍼-12인치", 0.8, 0.90, 100),
        ]
        result = self.ctrl.search_samples("실리콘")
        self.assertEqual(len(result), 2)
        ids = [s.sample_id for s in result]
        self.assertIn("S-001", ids)
        self.assertIn("S-003", ids)

    def test_search_samples_by_id_returns_match(self):
        self.sample_repo.find_all.return_value = [
            Sample("S-001", "실리콘 웨이퍼-8인치", 0.5, 0.92, 480),
            Sample("S-002", "GaN 기판-4인치", 1.2, 0.88, 0),
        ]
        result = self.ctrl.search_samples("S-002")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].sample_id, "S-002")

    def test_search_samples_no_match_returns_empty(self):
        self.sample_repo.find_all.return_value = [
            Sample("S-001", "실리콘 웨이퍼-8인치", 0.5, 0.92, 480)
        ]
        result = self.ctrl.search_samples("없는시료")
        self.assertEqual(result, [])

    def test_total_stock_sums_all_stocks(self):
        self.sample_repo.find_all.return_value = [
            Sample("S-001", "웨이퍼A", 0.5, 0.9, 100),
            Sample("S-002", "웨이퍼B", 0.5, 0.9, 250),
            Sample("S-003", "웨이퍼C", 0.5, 0.9, 50),
        ]
        self.assertEqual(self.ctrl.total_stock(), 400)

    def test_total_stock_empty_returns_zero(self):
        self.sample_repo.find_all.return_value = []
        self.assertEqual(self.ctrl.total_stock(), 0)


if __name__ == "__main__":
    unittest.main()
