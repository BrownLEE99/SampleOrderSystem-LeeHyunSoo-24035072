import os
import sys

if sys.platform == "win32":
    os.system("")  # Windows 콘솔 ANSI 처리 활성화


class C:
    RESET    = "\033[0m"
    BOLD     = "\033[1m"
    DIM      = "\033[2m"
    RED      = "\033[31m"
    GREEN    = "\033[32m"
    YELLOW   = "\033[33m"
    CYAN     = "\033[36m"
    BRED     = "\033[91m"
    BGREEN   = "\033[92m"
    BYELLOW  = "\033[93m"
    BCYAN    = "\033[96m"
    BWHITE   = "\033[97m"
    MAGENTA  = "\033[35m"
    BMAGENTA = "\033[95m"


SEP  = C.DIM + "=" * 60 + C.RESET
DASH = C.DIM + "-" * 60 + C.RESET

_STATUS_COLORS: dict[str, str] = {
    "RESERVED":  C.BYELLOW,
    "PRODUCING": C.BMAGENTA,
    "CONFIRMED": C.BCYAN,
    "RELEASED":  C.BGREEN,
    "REJECTED":  C.DIM,
}

_STOCK_COLORS: dict[str, str] = {
    "여유": C.BGREEN,
    "부족": C.BYELLOW,
    "고갈": C.BRED,
}


def badge(status: str) -> str:
    color = _STATUS_COLORS.get(status, C.RESET)
    return f"{color}[{status}]{C.RESET}"


def stock_badge(label: str) -> str:
    color = _STOCK_COLORS.get(label, C.RESET)
    return f"{color}[{label}]{C.RESET}"


def ok(msg: str) -> str:
    return f"{C.BGREEN}[완료]{C.RESET} {msg}"


def err(msg: str) -> str:
    return f"{C.BRED}[오류]{C.RESET} {msg}"
