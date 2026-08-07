"""Deal structure dataclass combining all deal inputs."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AcquirerFinancials:
    net_income: float
    shares_outstanding: float
    share_price: float
    cash_on_hand: float
    cost_of_debt_pct: float
    tax_rate_pct: float

    @property
    def eps(self) -> float:
        if self.shares_outstanding == 0:
            return 0.0
        return self.net_income / self.shares_outstanding

    @property
    def market_cap(self) -> float:
        return self.share_price * self.shares_outstanding


@dataclass
class TargetFinancials:
    net_income: float
    shares_outstanding: float
    share_price: float
    offer_premium_pct: float

    @property
    def eps(self) -> float:
        if self.shares_outstanding == 0:
            return 0.0
        return self.net_income / self.shares_outstanding

    @property
    def market_cap(self) -> float:
        return self.share_price * self.shares_outstanding


@dataclass
class DealInputs:
    offer_price_override: float | None
    pct_stock: float
    pct_debt: float
    debt_interest_rate_pct: float
    cash_yield_pct: float
    pre_tax_cost_synergies: float
    revenue_synergies: float
    revenue_synergy_margin_pct: float
    synergy_phase_in_pct: float
    one_time_transaction_costs: float
    amortization_intangibles: float
