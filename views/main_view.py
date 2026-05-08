from datetime import datetime
from views.color import C, SEP


class MainView:
    def show_dashboard_and_menu(
        self,
        sample_count: int,
        total_stock: int,
        total_orders: int,
        producing_count: int,
    ) -> str:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(SEP)
        print(f"  {C.BOLD}{C.BCYAN}S-Semi{C.RESET} {C.BOLD}반도체 시료 생산주문관리 시스템{C.RESET}")
        print(f"  {C.DIM}현재 시각: {now}{C.RESET}")
        print(SEP)
        pc_color = C.BMAGENTA if producing_count > 0 else C.DIM
        print(
            f"  등록 시료: {C.BYELLOW}{sample_count:>3}종{C.RESET}"
            f"  |  총 재고: {C.BWHITE}{total_stock:,} ea{C.RESET}"
        )
        print(
            f"  전체 주문: {C.BYELLOW}{total_orders:>3}건{C.RESET}"
            f"  |  생산라인 대기: {pc_color}{producing_count:>4}건{C.RESET}"
        )
        print(SEP)
        _MENU = [
            ("1", "시료 관리",      C.BYELLOW),
            ("2", "시료 주문",      C.BYELLOW),
            ("3", "주문 승인/거절", C.BYELLOW),
            ("4", "모니터링",       C.BYELLOW),
            ("5", "생산라인 조회",  C.BYELLOW),
            ("6", "출고 처리",      C.BYELLOW),
            ("0", "종료",           C.BRED),
        ]
        for num, label, color in _MENU:
            print(f"  {color}[{num}]{C.RESET}  {label}")
        print(SEP)
        return input(f"{C.YELLOW}선택 > {C.RESET}").strip()
