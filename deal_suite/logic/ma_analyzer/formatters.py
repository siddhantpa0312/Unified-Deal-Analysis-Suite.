"""Currency and percentage formatting helpers."""


def format_currency(value: float, decimals: int = 1) -> str:
    """Format a value in millions as a currency string."""
    if value is None or not isinstance(value, (int, float)):
        return "N/A"
    if abs(value) >= 1_000:
        return f"${value:,.{decimals}f}M"
    return f"${value:,.{decimals}f}M"


def format_currency_per_share(value: float, decimals: int = 2) -> str:
    """Format a per-share dollar amount."""
    if value is None or not isinstance(value, (int, float)):
        return "N/A"
    return f"${value:,.{decimals}f}"


def format_pct(value: float, decimals: int = 1, signed: bool = False) -> str:
    """Format a percentage value."""
    if value is None or not isinstance(value, (int, float)):
        return "N/A"
    if not np_isfinite(value):
        return "N/A"
    if signed and value > 0:
        return f"+{value:,.{decimals}f}%"
    if signed and value < 0:
        return f"{value:,.{decimals}f}%"
    return f"{value:,.{decimals}f}%"


def format_multiple(value: float, decimals: int = 1) -> str:
    """Format an implied multiple (e.g., P/E)."""
    if value is None or not isinstance(value, (int, float)):
        return "N/A"
    if not np_isfinite(value):
        return "N/M"
    return f"{value:,.{decimals}f}x"


def format_shares(value: float, decimals: int = 1) -> str:
    """Format share count in millions."""
    if value is None or not isinstance(value, (int, float)):
        return "N/A"
    return f"{value:,.{decimals}f}M"


def np_isfinite(value: float) -> bool:
    """Check if value is finite without importing numpy in callers."""
    import math
    return math.isfinite(value)
