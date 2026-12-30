"""Numbers, times and coins as short text. Plain Python."""

from __future__ import annotations

import math
import time


__all__ = [
    "address",
    "ago",
    "amount",
    "clock",
    "milliseconds",
    "percent",
    "price",
    "since_launch",
    "ticker",
]


def amount(x: float, digits: int = 2) -> str:
    """``0.042``, ``12.3``, ``4.5K``, ``1.2M``."""
    for unit, size in (("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs(x) >= size:
            return f"{x / size:.1f}{unit}"
    if abs(x) >= 100:
        return f"{x:.0f}"
    if abs(x) >= 1:
        return f"{x:.{digits}f}"
    if abs(x) >= 0.001:
        return f"{x:.3g}"
    return "<0.001" if x else "0"


def price(x: float) -> str:
    """The price of a coin, tiny as it is: ``2.8e-8``."""
    return f"{x:.2e}".replace("e-0", "e-") if x else "-"


def ago(seconds: float) -> str:
    """A length of time in its biggest unit: ``4s``, ``12m``, ``3h``, ``2d``."""
    for unit, size in (("d", 86400), ("h", 3600), ("m", 60)):
        if seconds >= size:
            return f"{seconds // size:.0f}{unit}"
    return f"{max(0, seconds):.0f}s"


def clock(at: float, form: str = "%H:%M:%S") -> str:
    """A unix time on the clock of this machine."""
    return time.strftime(form, time.localtime(at))


def milliseconds(at: float) -> int | None:
    """A unix time as a relative time cell takes it, ``None`` for one that isn't known."""
    return int(at * 1000) or None


def percent(x: float) -> str:
    """A share of one: ``42%``."""
    return f"{100 * x:.0f}%"


def since_launch(cap: float, first: float) -> str:
    """How a market cap moved: ``▲ 3.2x``, ``▲ 40%``, ``▼ 12%``, ``0%``."""
    by = cap / first - 1 if first else 0.0
    if not math.isfinite(by) or abs(by) < 0.005:
        return "0%"
    if by >= 1:
        return f"▲ {by + 1:.1f}x"
    return f"{'▲' if by > 0 else '▼'} {percent(abs(by))}"


def address(key: str) -> str:
    """An address by its ends: ``3kth..9Ppx``."""
    return f"{key[:4]}..{key[-4:]}" if key else "-"


def ticker(coin: dict) -> str:
    """What a coin is called in a table: its symbol, or the start of its mint while it has none."""
    return coin["symbol"] or f"{coin['mint'][:6]}…"
