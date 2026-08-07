"""Core accretion/dilution EPS analysis."""

from __future__ import annotations

from dataclasses import dataclass

from logic.deal_structure import AcquirerFinancials, DealInputs, TargetFinancials
from logic.financing import calculate_financing
from logic.purchase_price import calculate_purchase_price
from logic.synergies import calculate_synergies


@dataclass
class EPSBridgeItem:
    label: str
    value: float
    measure: str  # "relative" for waterfall steps, "total" for endpoints


@dataclass
class EPSAnalysisResult:
    standalone_eps: float
    pro_forma_eps: float
    eps_change_dollar: float
    eps_change_pct: float
    is_accretive: bool
    is_dilutive: bool
    is_breakeven: bool
    pro_forma_net_income: float
    pro_forma_shares: float
    target_contribution_per_share: float
    financing_impact_per_share: float
    synergies_per_share: float
    amortization_per_share: float
    bridge_items: list[EPSBridgeItem]
    purchase_price: object
    financing: object
    synergies: object
    is_valid: bool
    validation_error: str | None


def _validate_inputs(acquirer: AcquirerFinancials) -> tuple[bool, str | None]:
    if acquirer.share_price <= 0:
        return False, "Acquirer share price must be greater than $0."
    if acquirer.shares_outstanding <= 0:
        return False, "Acquirer shares outstanding must be greater than 0."
    return True, None


def run_eps_analysis(
    acquirer: AcquirerFinancials,
    target: TargetFinancials,
    deal: DealInputs,
) -> EPSAnalysisResult:
    """Run full accretion/dilution analysis."""
    is_valid, error = _validate_inputs(acquirer)
    if not is_valid:
        return _empty_result(acquirer, error)

    purchase = calculate_purchase_price(
        target.share_price,
        target.shares_outstanding,
        target.eps,
        target.offer_premium_pct,
        deal.offer_price_override,
    )

    financing = calculate_financing(
        purchase.total_equity_value,
        deal.pct_stock,
        deal.pct_debt,
        acquirer.share_price,
    )

    if not financing.is_valid:
        return _empty_result(acquirer, financing.validation_error)

    synergies = calculate_synergies(
        deal.pre_tax_cost_synergies,
        deal.revenue_synergies,
        deal.revenue_synergy_margin_pct,
        deal.synergy_phase_in_pct,
        acquirer.tax_rate_pct,
    )

    tax_rate = acquirer.tax_rate_pct / 100
    standalone_eps = acquirer.eps

    # Pro forma net income
    after_tax_interest_expense = 0.0
    if financing.debt_portion > 0 and deal.debt_interest_rate_pct > 0:
        after_tax_interest_expense = (
            financing.debt_portion
            * (deal.debt_interest_rate_pct / 100)
            * (1 - tax_rate)
        )

    after_tax_interest_income_lost = 0.0
    cash_used = min(financing.cash_portion, acquirer.cash_on_hand)
    if cash_used > 0 and deal.cash_yield_pct > 0:
        after_tax_interest_income_lost = (
            cash_used * (deal.cash_yield_pct / 100) * (1 - tax_rate)
        )

    after_tax_amortization = deal.amortization_intangibles * (1 - tax_rate)

    pro_forma_net_income = (
        acquirer.net_income
        + target.net_income
        + synergies.after_tax_cost_synergies
        + synergies.after_tax_revenue_synergies
        - after_tax_interest_expense
        - after_tax_interest_income_lost
        - after_tax_amortization
    )

    pro_forma_shares = acquirer.shares_outstanding + financing.new_shares_issued

    if pro_forma_shares == 0:
        return _empty_result(acquirer, "Pro forma shares outstanding is zero.")

    pro_forma_eps = pro_forma_net_income / pro_forma_shares

    eps_change_dollar = pro_forma_eps - standalone_eps
    if standalone_eps != 0:
        eps_change_pct = (eps_change_dollar / standalone_eps) * 100
    else:
        eps_change_pct = 0.0 if eps_change_dollar == 0 else float("inf")

    # Per-share bridge components
    target_contribution = target.net_income / pro_forma_shares
    financing_impact = -(after_tax_interest_expense + after_tax_interest_income_lost) / pro_forma_shares
    synergies_impact = (
        synergies.after_tax_cost_synergies + synergies.after_tax_revenue_synergies
    ) / pro_forma_shares
    amortization_impact = -after_tax_amortization / pro_forma_shares

    bridge_items = [
        EPSBridgeItem("Acquirer Standalone EPS", standalone_eps, "total"),
        EPSBridgeItem("Target Income Contribution", target_contribution, "relative"),
        EPSBridgeItem("Financing Impact", financing_impact, "relative"),
        EPSBridgeItem("Synergies (After-Tax)", synergies_impact, "relative"),
        EPSBridgeItem("Amortization of Intangibles", amortization_impact, "relative"),
        EPSBridgeItem("Pro Forma EPS", pro_forma_eps, "total"),
    ]

    return EPSAnalysisResult(
        standalone_eps=standalone_eps,
        pro_forma_eps=pro_forma_eps,
        eps_change_dollar=eps_change_dollar,
        eps_change_pct=eps_change_pct,
        is_accretive=eps_change_dollar > 0,
        is_dilutive=eps_change_dollar < 0,
        is_breakeven=eps_change_dollar == 0,
        pro_forma_net_income=pro_forma_net_income,
        pro_forma_shares=pro_forma_shares,
        target_contribution_per_share=target_contribution,
        financing_impact_per_share=financing_impact,
        synergies_per_share=synergies_impact,
        amortization_per_share=amortization_impact,
        bridge_items=bridge_items,
        purchase_price=purchase,
        financing=financing,
        synergies=synergies,
        is_valid=True,
        validation_error=None,
    )


def _empty_result(acquirer: AcquirerFinancials, error: str | None) -> EPSAnalysisResult:
    eps = acquirer.eps if acquirer.shares_outstanding > 0 else 0.0
    return EPSAnalysisResult(
        standalone_eps=eps,
        pro_forma_eps=0.0,
        eps_change_dollar=0.0,
        eps_change_pct=0.0,
        is_accretive=False,
        is_dilutive=False,
        is_breakeven=True,
        pro_forma_net_income=0.0,
        pro_forma_shares=0.0,
        target_contribution_per_share=0.0,
        financing_impact_per_share=0.0,
        synergies_per_share=0.0,
        amortization_per_share=0.0,
        bridge_items=[],
        purchase_price=None,
        financing=None,
        synergies=None,
        is_valid=False,
        validation_error=error,
    )
