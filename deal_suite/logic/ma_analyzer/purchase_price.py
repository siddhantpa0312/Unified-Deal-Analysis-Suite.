"""Purchase price and transaction value calculations."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PurchasePriceResult:
    offer_price_per_share: float
    offer_premium_pct: float
    total_equity_value: float
    implied_pe_multiple: float


def calculate_offer_price(
    target_share_price: float,
    offer_premium_pct: float,
    offer_price_override: float | None = None,
) -> float:
    """Calculate offer price from premium, or use manual override."""
    if offer_price_override is not None and offer_price_override > 0:
        return offer_price_override
    return target_share_price * (1 + offer_premium_pct / 100)


def calculate_purchase_price(
    target_share_price: float,
    target_shares: float,
    target_eps: float,
    offer_premium_pct: float,
    offer_price_override: float | None = None,
) -> PurchasePriceResult:
    """Compute offer price, total equity value, and implied P/E multiple."""
    offer_price = calculate_offer_price(
        target_share_price, offer_premium_pct, offer_price_override
    )
    total_equity_value = offer_price * target_shares

    if target_eps != 0:
        implied_pe = offer_price / target_eps
    else:
        implied_pe = float("inf") if offer_price > 0 else 0.0

    effective_premium = (
        ((offer_price / target_share_price) - 1) * 100
        if target_share_price > 0
        else 0.0
    )

    return PurchasePriceResult(
        offer_price_per_share=offer_price,
        offer_premium_pct=effective_premium,
        total_equity_value=total_equity_value,
        implied_pe_multiple=implied_pe,
    )
