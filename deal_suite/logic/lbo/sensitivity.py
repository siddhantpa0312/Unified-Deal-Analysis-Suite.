"""Sensitivity table generator for IRR and MOIC."""

import pandas as pd

from .cash_flow import run_projection
from .entry import compute_entry, compute_sources
from .exit import compute_exit
from .returns import compute_returns


def _run_scenario(
    ltm_ebitda: float,
    entry_multiple: float,
    exit_multiple: float,
    existing_net_debt: float,
    transaction_fees_pct: float,
    exit_fees_pct: float,
    exit_year: int,
    debt_params: dict,
    operating_params: dict,
) -> dict:
    """Run a single entry/exit multiple scenario and return IRR and MOIC."""
    entry = compute_entry(ltm_ebitda, entry_multiple, existing_net_debt, transaction_fees_pct)
    sources = compute_sources(
        debt_params["revolver"],
        debt_params["term_loan_b"],
        debt_params["senior_notes"],
        debt_params["mezzanine"],
        entry["total_uses"],
        ltm_ebitda,
    )

    projection = run_projection(
        revenue_y0=operating_params["revenue_y0"],
        revenue_growth=operating_params["revenue_growth"],
        revenue_growth_by_year=operating_params.get("revenue_growth_by_year"),
        ebitda_margin=operating_params["ebitda_margin"],
        ebitda_margin_by_year=operating_params.get("ebitda_margin_by_year"),
        da_pct=operating_params["da_pct"],
        tax_rate=operating_params["tax_rate"],
        capex_pct=operating_params["capex_pct"],
        wc_pct=operating_params["wc_pct"],
        revolver=debt_params["revolver"],
        term_loan_b=debt_params["term_loan_b"],
        senior_notes=debt_params["senior_notes"],
        mezzanine=debt_params["mezzanine"],
        revolver_rate=debt_params["revolver_rate"],
        tlb_rate=debt_params["tlb_rate"],
        senior_notes_rate=debt_params["senior_notes_rate"],
        mezzanine_rate=debt_params["mezzanine_rate"],
        tlb_amort_pct=debt_params["tlb_amort_pct"],
        mezzanine_pik=debt_params["mezzanine_pik"],
        cash_sweep_on=debt_params["cash_sweep_on"],
        years=5,
    )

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

    return {"irr_pct": returns["irr_pct"], "moic": returns["moic"]}


def build_sensitivity_tables(
    ltm_ebitda: float,
    entry_multiples: list[float],
    exit_multiples: list[float],
    existing_net_debt: float,
    transaction_fees_pct: float,
    exit_fees_pct: float,
    exit_year: int,
    debt_params: dict,
    operating_params: dict,
) -> dict:
    """Build IRR and MOIC sensitivity DataFrames indexed by entry/exit multiples."""
    irr_data = []
    moic_data = []

    for entry_mult in entry_multiples:
        irr_row = []
        moic_row = []
        for exit_mult in exit_multiples:
            result = _run_scenario(
                ltm_ebitda=ltm_ebitda,
                entry_multiple=entry_mult,
                exit_multiple=exit_mult,
                existing_net_debt=existing_net_debt,
                transaction_fees_pct=transaction_fees_pct,
                exit_fees_pct=exit_fees_pct,
                exit_year=exit_year,
                debt_params=debt_params,
                operating_params=operating_params,
            )
            irr_row.append(result["irr_pct"])
            moic_row.append(result["moic"])
        irr_data.append(irr_row)
        moic_data.append(moic_row)

    irr_df = pd.DataFrame(
        irr_data,
        index=[f"{m:.1f}x" for m in entry_multiples],
        columns=[f"{m:.1f}x" for m in exit_multiples],
    )
    moic_df = pd.DataFrame(
        moic_data,
        index=[f"{m:.1f}x" for m in entry_multiples],
        columns=[f"{m:.1f}x" for m in exit_multiples],
    )

    return {"irr": irr_df, "moic": moic_df}
