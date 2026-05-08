from datetime import datetime


class MainView:
    def show_dashboard_and_menu(
        self,
        sample_count: int,
        total_stock: int,
        total_orders: int,
        producing_count: int,
    ) -> str:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print("=" * 60)
        print("  S-Semi 반도체 시료 생산주문관리 시스템")
        print(f"  현재 시각: {now}")
        print("=" * 60)
        print(f"  등록 시료: {sample_count:>3}종  |  총 재고: {total_stock:,} ea")
        print(f"  전체 주문: {total_orders:>3}건  |  생산라인 대기: {producing_count:>4}건")
        print("=" * 60)
        print("[1] 시료 관리")
        print("[2] 시료 주문")
        print("[3] 주문 승인/거절")
        print("[4] 모니터링")
        print("[5] 생산라인 조회")
        print("[6] 출고 처리")
        print("[0] 종료")
        print("=" * 60)
        return input("선택 > ").strip()
