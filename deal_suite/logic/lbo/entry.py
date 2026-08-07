"""Entry assumptions and purchase price calculations."""


def compute_entry(
    ltm_ebitda: float,
    entry_multiple: float,
    existing_net_debt: float,
    transaction_fees_pct: float,
) -> dict:
    """Compute enterprise value, equity purchase price, and total uses of funds."""
    enterprise_value = ltm_ebitda * entry_multiple
    transaction_fees = enterprise_value * (transaction_fees_pct / 100.0)
    total_uses = enterprise_value + transaction_fees
    equity_purchase_price = enterprise_value - existing_net_debt

    return {
        "ltm_ebitda": ltm_ebitda,
        "entry_multiple": entry_multiple,
        "enterprise_value": enterprise_value,
        "existing_net_debt": existing_net_debt,
        "equity_purchase_price": equity_purchase_price,
        "transaction_fees_pct": transaction_fees_pct,
        "transaction_fees": transaction_fees,
        "total_uses": total_uses,
    }


def compute_sources(
    revolver: float,
    term_loan_b: float,
    senior_notes: float,
    mezzanine: float,
    total_uses: float,
    ltm_ebitda: float,
) -> dict:
    """Compute debt stack sources and sponsor equity contribution."""
    total_debt = revolver + term_loan_b + senior_notes + mezzanine
    sponsor_equity = total_uses - total_debt
    equity_pct = (sponsor_equity / total_uses * 100.0) if total_uses > 0 else 0.0
    leverage = total_debt / ltm_ebitda if ltm_ebitda > 0 else 0.0

    return {
        "revolver": revolver,
        "term_loan_b": term_loan_b,
        "senior_notes": senior_notes,
        "mezzanine": mezzanine,
        "total_debt": total_debt,
        "sponsor_equity": sponsor_equity,
        "equity_pct": equity_pct,
        "leverage": leverage,
        "sources_balanced": abs(total_debt + sponsor_equity - total_uses) < 0.01,
    }
