import unittest
from dataclasses import fields


class TestSample(unittest.TestCase):

    def test_sample_instantiates_with_all_fields(self):
        from models.sample import Sample
        s = Sample(
            sample_id="S-001",
            name="실리콘 웨이퍼-8인치",
            avg_production_time=0.5,
            yield_rate=0.92,
            stock=480,
        )
        self.assertEqual(s.sample_id, "S-001")
        self.assertEqual(s.name, "실리콘 웨이퍼-8인치")
        self.assertAlmostEqual(s.avg_production_time, 0.5)
        self.assertAlmostEqual(s.yield_rate, 0.92)
        self.assertEqual(s.stock, 480)

    def test_sample_field_types_are_correct(self):
        from models.sample import Sample
        field_map = {f.name: f.type for f in fields(Sample)}
        self.assertEqual(field_map["sample_id"], "str")
        self.assertEqual(field_map["name"], "str")
        self.assertEqual(field_map["avg_production_time"], "float")
        self.assertEqual(field_map["yield_rate"], "float")
        self.assertEqual(field_map["stock"], "int")

    def test_sample_is_mutable_dataclass(self):
        from models.sample import Sample
        s = Sample("S-002", "GaAs 웨이퍼", 1.0, 0.85, 100)
        s.stock = 50
        self.assertEqual(s.stock, 50)


class TestOrderStatus(unittest.TestCase):

    def test_order_status_has_five_values(self):
        from models.order import OrderStatus
        self.assertEqual(len(OrderStatus), 5)

    def test_order_status_reserved_value(self):
        from models.order import OrderStatus
        self.assertEqual(OrderStatus.RESERVED.value, "RESERVED")

    def test_order_status_rejected_value(self):
        from models.order import OrderStatus
        self.assertEqual(OrderStatus.REJECTED.value, "REJECTED")

    def test_order_status_producing_value(self):
        from models.order import OrderStatus
        self.assertEqual(OrderStatus.PRODUCING.value, "PRODUCING")

    def test_order_status_confirmed_value(self):
        from models.order import OrderStatus
        self.assertEqual(OrderStatus.CONFIRMED.value, "CONFIRMED")

    def test_order_status_released_value(self):
        from models.order import OrderStatus
        self.assertEqual(OrderStatus.RELEASED.value, "RELEASED")


class TestOrder(unittest.TestCase):

    def test_order_instantiates_with_all_fields(self):
        from models.order import Order
        o = Order(
            order_id="ORD-20260508-0001",
            sample_id="S-001",
            customer="삼성전자 파운드리",
            quantity=200,
            status="RESERVED",
            created_at="2026-05-08T09:32:15",
            updated_at="2026-05-08T09:32:15",
        )
        self.assertEqual(o.order_id, "ORD-20260508-0001")
        self.assertEqual(o.sample_id, "S-001")
        self.assertEqual(o.customer, "삼성전자 파운드리")
        self.assertEqual(o.quantity, 200)
        self.assertEqual(o.status, "RESERVED")
        self.assertEqual(o.created_at, "2026-05-08T09:32:15")
        self.assertEqual(o.updated_at, "2026-05-08T09:32:15")

    def test_order_status_field_stores_string_not_enum(self):
        from models.order import Order, OrderStatus
        o = Order("ORD-20260508-0002", "S-001", "고객A", 10,
                  OrderStatus.CONFIRMED.value, "2026-05-08T10:00:00", "2026-05-08T10:00:00")
        self.assertIsInstance(o.status, str)
        self.assertEqual(o.status, "CONFIRMED")

    def test_order_status_can_be_updated(self):
        from models.order import Order
        o = Order("ORD-20260508-0003", "S-002", "고객B", 50,
                  "RESERVED", "2026-05-08T11:00:00", "2026-05-08T11:00:00")
        o.status = "CONFIRMED"
        o.updated_at = "2026-05-08T12:00:00"
        self.assertEqual(o.status, "CONFIRMED")


class TestProductionJob(unittest.TestCase):

    def test_production_job_instantiates_with_started_at_none(self):
        from models.production_job import ProductionJob
        job = ProductionJob(
            queue_id="PQ-20260508-0001",
            order_id="ORD-20260508-0001",
            sample_id="S-001",
            shortage=170,
            actual_production_qty=206,
            total_production_time=103.0,
            enqueued_at="2026-05-08T09:35:00",
            started_at=None,
            status="WAITING",
        )
        self.assertEqual(job.queue_id, "PQ-20260508-0001")
        self.assertIsNone(job.started_at)
        self.assertEqual(job.status, "WAITING")

    def test_production_job_instantiates_with_started_at_set(self):
        from models.production_job import ProductionJob
        job = ProductionJob(
            queue_id="PQ-20260508-0002",
            order_id="ORD-20260508-0002",
            sample_id="S-003",
            shortage=50,
            actual_production_qty=62,
            total_production_time=31.0,
            enqueued_at="2026-05-08T10:00:00",
            started_at="2026-05-08T10:05:00",
            status="RUNNING",
        )
        self.assertEqual(job.started_at, "2026-05-08T10:05:00")
        self.assertEqual(job.status, "RUNNING")

    def test_production_job_started_at_can_transition_from_none_to_string(self):
        from models.production_job import ProductionJob
        job = ProductionJob("PQ-20260508-0003", "ORD-20260508-0003", "S-002",
                            100, 120, 60.0, "2026-05-08T09:00:00", None, "WAITING")
        job.started_at = "2026-05-08T09:10:00"
        job.status = "RUNNING"
        self.assertEqual(job.started_at, "2026-05-08T09:10:00")
        self.assertEqual(job.status, "RUNNING")

    def test_production_job_numeric_fields_are_correct(self):
        from models.production_job import ProductionJob
        job = ProductionJob("PQ-20260508-0004", "ORD-20260508-0004", "S-001",
                            170, 206, 165.0, "2026-05-08T09:00:00", None, "WAITING")
        self.assertEqual(job.shortage, 170)
        self.assertEqual(job.actual_production_qty, 206)
        self.assertAlmostEqual(job.total_production_time, 165.0)


class TestModelsInit(unittest.TestCase):

    def test_models_package_exports_sample(self):
        from models import Sample
        self.assertTrue(callable(Sample))

    def test_models_package_exports_order_and_status(self):
        from models import Order, OrderStatus
        self.assertTrue(callable(Order))
        self.assertEqual(OrderStatus.RESERVED.value, "RESERVED")

    def test_models_package_exports_production_job(self):
        from models import ProductionJob
        self.assertTrue(callable(ProductionJob))


if __name__ == "__main__":
    unittest.main()
