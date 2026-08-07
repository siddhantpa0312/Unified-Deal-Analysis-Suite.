"""Exit assumptions and proceeds calculations."""


def compute_exit(
    exit_year: int,
    exit_multiple: float,
    exit_ebitda: float,
    remaining_debt: float,
    exit_fees_pct: float,
) -> dict:
    """Compute exit enterprise value and net equity proceeds."""
    exit_enterprise_value = exit_ebitda * exit_multiple
    gross_equity_proceeds = exit_enterprise_value - remaining_debt
    exit_fees = exit_enterprise_value * (exit_fees_pct / 100.0)
    net_equity_proceeds = gross_equity_proceeds - exit_fees
    exit_leverage = remaining_debt / exit_ebitda if exit_ebitda > 0 else 0.0

    return {
        "exit_year": exit_year,
        "exit_multiple": exit_multiple,
        "exit_ebitda": exit_ebitda,
        "exit_enterprise_value": exit_enterprise_value,
        "remaining_debt": remaining_debt,
        "gross_equity_proceeds": gross_equity_proceeds,
        "exit_fees_pct": exit_fees_pct,
        "exit_fees": exit_fees,
        "net_equity_proceeds": net_equity_proceeds,
        "exit_leverage": exit_leverage,
    }
