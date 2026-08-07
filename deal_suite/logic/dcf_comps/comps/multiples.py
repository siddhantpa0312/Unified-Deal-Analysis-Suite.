"""Valuation multiples calculations for comps analysis."""

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd


def calculate_multiples(company_data: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate all valuation multiples for a single company."""
    price = company_data.get("price", 0)
    shares = company_data.get("shares_outstanding", 0)
    market_cap = company_data.get("market_cap", 0)
    total_debt = company_data.get("total_debt", 0)
    cash = company_data.get("cash", 0)
    revenue = company_data.get("revenue", 0)
    ebitda = company_data.get("ebitda", 0)
    net_income = company_data.get("net_income", 0)
    eps = company_data.get("eps", 0)
    bvps = company_data.get("book_value_per_share")
    prior_revenue = company_data.get("prior_revenue", 0)
    warnings = list(company_data.get("warnings", []))

    # Recalculate market cap if needed
    if market_cap == 0 and price and shares:
        market_cap = price * shares / 1e6

    net_debt = total_debt - cash
    ev = market_cap + net_debt

    ev_revenue = ev / revenue if revenue and revenue > 0 else np.nan
    ev_ebitda = np.nan
    if ebitda and ebitda > 0:
        ev_ebitda = ev / ebitda
    elif ebitda and ebitda <= 0:
        warnings.append(f"{company_data.get('ticker')}: Negative EBITDA — EV/EBITDA excluded.")

    pe = price / eps if eps and eps > 0 else np.nan
    pb = price / bvps if bvps and bvps > 0 else np.nan

    rev_growth = np.nan
    if prior_revenue and prior_revenue > 0 and revenue:
        rev_growth = (revenue - prior_revenue) / prior_revenue

    ebitda_margin = ebitda / revenue if revenue and revenue > 0 else np.nan
    net_margin = net_income / revenue if revenue and revenue > 0 else np.nan

    return {
        "ticker": company_data.get("ticker", ""),
        "price": price,
        "market_cap": market_cap,
        "enterprise_value": ev,
        "revenue": revenue,
        "ebitda": ebitda,
        "net_income": net_income,
        "eps": eps,
        "net_debt": net_debt,
        "shares_outstanding": shares,
        "ev_revenue": ev_revenue,
        "ev_ebitda": ev_ebitda,
        "pe": pe,
        "pb": pb,
        "rev_growth": rev_growth,
        "ebitda_margin": ebitda_margin,
        "net_margin": net_margin,
        "warnings": warnings,
    }


def build_comps_table(
    companies: List[Dict[str, Any]],
    target_ticker: str,
) -> pd.DataFrame:
    """Build full peer comparison table with statistics rows."""
    rows = []
    all_warnings = []

    for comp in companies:
        rows.append(comp)
        all_warnings.extend(comp.get("warnings", []))

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    peer_df = df[df["ticker"] != target_ticker.upper()].copy()

    stat_cols = ["ev_revenue", "ev_ebitda", "pe", "pb", "rev_growth", "ebitda_margin"]
    stats_rows = []

    for label, func in [
        ("Mean", np.nanmean),
        ("Median", np.nanmedian),
        ("25th %ile", lambda x: np.nanpercentile(x, 25)),
        ("75th %ile", lambda x: np.nanpercentile(x, 75)),
    ]:
        stat_row = {"ticker": label}
        for col in stat_cols:
            if col in peer_df.columns:
                stat_row[col] = func(peer_df[col].values)
        for col in ["market_cap", "enterprise_value"]:
            if col in peer_df.columns:
                stat_row[col] = np.nan
        stats_rows.append(stat_row)

    result = pd.concat([df, pd.DataFrame(stats_rows)], ignore_index=True)
    return result


def get_peer_statistics(
    companies: List[Dict[str, Any]],
    target_ticker: str,
) -> Dict[str, Dict[str, float]]:
    """Calculate peer group statistics for implied valuation."""
    peers = [c for c in companies if c["ticker"] != target_ticker.upper()]
    if not peers:
        return {}

    def stats(col: str) -> Dict[str, float]:
        values = [p[col] for p in peers if col in p and not (isinstance(p[col], float) and np.isnan(p[col]))]
        if not values:
            return {"mean": np.nan, "median": np.nan, "p25": np.nan, "p75": np.nan}
        arr = np.array(values, dtype=float)
        return {
            "mean": float(np.nanmean(arr)),
            "median": float(np.nanmedian(arr)),
            "p25": float(np.nanpercentile(arr, 25)),
            "p75": float(np.nanpercentile(arr, 75)),
        }

    return {
        "ev_ebitda": stats("ev_ebitda"),
        "ev_revenue": stats("ev_revenue"),
        "pe": stats("pe"),
        "pb": stats("pb"),
    }
