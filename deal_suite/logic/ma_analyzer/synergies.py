"""Revenue and cost synergy calculations."""

from dataclasses import dataclass


@dataclass
class SynergyResult:
    after_tax_cost_synergies: float
    after_tax_revenue_synergies: float
    total_after_tax_synergies: float
    synergy_realization_pct: float


def calculate_synergies(
    pre_tax_cost_synergies: float,
    revenue_synergies: float,
    revenue_synergy_margin_pct: float,
    synergy_phase_in_pct: float,
    tax_rate_pct: float,
) -> SynergyResult:
    """Calculate after-tax synergies with phase-in adjustment."""
    realization = synergy_phase_in_pct / 100
    tax_rate = tax_rate_pct / 100
    margin = revenue_synergy_margin_pct / 100

    realized_cost = pre_tax_cost_synergies * realization
    realized_revenue = revenue_synergies * realization

    after_tax_cost = realized_cost * (1 - tax_rate)
    after_tax_revenue = realized_revenue * margin * (1 - tax_rate)

    return SynergyResult(
        after_tax_cost_synergies=after_tax_cost,
        after_tax_revenue_synergies=after_tax_revenue,
        total_after_tax_synergies=after_tax_cost + after_tax_revenue,
        synergy_realization_pct=synergy_phase_in_pct,
    )
