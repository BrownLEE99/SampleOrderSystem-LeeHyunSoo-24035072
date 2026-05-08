import json
import os
import tempfile
import unittest
from dataclasses import asdict


def _make_temp_path(tmpdir: str, filename: str) -> str:
    return os.path.join(tmpdir, filename)


class TestBaseRepository(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def test_ensure_file_creates_empty_json_array_when_missing(self):
        from repositories.base_repository import BaseRepository
        path = _make_temp_path(self.tmpdir, "test.json")
        BaseRepository(path)
        with open(path, encoding="utf-8") as f:
            self.assertEqual(json.load(f), [])

    def test_ensure_file_does_not_overwrite_existing_file(self):
        from repositories.base_repository import BaseRepository
        path = _make_temp_path(self.tmpdir, "test.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump([{"key": "value"}], f)
        BaseRepository(path)
        with open(path, encoding="utf-8") as f:
            self.assertEqual(json.load(f), [{"key": "value"}])

    def test_load_returns_list_of_dicts(self):
        from repositories.base_repository import BaseRepository
        path = _make_temp_path(self.tmpdir, "test.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump([{"a": 1}, {"b": 2}], f)
        repo = BaseRepository(path)
        self.assertEqual(repo._load(), [{"a": 1}, {"b": 2}])

    def test_save_writes_data_to_file(self):
        from repositories.base_repository import BaseRepository
        path = _make_temp_path(self.tmpdir, "test.json")
        repo = BaseRepository(path)
        repo._save([{"name": "테스트"}])
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data, [{"name": "테스트"}])

    def test_save_preserves_korean_without_escape(self):
        from repositories.base_repository import BaseRepository
        path = _make_temp_path(self.tmpdir, "test.json")
        repo = BaseRepository(path)
        repo._save([{"name": "실리콘 웨이퍼"}])
        raw = open(path, encoding="utf-8").read()
        self.assertIn("실리콘 웨이퍼", raw)


class TestSampleRepository(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def _make_repo(self):
        from repositories.sample_repository import SampleRepository
        repo = SampleRepository.__new__(SampleRepository)
        repo._filepath = _make_temp_path(self.tmpdir, "samples.json")
        repo._ensure_file()
        return repo

    def test_find_all_returns_empty_list_when_no_data(self):
        repo = self._make_repo()
        self.assertEqual(repo.find_all(), [])

    def test_find_all_returns_all_samples(self):
        from models.sample import Sample
        repo = self._make_repo()
        s1 = Sample("S-001", "웨이퍼-A", 0.5, 0.92, 100)
        s2 = Sample("S-002", "웨이퍼-B", 1.0, 0.85, 50)
        repo.save(s1)
        repo.save(s2)
        result = repo.find_all()
        self.assertEqual(len(result), 2)
        self.assertIsInstance(result[0], Sample)

    def test_find_by_id_returns_sample_when_found(self):
        from models.sample import Sample
        repo = self._make_repo()
        s = Sample("S-001", "웨이퍼-A", 0.5, 0.92, 100)
        repo.save(s)
        result = repo.find_by_id("S-001")
        self.assertIsNotNone(result)
        self.assertEqual(result.sample_id, "S-001")

    def test_find_by_id_returns_none_when_not_found(self):
        repo = self._make_repo()
        self.assertIsNone(repo.find_by_id("S-999"))

    def test_save_inserts_new_sample(self):
        from models.sample import Sample
        repo = self._make_repo()
        repo.save(Sample("S-001", "웨이퍼-A", 0.5, 0.92, 100))
        self.assertEqual(len(repo.find_all()), 1)

    def test_save_updates_existing_sample_by_id(self):
        from models.sample import Sample
        repo = self._make_repo()
        repo.save(Sample("S-001", "웨이퍼-A", 0.5, 0.92, 100))
        repo.save(Sample("S-001", "웨이퍼-A", 0.5, 0.92, 80))
        all_samples = repo.find_all()
        self.assertEqual(len(all_samples), 1)
        self.assertEqual(all_samples[0].stock, 80)


class TestOrderRepository(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def _make_repo(self):
        from repositories.order_repository import OrderRepository
        repo = OrderRepository.__new__(OrderRepository)
        repo._filepath = _make_temp_path(self.tmpdir, "orders.json")
        repo._ensure_file()
        return repo

    def _make_order(self, order_id: str, status: str):
        from models.order import Order
        return Order(order_id, "S-001", "고객A", 100, status,
                     "2026-05-08T09:00:00", "2026-05-08T09:00:00")

    def test_find_all_returns_empty_list_when_no_data(self):
        repo = self._make_repo()
        self.assertEqual(repo.find_all(), [])

    def test_find_by_id_returns_order_when_found(self):
        repo = self._make_repo()
        order = self._make_order("ORD-20260508-0001", "RESERVED")
        repo.save(order)
        result = repo.find_by_id("ORD-20260508-0001")
        self.assertIsNotNone(result)
        self.assertEqual(result.order_id, "ORD-20260508-0001")

    def test_find_by_id_returns_none_when_not_found(self):
        repo = self._make_repo()
        self.assertIsNone(repo.find_by_id("ORD-99999999-9999"))

    def test_find_by_status_returns_matching_orders(self):
        repo = self._make_repo()
        repo.save(self._make_order("ORD-001", "RESERVED"))
        repo.save(self._make_order("ORD-002", "CONFIRMED"))
        repo.save(self._make_order("ORD-003", "RESERVED"))
        result = repo.find_by_status("RESERVED")
        self.assertEqual(len(result), 2)
        self.assertTrue(all(o.status == "RESERVED" for o in result))

    def test_find_by_status_returns_empty_when_no_match(self):
        repo = self._make_repo()
        repo.save(self._make_order("ORD-001", "RESERVED"))
        self.assertEqual(repo.find_by_status("RELEASED"), [])

    def test_save_updates_existing_order_by_id(self):
        repo = self._make_repo()
        repo.save(self._make_order("ORD-001", "RESERVED"))
        updated = self._make_order("ORD-001", "CONFIRMED")
        repo.save(updated)
        all_orders = repo.find_all()
        self.assertEqual(len(all_orders), 1)
        self.assertEqual(all_orders[0].status, "CONFIRMED")


class TestProductionRepository(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def _make_repo(self):
        from repositories.production_repository import ProductionRepository
        repo = ProductionRepository.__new__(ProductionRepository)
        repo._filepath = _make_temp_path(self.tmpdir, "production_queue.json")
        repo._ensure_file()
        return repo

    def _make_job(self, queue_id: str, status: str,
                  enqueued_at: str = "2026-05-08T09:00:00",
                  started_at=None):
        from models.production_job import ProductionJob
        return ProductionJob(queue_id, "ORD-001", "S-001",
                             100, 120, 60.0, enqueued_at, started_at, status)

    def test_find_all_returns_empty_list_when_no_data(self):
        repo = self._make_repo()
        self.assertEqual(repo.find_all(), [])

    def test_find_running_returns_running_job(self):
        repo = self._make_repo()
        repo.save(self._make_job("PQ-001", "WAITING"))
        repo.save(self._make_job("PQ-002", "RUNNING", started_at="2026-05-08T09:05:00"))
        result = repo.find_running()
        self.assertIsNotNone(result)
        self.assertEqual(result.queue_id, "PQ-002")

    def test_find_running_returns_none_when_no_running_job(self):
        repo = self._make_repo()
        repo.save(self._make_job("PQ-001", "WAITING"))
        self.assertIsNone(repo.find_running())

    def test_find_waiting_returns_only_waiting_jobs(self):
        repo = self._make_repo()
        repo.save(self._make_job("PQ-001", "WAITING"))
        repo.save(self._make_job("PQ-002", "RUNNING", started_at="2026-05-08T09:05:00"))
        result = repo.find_waiting()
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].queue_id, "PQ-001")

    def test_find_waiting_returns_jobs_sorted_by_enqueued_at(self):
        repo = self._make_repo()
        repo.save(self._make_job("PQ-002", "WAITING", enqueued_at="2026-05-08T10:00:00"))
        repo.save(self._make_job("PQ-001", "WAITING", enqueued_at="2026-05-08T09:00:00"))
        repo.save(self._make_job("PQ-003", "WAITING", enqueued_at="2026-05-08T11:00:00"))
        result = repo.find_waiting()
        ids = [j.queue_id for j in result]
        self.assertEqual(ids, ["PQ-001", "PQ-002", "PQ-003"])

    def test_save_updates_existing_job_by_queue_id(self):
        repo = self._make_repo()
        repo.save(self._make_job("PQ-001", "WAITING"))
        updated = self._make_job("PQ-001", "RUNNING", started_at="2026-05-08T09:10:00")
        repo.save(updated)
        all_jobs = repo.find_all()
        self.assertEqual(len(all_jobs), 1)
        self.assertEqual(all_jobs[0].status, "RUNNING")


if __name__ == "__main__":
    unittest.main()
