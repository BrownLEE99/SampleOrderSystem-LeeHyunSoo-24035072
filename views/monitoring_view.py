from models.sample import Sample
from views.color import C, SEP, DASH, badge, stock_badge


class MonitoringView:
    def show_monitoring(
        self,
        order_counts: dict,
        stock_status: list[dict],
    ) -> None:
        print(SEP)
        print(f"  {C.BOLD}{C.CYAN}[ 모니터링 ]{C.RESET}")
        print(SEP)

        print(f"  {C.BOLD}주문 현황{C.RESET}")
        print(DASH)
        for status in ("RESERVED", "PRODUCING", "CONFIRMED", "RELEASED"):
            count = order_counts.get(status, 0)
            count_color = C.BYELLOW if count > 0 else C.DIM
            print(f"  {badge(status):<30}  {count_color}{count:>3}건{C.RESET}")

        print(DASH)
        print(f"  {C.BOLD}재고 현황{C.RESET}")
        print(DASH)
        if not stock_status:
            print(f"  {C.DIM}등록된 시료가 없습니다.{C.RESET}")
        for item in stock_status:
            s: Sample = item["sample"]
            label: str = item["label"]
            stock_color = (
                C.BGREEN  if label == "여유" else
                C.BYELLOW if label == "부족" else
                C.BRED
            )
            print(
                f"  {C.BYELLOW}{s.sample_id:<8}{C.RESET} {s.name:<22}"
                f"  재고: {stock_color}{s.stock:>5} ea{C.RESET}"
                f"  {stock_badge(label)}"
            )

        print(SEP)
        input(f"{C.DIM}계속하려면 Enter를 누르세요...{C.RESET}")
