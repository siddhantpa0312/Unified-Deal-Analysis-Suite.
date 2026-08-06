"""Revenue and EBITDA projections for DCF model."""

from typing import Dict, List

import pandas as pd


def project_revenue_ebitda(
    base_revenue: float,
    revenue_growth_rates: List[float],
    ebitda_margins: List[float],
    da_pct_of_revenue: List[float],
) -> pd.DataFrame:
    """
    Project revenue, EBITDA, EBIT, and D&A for years 1-5.

    Parameters
    ----------
    base_revenue : float
        Starting revenue (Year 0 / LTM) in $M.
    revenue_growth_rates : list of float
        Annual revenue growth rates as decimals (e.g. 0.12 for 12%).
    ebitda_margins : list of float
        EBITDA margins as decimals.
    da_pct_of_revenue : list of float
        D&A as % of revenue as decimals.

    Returns
    -------
    pd.DataFrame
        Projections with columns for each year.
    """
    years = len(revenue_growth_rates)
    data = {
        "Year": list(range(1, years + 1)),
        "Revenue": [],
        "EBITDA": [],
        "D&A": [],
        "EBIT": [],
    }

    prior_revenue = base_revenue
    for i in range(years):
        revenue = prior_revenue * (1 + revenue_growth_rates[i])
        ebitda = revenue * ebitda_margins[i]
        da = revenue * da_pct_of_revenue[i]
        ebit = ebitda - da

        data["Revenue"].append(revenue)
        data["EBITDA"].append(ebitda)
        data["D&A"].append(da)
        data["EBIT"].append(ebit)

        prior_revenue = revenue

    return pd.DataFrame(data)


def build_growth_margin_arrays(
    mode: str,
    simple_growth: float,
    simple_margin: float,
    per_year_growth: List[float],
    per_year_margin: List[float],
    n_years: int = 5,
) -> Dict[str, List[float]]:
    """Build growth and margin arrays based on simple or advanced mode."""
    if mode == "simple":
        return {
            "revenue_growth": [simple_growth] * n_years,
            "ebitda_margin": [simple_margin] * n_years,
        }
    return {
        "revenue_growth": per_year_growth[:n_years],
        "ebitda_margin": per_year_margin[:n_years],
    }
