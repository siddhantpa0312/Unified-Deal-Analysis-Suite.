"""Terminal value calculations — Gordon Growth and Exit Multiple."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class TerminalValueResult:
    gordon_growth_tv: float
    exit_multiple_tv: float
    implied_growth_from_exit: Optional[float]
    selected_method: str
    selected_tv: float


def calculate_gordon_growth_tv(
    fcf_year5: float,
    terminal_growth: float,
    wacc: float,
) -> float:
    """
    Gordon Growth terminal value.

    TV = FCF_Y5 * (1 + g) / (WACC - g)
    """
    if wacc <= terminal_growth:
        raise ValueError("WACC must exceed terminal growth rate.")
    return fcf_year5 * (1 + terminal_growth) / (wacc - terminal_growth)


def calculate_exit_multiple_tv(
    ebitda_year5: float,
    exit_multiple: float,
) -> float:
    """Exit multiple terminal value: TV = EBITDA_Y5 * Exit Multiple."""
    return ebitda_year5 * exit_multiple


def implied_growth_rate(
    fcf_year5: float,
    terminal_value: float,
    wacc: float,
) -> Optional[float]:
    """
    Back-solve implied perpetual growth rate from exit multiple TV.

    g = (TV * WACC - FCF_Y5) / (TV + FCF_Y5)
    Derived from: TV = FCF_Y5 * (1+g) / (WACC - g)
    """
    if terminal_value <= 0 or fcf_year5 <= 0:
        return None
    denominator = terminal_value + fcf_year5
    if denominator == 0:
        return None
    return (terminal_value * wacc - fcf_year5) / denominator


def calculate_terminal_values(
    fcf_year5: float,
    ebitda_year5: float,
    terminal_growth: float,
    exit_multiple: float,
    wacc: float,
    selected_method: str = "gordon_growth",
) -> TerminalValueResult:
    """Calculate both terminal value methods and select one for main output."""
    gordon_tv = calculate_gordon_growth_tv(fcf_year5, terminal_growth, wacc)
    exit_tv = calculate_exit_multiple_tv(ebitda_year5, exit_multiple)
    implied_g = implied_growth_rate(fcf_year5, exit_tv, wacc)

    if selected_method == "exit_multiple":
        selected_tv = exit_tv
    else:
        selected_tv = gordon_tv

    return TerminalValueResult(
        gordon_growth_tv=gordon_tv,
        exit_multiple_tv=exit_tv,
        implied_growth_from_exit=implied_g,
        selected_method=selected_method,
        selected_tv=selected_tv,
    )
