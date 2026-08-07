"""Display formatting helpers for the LBO model UI."""

from typing import Optional


def fmt_currency(value: Optional[float], decimals: int = 1) -> str:
    if value is None:
        return "N/A"
    return f"${value:,.{decimals}f}M"


def fmt_pct(value: Optional[float], decimals: int = 1) -> str:
    if value is None:
        return "N/A"
    return f"{value:.{decimals}f}%"


def fmt_multiple(value: Optional[float], decimals: int = 1) -> str:
    if value is None:
        return "N/A"
    return f"{value:.{decimals}f}x"


def irr_color(irr_pct: Optional[float]) -> str:
    """Return color for IRR display: green >20%, yellow 15-20%, red <15%."""
    if irr_pct is None:
        return "#888888"
    if irr_pct > 20:
        return "#28a745"
    if irr_pct >= 15:
        return "#ffc107"
    return "#dc3545"


def moic_color(moic: Optional[float]) -> str:
    """Return color for MOIC display: green >=2.0x, yellow 1.5-2.0x, red <1.5x."""
    if moic is None:
        return "#888888"
    if moic >= 2.0:
        return "#28a745"
    if moic >= 1.5:
        return "#ffc107"
    return "#dc3545"
