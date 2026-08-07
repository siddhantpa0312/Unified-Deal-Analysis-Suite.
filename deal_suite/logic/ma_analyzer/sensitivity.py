"""Sensitivity table generator for EPS accretion/dilution."""

from __future__ import annotations

import numpy as np

from logic.deal_structure import AcquirerFinancials, DealInputs, TargetFinancials
from logic.eps_analysis import run_eps_analysis


def generate_sensitivity_table(
    acquirer: AcquirerFinancials,
    target: TargetFinancials,
    deal: DealInputs,
    premium_range: list[float] | None = None,
    stock_range: list[float] | None = None,
) -> tuple[list[float], list[float], np.ndarray]:
    """
    Generate two-variable sensitivity: offer premium vs. % stock consideration.

    Returns (premium_labels, stock_labels, eps_change_pct_matrix).
    """
    if premium_range is None:
        premium_range = [10, 20, 30, 40, 50]
    if stock_range is None:
        stock_range = [0, 25, 50, 75, 100]

    matrix = np.zeros((len(premium_range), len(stock_range)))

    for i, premium in enumerate(premium_range):
        for j, stock_pct in enumerate(stock_range):
            modified_target = TargetFinancials(
                net_income=target.net_income,
                shares_outstanding=target.shares_outstanding,
                share_price=target.share_price,
                offer_premium_pct=premium,
            )
            modified_deal = DealInputs(
                offer_price_override=None,
                pct_stock=stock_pct,
                pct_debt=deal.pct_debt,
                debt_interest_rate_pct=deal.debt_interest_rate_pct,
                cash_yield_pct=deal.cash_yield_pct,
                pre_tax_cost_synergies=deal.pre_tax_cost_synergies,
                revenue_synergies=deal.revenue_synergies,
                revenue_synergy_margin_pct=deal.revenue_synergy_margin_pct,
                synergy_phase_in_pct=deal.synergy_phase_in_pct,
                one_time_transaction_costs=deal.one_time_transaction_costs,
                amortization_intangibles=deal.amortization_intangibles,
            )

            # Adjust cash/debt split: keep debt % constant, cash fills remainder
            result = run_eps_analysis(acquirer, modified_target, modified_deal)
            if result.is_valid and np.isfinite(result.eps_change_pct):
                matrix[i, j] = result.eps_change_pct
            else:
                matrix[i, j] = np.nan

    return premium_range, stock_range, matrix
