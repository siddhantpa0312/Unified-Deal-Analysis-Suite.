"""Unified formatting helpers for Deal Analysis Suite."""

from __future__ import annotations

from typing import Optional


def format_currency(value: Optional[float], decimals: int = 1) -> str:
    if value is None:
        return "—"
    return f"${value:,.{decimals}f}M"


def format_currency_per_share(value: Optional[float]) -> str:
    if value is None:
        return "—"
    return f"${value:,.2f}"


def format_price(value: Optional[float]) -> str:
    if value is None:
        return "—"
    return f"${value:,.2f}"


def format_percent(
    value: Optional[float],
    decimals: int = 1,
    signed: bool = False,
) -> str:
    if value is None:
        return "—"
    if signed and value > 0:
        return f"+{value:,.{decimals}f}%"
    return f"{value:,.{decimals}f}%"


def format_multiple(value: Optional[float], decimals: int = 1) -> str:
    if value is None:
        return "—"
    return f"{value:,.{decimals}f}x"


def format_shares(value: Optional[float]) -> str:
    if value is None:
        return "—"
    return f"{value:,.1f}M"


def fmt_currency(value: float, decimals: int = 1) -> str:
    return f"${value:,.{decimals}f}M"


def fmt_pct(value: Optional[float], decimals: int = 1) -> str:
    if value is None:
        return "N/A"
    return f"{value:.{decimals}f}%"


def fmt_multiple(value: Optional[float], suffix: str = "x") -> str:
    if value is None:
        return "N/A"
    return f"{value:.1f}{suffix}"


def irr_color(irr: Optional[float]) -> str:
    if irr is None:
        return "#f5a623"
    return "#00d4aa" if irr >= 20 else "#ff4d4d"


def moic_color(moic: Optional[float]) -> str:
    if moic is None:
        return "#f5a623"
    return "#00d4aa" if moic >= 2.0 else "#ff4d4d"


def traffic_light(ok: bool | None) -> str:
    if ok is None:
        return "🟡"
    return "🟢" if ok else "🔴"
