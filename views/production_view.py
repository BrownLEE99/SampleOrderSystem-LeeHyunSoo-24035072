class ProductionView:
    def show_production_status(self, status: dict) -> None:
        print("=" * 60)
        print("  [생산라인 조회]")
        print("=" * 60)

        running = status["running"]
        if running is None:
            print("  현재 생산 중인 작업이 없습니다.")
        else:
            job = running["job"]
            order = running["order"]
            sample = running["sample"]
            progress = running["progress"]
            est_end = running["estimated_end"]

            filled = int(progress / 5)
            bar = "█" * filled + "░" * (20 - filled)

            print("[현재 생산 중]")
            print(f"  주문번호  : {order.order_id}")
            print(f"  시료      : {sample.sample_id} / {sample.name}")
            print(f"  주문량    : {order.quantity} ea  |  부족분: {job.shortage} ea  |  실생산량: {job.actual_production_qty} ea")
            print(f"  진행률    : {bar}  {progress:.1f}%")
            print(f"  완료 예정 : {est_end}")

        waiting_list = status["waiting"]
        print("-" * 60)
        if not waiting_list:
            print("  대기 중인 작업이 없습니다.")
        else:
            print(f"[대기 목록]  ({len(waiting_list)}건)")
            for item in waiting_list:
                job = item["job"]
                order = item["order"]
                sample = item["sample"]
                est_end = item["estimated_end"]
                print(f"  #{item['rank']}  {order.order_id}  {sample.sample_id} / {sample.name}  {order.quantity} ea")
                print(f"       → 예상완료: {est_end}")

        print("=" * 60)
        input("계속하려면 Enter를 누르세요...")
