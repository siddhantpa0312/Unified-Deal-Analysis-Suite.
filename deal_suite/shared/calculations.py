"""Cross-model calculations for Deal Summary."""

from __future__ import annotations

from dataclasses import fields, is_dataclass, replace


def _replace_dataclass(obj, **kwargs):
    if is_dataclass(obj):
        valid = {f.name for f in fields(obj)}
        filtered = {k: v for k, v in kwargs.items() if k in valid}
        return replace(obj, **filtered)
    return obj


def compute_breakeven_offer_price(acquirer, target, deal, run_eps_analysis):
    """Binary search for offer price where EPS accretion = 0%."""
    lo = max(target.share_price * 0.25, 0.01)
    hi = target.share_price * 4.0
    best = None

    for _ in range(60):
        mid = (lo + hi) / 2
        modified_deal = _replace_dataclass(deal, offer_price_override=mid)
        result = run_eps_analysis(acquirer, target, modified_deal)
        if not result.is_valid:
            return None
        if abs(result.eps_change_pct) < 0.05:
            best = mid
            break
        if result.eps_change_pct > 0:
            lo = mid
        else:
            hi = mid
        best = mid
    return best


def compute_max_entry_multiple(
    ltm_ebitda: float,
    existing_net_debt: float,
    transaction_fees_pct: float,
    exit_year: int,
    exit_multiple: float,
    exit_fees_pct: float,
    debt_params: dict,
    operating_params: dict,
    hurdle_irr: float = 20.0,
) -> float | None:
    """Highest entry multiple that still clears the IRR hurdle."""
    from logic.lbo.entry import compute_entry, compute_sources
    from logic.lbo.cash_flow import run_projection
    from logic.lbo.exit import compute_exit
    from logic.lbo.returns import compute_returns

    def _irr_at_entry(entry_mult: float) -> float | None:
        entry = compute_entry(ltm_ebitda, entry_mult, existing_net_debt, transaction_fees_pct)
        sources = compute_sources(
            debt_params["revolver"],
            debt_params["term_loan_b"],
            debt_params["senior_notes"],
            debt_params["mezzanine"],
            entry["total_uses"],
            ltm_ebitda,
        )
        projection = run_projection(**operating_params, **debt_params, years=5)
        income_df = projection["income_statement"]
        exit_ebitda = income_df[income_df["year"] == exit_year]["ebitda"].iloc[0]
        remaining_debt = projection["debt_schedule"]["total_debt_by_year"][exit_year - 1]
        exit_result = compute_exit(
            exit_year=exit_year,
            exit_multiple=exit_multiple,
            exit_ebitda=exit_ebitda,
            remaining_debt=remaining_debt,
            exit_fees_pct=exit_fees_pct,
        )
        returns = compute_returns(
            sponsor_equity=sources["sponsor_equity"],
            net_equity_proceeds=exit_result["net_equity_proceeds"],
            exit_year=exit_year,
        )
        if not returns["irr_valid"] or returns["irr_pct"] is None:
            return None
        return returns["irr_pct"]

    lo, hi = 1.0, 25.0
    if (_irr_at_entry(lo) or 0) < hurdle_irr:
        return None

    best = lo
    for _ in range(40):
        mid = (lo + hi) / 2
        irr = _irr_at_entry(mid)
        if irr is not None and irr >= hurdle_irr:
            best = mid
            lo = mid
        else:
            hi = mid
    return round(best, 2)


def lbo_max_price_from_multiple(
    max_entry_multiple: float | None,
    ltm_ebitda: float,
    net_debt: float,
    shares_outstanding: float | None,
) -> float | None:
    """Convert LBO max entry multiple to implied share price."""
    if max_entry_multiple is None or not shares_outstanding:
        return None
    entry_ev = ltm_ebitda * max_entry_multiple
    equity = entry_ev - net_debt
    if equity <= 0:
        return None
    return equity / shares_outstanding
