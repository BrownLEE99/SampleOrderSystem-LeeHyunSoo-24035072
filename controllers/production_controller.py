from datetime import datetime, timedelta
from models.order import OrderStatus
from models.production_job import ProductionJob, ProductionJobStatus
from repositories.order_repository import OrderRepository
from repositories.sample_repository import SampleRepository
from repositories.production_repository import ProductionRepository


class ProductionController:
    def __init__(
        self,
        production_repo: ProductionRepository,
        order_repo: OrderRepository,
        sample_repo: SampleRepository,
    ) -> None:
        self._production_repo = production_repo
        self._order_repo = order_repo
        self._sample_repo = sample_repo

    def tick(self) -> list:
        completed_orders = []
        running = self._production_repo.find_running()

        if running is None:
            self._start_next_waiting()
            return completed_orders

        started_at = datetime.fromisoformat(running.started_at)
        elapsed = (datetime.now() - started_at).total_seconds() / 60

        if elapsed >= running.total_production_time:
            self._complete_job(running)
            completed_orders.append(running.order_id)
            self._start_next_waiting()

        return completed_orders

    def _complete_job(self, job: ProductionJob) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        order = self._order_repo.find_by_id(job.order_id)
        sample = self._sample_repo.find_by_id(job.sample_id)

        sample.stock += job.actual_production_qty - order.quantity
        self._sample_repo.save(sample)

        order.status = OrderStatus.CONFIRMED.value
        order.updated_at = now
        self._order_repo.save(order)

        job.status = ProductionJobStatus.DONE
        self._production_repo.save(job)

    def _start_next_waiting(self) -> None:
        waiting = self._production_repo.find_waiting()
        if not waiting:
            return
        next_job = waiting[0]
        next_job.status = ProductionJobStatus.RUNNING
        next_job.started_at = datetime.now().isoformat(timespec="seconds")
        self._production_repo.save(next_job)

    def get_production_status(self) -> dict:
        running = self._production_repo.find_running()
        waiting = self._production_repo.find_waiting()

        running_info = None
        if running is not None:
            started_at = datetime.fromisoformat(running.started_at)
            elapsed = (datetime.now() - started_at).total_seconds() / 60
            progress = min(elapsed / running.total_production_time * 100, 100.0)
            remaining = max(running.total_production_time - elapsed, 0)
            estimated_end = datetime.now() + timedelta(minutes=remaining)
            order = self._order_repo.find_by_id(running.order_id)
            sample = self._sample_repo.find_by_id(running.sample_id)
            running_info = {
                "job": running,
                "order": order,
                "sample": sample,
                "progress": round(progress, 1),
                "estimated_end": estimated_end.strftime("%Y-%m-%d %H:%M:%S"),
            }

        waiting_info = []
        cumulative_minutes = 0.0
        if running is not None:
            started_at = datetime.fromisoformat(running.started_at)
            elapsed = (datetime.now() - started_at).total_seconds() / 60
            cumulative_minutes = max(running.total_production_time - elapsed, 0)

        for i, job in enumerate(waiting):
            cumulative_minutes += job.total_production_time
            est_end = datetime.now() + timedelta(minutes=cumulative_minutes)
            order = self._order_repo.find_by_id(job.order_id)
            sample = self._sample_repo.find_by_id(job.sample_id)
            waiting_info.append({
                "rank": i + 1,
                "job": job,
                "order": order,
                "sample": sample,
                "estimated_end": est_end.strftime("%Y-%m-%d %H:%M:%S"),
            })

        return {"running": running_info, "waiting": waiting_info}
