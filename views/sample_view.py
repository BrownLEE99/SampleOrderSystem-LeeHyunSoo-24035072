from models.sample import Sample

PAGE_SIZE = 10


class SampleView:
    def show_sample_menu(self) -> str:
        print("=" * 60)
        print("  [시료 관리]")
        print("=" * 60)
        print("[1] 시료 등록")
        print("[2] 시료 조회")
        print("[3] 시료 검색")
        print("[0] 돌아가기")
        return input("선택 > ").strip()

    def input_sample_data(self) -> dict:
        print("=" * 60)
        print("  [시료 등록]")
        print("=" * 60)
        name = input("시료명: ").strip()
        avg_time_str = input("평균 생산시간 (분/ea): ").strip()
        yield_str = input("수율 (예: 0.92): ").strip()
        stock_str = input("초기 재고 수량 (ea): ").strip()
        return {
            "name": name,
            "avg_production_time_str": avg_time_str,
            "yield_rate_str": yield_str,
            "stock_str": stock_str,
        }

    def show_samples(self, samples: list[Sample], page: int, total_pages: int) -> str:
        print("=" * 60)
        print(f"  [시료 목록]  (페이지 {page} / {total_pages})")
        print("=" * 60)
        print(f"  {'ID':<8} {'시료명':<22} {'생산시간':>10} {'수율':>7} {'재고':>8}")
        print("-" * 60)
        start = (page - 1) * PAGE_SIZE
        end = start + PAGE_SIZE
        for s in samples[start:end]:
            print(
                f"  {s.sample_id:<8} {s.name:<22} "
                f"{s.avg_production_time:>7.1f}분/ea "
                f"{s.yield_rate * 100:>5.1f}% "
                f"{s.stock:>6} ea"
            )
        print("=" * 60)
        nav = []
        if page < total_pages:
            nav.append("[N] 다음")
        if page > 1:
            nav.append("[P] 이전")
        nav.append("[0] 돌아가기")
        print("  " + "  ".join(nav))
        return input("선택 > ").strip().upper()

    def input_search_keyword(self) -> str:
        print("=" * 60)
        print("  [시료 검색]")
        print("=" * 60)
        return input("검색어 (시료명 또는 ID): ").strip()

    def show_search_result(self, samples: list[Sample]) -> None:
        if not samples:
            print("[오류] 검색 결과가 없습니다.")
            return
        print("=" * 60)
        print(f"  검색 결과: {len(samples)}건")
        print("-" * 60)
        for s in samples:
            print(f"  {s.sample_id}  {s.name}  재고: {s.stock} ea")
        print("=" * 60)

    def show_register_result(self, sample: Sample) -> None:
        print(f"[완료] 시료가 등록되었습니다. ID: {sample.sample_id} / {sample.name}")

    def show_error(self, message: str) -> None:
        print(f"[오류] {message}")
