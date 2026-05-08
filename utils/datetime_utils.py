from datetime import datetime


def now_str() -> str:
    return datetime.now().isoformat(timespec="seconds")


def parse_dt(s: str) -> datetime:
    return datetime.fromisoformat(s)
