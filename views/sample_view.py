from models.sample import Sample
from views.color import C, SEP, DASH, ok, err

PAGE_SIZE = 10


class SampleView:
    def show_sample_menu(self) -> str:
        print(SEP)
        print(f"  {C.BOLD}{C.CYAN}[ 시료 관리 ]{C.RESET}")
        print(SEP)
        print(f"  {C.BYELLOW}[1]{C.RESET}  시료 등록")
        print(f"  {C.BYELLOW}[2]{C.RESET}  시료 조회")
        print(f"  {C.BYELLOW}[3]{C.RESET}  시료 검색")
        print(f"  {C.BRED}[0]{C.RESET}  돌아가기")
        return input(f"{C.YELLOW}선택 > {C.RESET}").strip()

    def input_sample_data(self) -> dict:
        print(SEP)
        print(f"  {C.BOLD}{C.CYAN}[ 시료 등록 ]{C.RESET}")
        print(SEP)
        name         = input(f"  {C.BWHITE}시료명{C.RESET}                : ").strip()
        avg_time_str = input(f"  {C.BWHITE}평균 생산시간{C.RESET} (분/ea)  : ").strip()
        yield_str    = input(f"  {C.BWHITE}수율{C.RESET} (예: 0.92)       : ").strip()
        stock_str    = input(f"  {C.BWHITE}초기 재고 수량{C.RESET} (ea)   : ").strip()
        return {
            "name": name,
            "avg_production_time_str": avg_time_str,
            "yield_rate_str": yield_str,
            "stock_str": stock_str,
        }

    def show_samples(self, samples: list[Sample], page: int, total_pages: int) -> str:
        print(SEP)
        print(
            f"  {C.BOLD}{C.CYAN}[ 시료 목록 ]{C.RESET}"
            f"  {C.DIM}페이지 {page} / {total_pages}{C.RESET}"
        )
        print(SEP)
        print(
            f"  {C.DIM}{'ID':<8} {'시료명':<22} {'생산시간':>10} {'수율':>7} {'재고':>8}{C.RESET}"
        )
        print(DASH)
        start = (page - 1) * PAGE_SIZE
        for s in samples[start:start + PAGE_SIZE]:
            stock_color = C.BGREEN if s.stock > 0 else C.BRED
            print(
                f"  {C.BYELLOW}{s.sample_id:<8}{C.RESET} {s.name:<22}"
                f" {C.DIM}{s.avg_production_time:>7.1f}분/ea"
                f" {s.yield_rate * 100:>5.1f}%{C.RESET}"
                f" {stock_color}{s.stock:>6} ea{C.RESET}"
            )
        print(SEP)
        nav = []
        if page < total_pages:
            nav.append(f"{C.BYELLOW}[N]{C.RESET} 다음")
        if page > 1:
            nav.append(f"{C.BYELLOW}[P]{C.RESET} 이전")
        nav.append(f"{C.BRED}[0]{C.RESET} 돌아가기")
        print("  " + "  ".join(nav))
        return input(f"{C.YELLOW}선택 > {C.RESET}").strip().upper()

    def input_search_keyword(self) -> str:
        print(SEP)
        print(f"  {C.BOLD}{C.CYAN}[ 시료 검색 ]{C.RESET}")
        print(SEP)
        return input(f"  검색어 (시료명 또는 ID): ").strip()

    def show_search_result(self, samples: list[Sample]) -> None:
        if not samples:
            print(err("검색 결과가 없습니다."))
            return
        print(SEP)
        print(f"  검색 결과: {C.BYELLOW}{len(samples)}건{C.RESET}")
        print(DASH)
        for s in samples:
            stock_color = C.BGREEN if s.stock > 0 else C.BRED
            print(
                f"  {C.BYELLOW}{s.sample_id}{C.RESET}  {s.name}"
                f"  재고: {stock_color}{s.stock} ea{C.RESET}"
            )
        print(SEP)

    def show_register_result(self, sample: Sample) -> None:
        print(ok(f"시료가 등록되었습니다.  ID: {C.BYELLOW}{sample.sample_id}{C.RESET} / {sample.name}"))

    def show_error(self, message: str) -> None:
        print(err(message))
