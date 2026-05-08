from dataclasses import asdict
from models.production_job import ProductionJob, ProductionJobStatus
from repositories.base_repository import BaseRepository


class ProductionRepository(BaseRepository):
    def __init__(self) -> None:
        super().__init__("data/production_queue.json")

    def find_all(self) -> list[ProductionJob]:
        return [ProductionJob(**d) for d in self._load()]

    def find_running(self) -> ProductionJob | None:
        for d in self._load():
            if d["status"] == ProductionJobStatus.RUNNING:
                return ProductionJob(**d)
        return None

    def find_waiting(self) -> list[ProductionJob]:
        waiting = [ProductionJob(**d) for d in self._load() if d["status"] == ProductionJobStatus.WAITING]
        return sorted(waiting, key=lambda j: j.enqueued_at)

    def save(self, job: ProductionJob) -> None:
        data = self._load()
        for i, d in enumerate(data):
            if d["queue_id"] == job.queue_id:
                data[i] = asdict(job)
                self._save(data)
                return
        data.append(asdict(job))
        self._save(data)
