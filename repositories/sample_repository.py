from dataclasses import asdict
from models.sample import Sample
from repositories.base_repository import BaseRepository


class SampleRepository(BaseRepository):
    def __init__(self) -> None:
        super().__init__("data/samples.json")

    def find_all(self) -> list[Sample]:
        return [Sample(**d) for d in self._load()]

    def find_by_id(self, sample_id: str) -> Sample | None:
        for d in self._load():
            if d["sample_id"] == sample_id:
                return Sample(**d)
        return None

    def save(self, sample: Sample) -> None:
        data = self._load()
        for i, d in enumerate(data):
            if d["sample_id"] == sample.sample_id:
                data[i] = asdict(sample)
                self._save(data)
                return
        data.append(asdict(sample))
        self._save(data)
