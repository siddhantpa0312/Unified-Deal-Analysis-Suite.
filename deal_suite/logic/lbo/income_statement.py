"""5-year projected income statement."""

from typing import List, Optional

import pandas as pd


def _resolve_rates(single_rate: float, per_year_rates: Optional[List[float]], years: int) -> List[float]:
    if per_year_rates and len(per_year_rates) == years:
        return per_year_rates
    return [single_rate] * years


def project_operations(
    revenue_y0: float,
    revenue_growth: float,
    revenue_growth_by_year: Optional[List[float]],
    ebitda_margin: float,
    ebitda_margin_by_year: Optional[List[float]],
    da_pct: float,
    years: int = 5,
) -> pd.DataFrame:
    """Project revenue, EBITDA, D&A, and EBIT for each operating year."""
    growth_rates = _resolve_rates(revenue_growth, revenue_growth_by_year, years)
    margin_rates = _resolve_rates(ebitda_margin, ebitda_margin_by_year, years)

    rows = []
    revenue = revenue_y0
    for y in range(years):
        if y > 0:
            revenue = revenue * (1.0 + growth_rates[y] / 100.0)
        ebitda = revenue * (margin_rates[y] / 100.0)
        da = revenue * (da_pct / 100.0)
        ebit = ebitda - da
        rows.append(
            {
                "year": y + 1,
                "revenue": revenue,
                "ebitda": ebitda,
                "ebitda_margin_pct": margin_rates[y],
                "da": da,
                "ebit": ebit,
            }
        )

    return pd.DataFrame(rows)


def add_income_statement_items(
    ops_df: pd.DataFrame,
    interest_expense: List[float],
    tax_rate: float,
) -> pd.DataFrame:
    """Add interest, EBT, taxes, and net income to the operations DataFrame."""
    df = ops_df.copy()
    df["interest_expense"] = interest_expense
    df["ebt"] = df["ebit"] - df["interest_expense"]
    df["taxes"] = df["ebt"].clip(lower=0) * (tax_rate / 100.0)
    df["net_income"] = df["ebt"] - df["taxes"]
    return df
