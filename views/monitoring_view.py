from models.sample import Sample


class MonitoringView:
    def show_monitoring(
        self,
        order_counts: dict,
        stock_status: list[dict],
    ) -> None:
        print("=" * 60)
        print("  [모니터링]")
        print("=" * 60)
        print("[주문 현황]")
        for status in ("RESERVED", "PRODUCING", "CONFIRMED", "RELEASED"):
            count = order_counts.get(status, 0)
            print(f"  {status:<12}: {count:>3}건")
        print("-" * 60)
        print("[재고 현황]")
        for item in stock_status:
            s: Sample = item["sample"]
            label: str = item["label"]
            print(f"  {s.sample_id:<8} {s.name:<22} 재고: {s.stock:>5} ea  [{label}]")
        print("=" * 60)
        input("계속하려면 Enter를 누르세요...")
