"""Unlevered free cash flow calculations."""

from typing import List

import pandas as pd


def calculate_unlevered_fcf(
    projections: pd.DataFrame,
    tax_rate: float,
    capex_pct: List[float],
    wc_change_pct: List[float],
) -> pd.DataFrame:
    """
    Build unlevered FCF from revenue/EBITDA projections.

    Unlevered FCF = NOPAT + D&A - Capex - Change in WC
    where NOPAT = EBIT * (1 - Tax Rate)
    """
    df = projections.copy()
    n = len(df)

    df["NOPAT"] = df["EBIT"] * (1 - tax_rate)
    df["Capex"] = [df["Revenue"].iloc[i] * capex_pct[i] for i in range(n)]
    df["Change_in_WC"] = [df["Revenue"].iloc[i] * wc_change_pct[i] for i in range(n)]
    df["Unlevered_FCF"] = (
        df["NOPAT"] + df["D&A"] - df["Capex"] - df["Change_in_WC"]
    )

    return df


def add_pv_columns(fcf_df: pd.DataFrame, wacc: float) -> pd.DataFrame:
    """Add discount factor and present value columns."""
    df = fcf_df.copy()
    df["Discount_Factor"] = [1 / (1 + wacc) ** t for t in df["Year"]]
    df["PV_of_FCF"] = df["Unlevered_FCF"] * df["Discount_Factor"]
    return df
