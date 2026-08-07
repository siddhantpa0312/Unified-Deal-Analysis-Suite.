"""Number and display formatting utilities."""

from typing import Optional


def format_currency(value: float, decimals: int = 1, suffix: str = "M") -> str:
    """Format a value in millions as a currency string."""
    if value is None or (isinstance(value, float) and (value != value)):  # NaN check
        return "N/A"
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.{decimals}f}{suffix}"


def format_price(value: float, decimals: int = 2) -> str:
    """Format a share price."""
    if value is None or (isinstance(value, float) and (value != value)):
        return "N/A"
    return f"${value:,.{decimals}f}"


def format_percent(value: float, decimals: int = 1) -> str:
    """Format a percentage value."""
    if value is None or (isinstance(value, float) and (value != value)):
        return "N/A"
    return f"{value:,.{decimals}f}%"


def format_multiple(value: float, decimals: int = 1) -> str:
    """Format a valuation multiple (e.g. EV/EBITDA)."""
    if value is None or (isinstance(value, float) and (value != value)):
        return "N/A"
    return f"{value:,.{decimals}f}x"


def format_large_number(value: float) -> str:
    """Format large numbers with B/M suffix."""
    if value is None or (isinstance(value, float) and (value != value)):
        return "N/A"
    abs_val = abs(value)
    sign = "-" if value < 0 else ""
    if abs_val >= 1_000:
        return f"{sign}${abs_val / 1_000:,.1f}B"
    return f"{sign}${abs_val:,.0f}M"
