"""Implied valuation from peer multiples."""

from typing import Any, Dict

import numpy as np
import pandas as pd


def _shares_in_millions(shares: float) -> float:
    """Convert raw share count to millions."""
    if shares > 1e6:
        return shares / 1e6
    return shares


def calculate_implied_values(
    target: Dict[str, Any],
    peer_stats: Dict[str, Dict[str, float]],
) -> pd.DataFrame:
    """
    Apply peer median and mean multiples to target financials.

    Implied EV (EV/EBITDA) = Target EBITDA × Peer Multiple
    Implied Share Price = (Implied EV - Net Debt) / Shares
      or for P/E: Target EPS × Peer P/E
    """
    shares_m = _shares_in_millions(target.get("shares_outstanding", 0))
    net_debt = target.get("net_debt", 0)
    current_price = target.get("price", 0)
    ebitda = target.get("ebitda", 0)
    revenue = target.get("revenue", 0)
    eps = target.get("eps", 0)

    methods = []

    for stat_label in ["median", "mean"]:
        label_suffix = stat_label.capitalize()

        mult = peer_stats.get("ev_ebitda", {}).get(stat_label, np.nan)
        if not np.isnan(mult) and ebitda and ebitda > 0:
            implied_ev = ebitda * mult
            implied_price = (implied_ev - net_debt) / shares_m if shares_m > 0 else np.nan
            vs_current = (
                (implied_price - current_price) / current_price * 100
                if current_price and implied_price and not np.isnan(implied_price)
                else np.nan
            )
            methods.append({
                "Method": f"EV/EBITDA ({label_suffix})",
                "Multiple": mult,
                "Implied EV ($M)": implied_ev,
                "Implied Share Price ($)": implied_price,
                "vs. Current (%)": vs_current,
            })

        mult = peer_stats.get("ev_revenue", {}).get(stat_label, np.nan)
        if not np.isnan(mult) and revenue and revenue > 0:
            implied_ev = revenue * mult
            implied_price = (implied_ev - net_debt) / shares_m if shares_m > 0 else np.nan
            vs_current = (
                (implied_price - current_price) / current_price * 100
                if current_price and implied_price and not np.isnan(implied_price)
                else np.nan
            )
            methods.append({
                "Method": f"EV/Revenue ({label_suffix})",
                "Multiple": mult,
                "Implied EV ($M)": implied_ev,
                "Implied Share Price ($)": implied_price,
                "vs. Current (%)": vs_current,
            })

        mult = peer_stats.get("pe", {}).get(stat_label, np.nan)
        if not np.isnan(mult) and eps and eps > 0:
            implied_price = eps * mult
            vs_current = (
                (implied_price - current_price) / current_price * 100
                if current_price and not np.isnan(implied_price)
                else np.nan
            )
            methods.append({
                "Method": f"P/E ({label_suffix})",
                "Multiple": mult,
                "Implied EV ($M)": np.nan,
                "Implied Share Price ($)": implied_price,
                "vs. Current (%)": vs_current,
            })

    return pd.DataFrame(methods)


def get_comps_football_field_range(
    target: Dict[str, Any],
    peer_stats: Dict[str, Dict[str, float]],
) -> Dict[str, Dict[str, float]]:
    """
    Extract low/high implied prices for football field from comps.

    Uses 25th and 75th percentile multiples.
    """
    shares_m = _shares_in_millions(target.get("shares_outstanding", 0))
    net_debt = target.get("net_debt", 0)
    ebitda = target.get("ebitda", 0)
    revenue = target.get("revenue", 0)
    eps = target.get("eps", 0)

    ranges = {}

    stats = peer_stats.get("ev_ebitda", {})
    if ebitda and ebitda > 0 and not np.isnan(stats.get("p25", np.nan)):
        low_ev = ebitda * stats["p25"]
        high_ev = ebitda * stats["p75"]
        ranges["EV/EBITDA Comps"] = {
            "low": (low_ev - net_debt) / shares_m if shares_m > 0 else np.nan,
            "high": (high_ev - net_debt) / shares_m if shares_m > 0 else np.nan,
        }

    stats = peer_stats.get("ev_revenue", {})
    if revenue and revenue > 0 and not np.isnan(stats.get("p25", np.nan)):
        low_ev = revenue * stats["p25"]
        high_ev = revenue * stats["p75"]
        ranges["EV/Revenue Comps"] = {
            "low": (low_ev - net_debt) / shares_m if shares_m > 0 else np.nan,
            "high": (high_ev - net_debt) / shares_m if shares_m > 0 else np.nan,
        }

    stats = peer_stats.get("pe", {})
    if eps and eps > 0 and not np.isnan(stats.get("p25", np.nan)):
        ranges["P/E Comps"] = {
            "low": eps * stats["p25"],
            "high": eps * stats["p75"],
        }

    return ranges
