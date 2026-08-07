"""Financing mix calculations: cash, stock, and debt."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class FinancingResult:
    pct_stock: float
    pct_cash: float
    pct_debt: float
    stock_portion: float
    cash_portion: float
    debt_portion: float
    new_shares_issued: float
    is_valid: bool
    validation_error: str | None


def validate_financing_mix(pct_stock: float, pct_debt: float) -> tuple[bool, str | None]:
    """Ensure stock + debt does not exceed 100%."""
    if pct_stock < 0 or pct_debt < 0:
        return False, "Financing percentages cannot be negative."
    if pct_stock + pct_debt > 100:
        return (
            False,
            f"Stock ({pct_stock:.0f}%) + Debt ({pct_debt:.0f}%) exceeds 100%. "
            "Adjust sliders so the mix totals 100%.",
        )
    return True, None


def calculate_financing(
    total_transaction_value: float,
    pct_stock: float,
    pct_debt: float,
    acquirer_share_price: float,
) -> FinancingResult:
    """Calculate financing portions and new shares issued."""
    is_valid, error = validate_financing_mix(pct_stock, pct_debt)
    pct_cash = 100 - pct_stock - pct_debt

    stock_portion = total_transaction_value * (pct_stock / 100)
    debt_portion = total_transaction_value * (pct_debt / 100)
    cash_portion = total_transaction_value * (pct_cash / 100)

    if acquirer_share_price > 0 and pct_stock > 0:
        new_shares = stock_portion / acquirer_share_price
    else:
        new_shares = 0.0

    return FinancingResult(
        pct_stock=pct_stock,
        pct_cash=pct_cash,
        pct_debt=pct_debt,
        stock_portion=stock_portion,
        cash_portion=cash_portion,
        debt_portion=debt_portion,
        new_shares_issued=new_shares,
        is_valid=is_valid,
        validation_error=error,
    )
