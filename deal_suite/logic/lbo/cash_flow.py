"""Free cash flow and cash available for debt paydown."""

from typing import List, Optional

import pandas as pd

from .debt_schedule import build_debt_schedule
from .income_statement import add_income_statement_items, project_operations


def compute_fcf_year(
    ebitda: float,
    taxes: float,
    revenue: float,
    cash_interest: float,
    mandatory_amort: float,
    capex_pct: float,
    wc_pct: float,
) -> dict:
    """Compute free cash flow components for a single year."""
    capex = revenue * (capex_pct / 100.0)
    wc_change = revenue * (wc_pct / 100.0)
    fcf = ebitda - taxes - capex - wc_change - cash_interest - mandatory_amort

    return {
        "capex": capex,
        "wc_change": wc_change,
        "cash_interest": cash_interest,
        "mandatory_amort": mandatory_amort,
        "fcf": fcf,
    }


def build_cash_flow(
    income_df: pd.DataFrame,
    debt_summary: pd.DataFrame,
    capex_pct: float,
    wc_pct: float,
) -> pd.DataFrame:
    """Build free cash flow bridge from income statement and debt schedule."""
    rows = []
    for _, inc_row in income_df.iterrows():
        year = int(inc_row["year"])
        debt_row = debt_summary[debt_summary["year"] == year].iloc[0]
        components = compute_fcf_year(
            ebitda=inc_row["ebitda"],
            taxes=inc_row["taxes"],
            revenue=inc_row["revenue"],
            cash_interest=debt_row["cash_interest"],
            mandatory_amort=debt_row["mandatory_amort"],
            capex_pct=capex_pct,
            wc_pct=wc_pct,
        )
        rows.append({"year": year, **components})

    return pd.DataFrame(rows)


def run_projection(
    revenue_y0: float,
    revenue_growth: float,
    revenue_growth_by_year: Optional[List[float]],
    ebitda_margin: float,
    ebitda_margin_by_year: Optional[List[float]],
    da_pct: float,
    tax_rate: float,
    capex_pct: float,
    wc_pct: float,
    revolver: float,
    term_loan_b: float,
    senior_notes: float,
    mezzanine: float,
    revolver_rate: float,
    tlb_rate: float,
    senior_notes_rate: float,
    mezzanine_rate: float,
    tlb_amort_pct: float,
    mezzanine_pik: bool,
    cash_sweep_on: bool,
    years: int = 5,
    max_iterations: int = 20,
) -> dict:
    """
    Run the full operating projection with iterative debt/FCF convergence.

    Interest depends on beginning debt balances; FCF depends on interest;
    cash sweep depends on FCF. Iterate until FCF stabilizes.
    """
    ops_df = project_operations(
        revenue_y0=revenue_y0,
        revenue_growth=revenue_growth,
        revenue_growth_by_year=revenue_growth_by_year,
        ebitda_margin=ebitda_margin,
        ebitda_margin_by_year=ebitda_margin_by_year,
        da_pct=da_pct,
        years=years,
    )
    ebitda_by_year = ops_df["ebitda"].tolist()

    fcf_by_year = [0.0] * years
    debt_result = None
    income_df = None
    cash_flow_df = None

    for _ in range(max_iterations):
        debt_result = build_debt_schedule(
            revolver=revolver,
            term_loan_b=term_loan_b,
            senior_notes=senior_notes,
            mezzanine=mezzanine,
            revolver_rate=revolver_rate,
            tlb_rate=tlb_rate,
            senior_notes_rate=senior_notes_rate,
            mezzanine_rate=mezzanine_rate,
            tlb_amort_pct=tlb_amort_pct,
            mezzanine_pik=mezzanine_pik,
            cash_sweep_on=cash_sweep_on,
            fcf_by_year=fcf_by_year,
            ebitda_by_year=ebitda_by_year,
            years=years,
        )

        income_df = add_income_statement_items(
            ops_df,
            debt_result["total_interest_by_year"],
            tax_rate,
        )

        cash_flow_df = build_cash_flow(income_df, debt_result["summary"], capex_pct, wc_pct)
        new_fcf = cash_flow_df["fcf"].tolist()

        if all(abs(a - b) < 0.001 for a, b in zip(new_fcf, fcf_by_year)):
            fcf_by_year = new_fcf
            break
        fcf_by_year = new_fcf

    debt_result = build_debt_schedule(
        revolver=revolver,
        term_loan_b=term_loan_b,
        senior_notes=senior_notes,
        mezzanine=mezzanine,
        revolver_rate=revolver_rate,
        tlb_rate=tlb_rate,
        senior_notes_rate=senior_notes_rate,
        mezzanine_rate=mezzanine_rate,
        tlb_amort_pct=tlb_amort_pct,
        mezzanine_pik=mezzanine_pik,
        cash_sweep_on=cash_sweep_on,
        fcf_by_year=fcf_by_year,
        ebitda_by_year=ebitda_by_year,
        years=years,
    )

    income_df = add_income_statement_items(
        ops_df,
        debt_result["total_interest_by_year"],
        tax_rate,
    )

    cash_flow_df = build_cash_flow(income_df, debt_result["summary"], capex_pct, wc_pct)

    shortfall_years = cash_flow_df[cash_flow_df["fcf"] < 0]["year"].tolist()

    return {
        "income_statement": income_df,
        "debt_schedule": debt_result,
        "cash_flow": cash_flow_df,
        "fcf_shortfall_years": shortfall_years,
    }
