from models.sample import Sample
from repositories.sample_repository import SampleRepository


class SampleController:
    def __init__(self, sample_repo: SampleRepository) -> None:
        self._repo = sample_repo

    def register_sample(
        self,
        name: str,
        avg_production_time: float,
        yield_rate: float,
        stock: int,
    ) -> Sample:
        if not name.strip():
            raise ValueError("시료명을 입력하세요.")
        if avg_production_time <= 0:
            raise ValueError("평균 생산시간은 0보다 커야 합니다.")
        if not (0.0 < yield_rate <= 1.0):
            raise ValueError("수율은 0.0 초과 1.0 이하여야 합니다.")
        if stock < 0:
            raise ValueError("재고는 0 이상이어야 합니다.")

        all_samples = self._repo.find_all()
        sample_id = f"S-{str(len(all_samples) + 1).zfill(3)}"
        sample = Sample(
            sample_id=sample_id,
            name=name.strip(),
            avg_production_time=avg_production_time,
            yield_rate=yield_rate,
            stock=stock,
        )
        self._repo.save(sample)
        return sample

    def get_all_samples(self) -> list[Sample]:
        return self._repo.find_all()

    def total_stock(self) -> int:
        return sum(s.stock for s in self._repo.find_all())

    def get_sample_by_id(self, sample_id: str) -> Sample | None:
        return self._repo.find_by_id(sample_id)

    def search_samples(self, keyword: str) -> list[Sample]:
        keyword_lower = keyword.strip().lower()
        return [
            s for s in self._repo.find_all()
            if keyword_lower in s.name.lower() or keyword_lower in s.sample_id.lower()
        ]
