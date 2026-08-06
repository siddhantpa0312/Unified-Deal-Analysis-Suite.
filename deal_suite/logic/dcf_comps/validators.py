"""Input validation utilities."""

from typing import List, Optional, Tuple


def validate_wacc_vs_growth(wacc: float, terminal_growth: float) -> Optional[str]:
    """Return error message if WACC does not exceed terminal growth rate."""
    if wacc <= terminal_growth:
        return "WACC must exceed terminal growth rate for Gordon Growth model."
    return None


def validate_positive(value: float, field_name: str) -> Optional[str]:
    """Return error message if value is not positive."""
    if value is None or value <= 0:
        return f"{field_name} must be positive."
    return None


def validate_non_empty_tickers(tickers: List[str]) -> Optional[str]:
    """Return error message if ticker list is empty."""
    if not tickers:
        return "At least one peer ticker is required."
    return None


def parse_ticker_list(ticker_string: str) -> List[str]:
    """Parse comma-separated ticker string into uppercase list."""
    return [t.strip().upper() for t in ticker_string.split(",") if t.strip()]


def validate_dcf_inputs(
    shares_outstanding: float,
    current_price: float,
    wacc: float,
    terminal_growth: float,
    terminal_method: str,
) -> List[str]:
    """Validate DCF inputs and return list of error messages."""
    errors = []
    if shares_outstanding <= 0:
        errors.append("Shares outstanding must be positive.")
    if current_price <= 0:
        errors.append("Current share price must be positive.")
    if wacc <= 0:
        errors.append("WACC must be positive.")
    if terminal_method == "gordon_growth":
        err = validate_wacc_vs_growth(wacc, terminal_growth)
        if err:
            errors.append(err)
    return errors
