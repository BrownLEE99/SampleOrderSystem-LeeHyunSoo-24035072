from views.color import C, SEP, DASH

_PROGRESS_BAR_WIDTH = 20


class ProductionView:
    def show_production_status(self, status: dict) -> None:
        print(SEP)
        print(f"  {C.BOLD}{C.CYAN}[ 생산라인 조회 ]{C.RESET}")
        print(SEP)

        running = status["running"]
        if running is None:
            print(f"  {C.DIM}현재 생산 중인 작업이 없습니다.{C.RESET}")
        else:
            job     = running["job"]
            order   = running["order"]
            sample  = running["sample"]
            progress = running["progress"]
            est_end  = running["estimated_end"]

            filled = int(progress * _PROGRESS_BAR_WIDTH / 100)
            bar = (
                f"{C.CYAN}{'█' * filled}{C.RESET}"
                f"{C.DIM}{'░' * (_PROGRESS_BAR_WIDTH - filled)}{C.RESET}"
            )

            print(f"  {C.BOLD}{C.BMAGENTA}[ 현재 생산 중 ]{C.RESET}")
            print(DASH)
            print(f"  주문번호  : {C.BWHITE}{order.order_id}{C.RESET}")
            print(f"  시료      : {C.BYELLOW}{sample.sample_id}{C.RESET} / {sample.name}")
            print(
                f"  주문량    : {C.BYELLOW}{order.quantity} ea{C.RESET}"
                f"  |  부족분: {C.BRED}{job.shortage} ea{C.RESET}"
                f"  |  실생산량: {C.BGREEN}{job.actual_production_qty} ea{C.RESET}"
            )
            print(f"  진행률    : {bar}  {C.BCYAN}{progress:.1f}%{C.RESET}")
            print(f"  완료 예정 : {C.DIM}{est_end}{C.RESET}")

        waiting_list = status["waiting"]
        print(DASH)
        if not waiting_list:
            print(f"  {C.DIM}대기 중인 작업이 없습니다.{C.RESET}")
        else:
            print(f"  {C.BOLD}[ 대기 목록 ]{C.RESET}  {C.BYELLOW}{len(waiting_list)}건{C.RESET}")
            print(DASH)
            for item in waiting_list:
                job    = item["job"]
                order  = item["order"]
                sample = item["sample"]
                est_end = item["estimated_end"]
                print(
                    f"  {C.DIM}#{item['rank']}{C.RESET}  "
                    f"{C.BWHITE}{order.order_id}{C.RESET}  "
                    f"{C.BYELLOW}{sample.sample_id}{C.RESET} / {sample.name}  "
                    f"{C.BYELLOW}{order.quantity} ea{C.RESET}"
                )
                print(f"       {C.DIM}→ 예상완료: {est_end}{C.RESET}")

        print(SEP)
        input(f"{C.DIM}계속하려면 Enter를 누르세요...{C.RESET}")
