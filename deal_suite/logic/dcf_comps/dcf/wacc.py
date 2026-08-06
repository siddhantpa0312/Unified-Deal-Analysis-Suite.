"""WACC calculator with unlevered beta back-calculation."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class WACCResult:
    risk_free_rate: float
    equity_risk_premium: float
    beta: float
    pre_tax_cost_of_debt: float
    tax_rate: float
    debt_weight: float
    equity_weight: float
    cost_of_equity: float
    after_tax_cost_of_debt: float
    wacc: float
    unlevered_beta: float


def calculate_wacc(
    risk_free_rate: float,
    equity_risk_premium: float,
    beta: float,
    pre_tax_cost_of_debt: float,
    tax_rate: float,
    debt_weight: float,
) -> WACCResult:
    """
    Calculate WACC and unlevered beta.

    Ke  = Rf + Beta * ERP
    Kd  = Pre-Tax Cost of Debt * (1 - Tax Rate)
    WACC = (E/V * Ke) + (D/V * Kd)
    Unlevered Beta = Levered Beta / (1 + (1 - Tax Rate) * D/E)
    """
    equity_weight = 1 - debt_weight
    cost_of_equity = risk_free_rate + beta * equity_risk_premium
    after_tax_cost_of_debt = pre_tax_cost_of_debt * (1 - tax_rate)
    wacc = equity_weight * cost_of_equity + debt_weight * after_tax_cost_of_debt

    # Unlevered beta
    if equity_weight > 0 and debt_weight > 0:
        de_ratio = debt_weight / equity_weight
        unlevered_beta = beta / (1 + (1 - tax_rate) * de_ratio)
    else:
        unlevered_beta = beta

    return WACCResult(
        risk_free_rate=risk_free_rate,
        equity_risk_premium=equity_risk_premium,
        beta=beta,
        pre_tax_cost_of_debt=pre_tax_cost_of_debt,
        tax_rate=tax_rate,
        debt_weight=debt_weight,
        equity_weight=equity_weight,
        cost_of_equity=cost_of_equity,
        after_tax_cost_of_debt=after_tax_cost_of_debt,
        wacc=wacc,
        unlevered_beta=unlevered_beta,
    )
