"""Debt tranches, interest, amortization, and cash sweep."""

import pandas as pd

TRANCHES = ["revolver", "term_loan_b", "senior_notes", "mezzanine"]


def build_debt_schedule(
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
    fcf_by_year: list[float],
    ebitda_by_year: list[float],
    years: int = 5,
) -> dict:
    """
    Build per-tranche debt schedule with mandatory amortization and excess cash sweep.

    Returns a dict with detailed tranche schedules and summary totals.
    """
    original_tlb = term_loan_b
    balances = {
        "revolver": revolver,
        "term_loan_b": term_loan_b,
        "senior_notes": senior_notes,
        "mezzanine": mezzanine,
    }

    tranche_rows: dict[str, list[dict]] = {t: [] for t in TRANCHES}
    total_interest_by_year: list[float] = []
    total_debt_by_year: list[float] = []
    leverage_by_year: list[float] = []
    cash_interest_by_year: list[float] = []
    mandatory_amort_by_year: list[float] = []
    sweep_by_year: list[float] = []

    rates = {
        "revolver": revolver_rate / 100.0,
        "term_loan_b": tlb_rate / 100.0,
        "senior_notes": senior_notes_rate / 100.0,
        "mezzanine": mezzanine_rate / 100.0,
    }

    for y in range(years):
        beginning = balances.copy()
        year_interest: dict[str, float] = {}
        year_amort: dict[str, float] = {t: 0.0 for t in TRANCHES}
        year_sweep = 0.0

        for tranche in TRANCHES:
            year_interest[tranche] = beginning[tranche] * rates[tranche]

        mandatory_amort = original_tlb * (tlb_amort_pct / 100.0)
        year_amort["term_loan_b"] = min(mandatory_amort, beginning["term_loan_b"])

        pik_interest = year_interest["mezzanine"] if mezzanine_pik else 0.0
        cash_interest = sum(year_interest.values()) - pik_interest

        fcf = fcf_by_year[y] if y < len(fcf_by_year) else 0.0
        tlb_after_mandatory = beginning["term_loan_b"] - year_amort["term_loan_b"]

        if cash_sweep_on and fcf > 0 and tlb_after_mandatory > 0:
            year_sweep = min(fcf, tlb_after_mandatory)
            year_amort["term_loan_b"] += year_sweep

        ending = {}
        for tranche in TRANCHES:
            ending[tranche] = beginning[tranche] - year_amort[tranche]
            if tranche == "mezzanine" and mezzanine_pik:
                ending[tranche] += year_interest[tranche]

        for tranche in TRANCHES:
            tranche_rows[tranche].append(
                {
                    "year": y + 1,
                    "beginning_balance": beginning[tranche],
                    "interest": year_interest[tranche],
                    "amortization": year_amort[tranche],
                    "ending_balance": ending[tranche],
                }
            )

        total_debt = sum(ending.values())
        total_interest_by_year.append(sum(year_interest.values()))
        cash_interest_by_year.append(cash_interest)
        mandatory_amort_by_year.append(mandatory_amort)
        sweep_by_year.append(year_sweep)
        total_debt_by_year.append(total_debt)
        ebitda = ebitda_by_year[y] if y < len(ebitda_by_year) else 0.0
        leverage_by_year.append(total_debt / ebitda if ebitda > 0 else 0.0)

        balances = ending

    tranche_dfs = {t: pd.DataFrame(rows) for t, rows in tranche_rows.items()}

    summary_rows = []
    for y in range(years):
        summary_rows.append(
            {
                "year": y + 1,
                "total_debt": total_debt_by_year[y],
                "total_interest": total_interest_by_year[y],
                "cash_interest": cash_interest_by_year[y],
                "mandatory_amort": mandatory_amort_by_year[y],
                "excess_sweep": sweep_by_year[y],
                "leverage": leverage_by_year[y],
            }
        )

    return {
        "tranches": tranche_dfs,
        "summary": pd.DataFrame(summary_rows),
        "total_interest_by_year": total_interest_by_year,
        "cash_interest_by_year": cash_interest_by_year,
        "mandatory_amort_by_year": mandatory_amort_by_year,
        "sweep_by_year": sweep_by_year,
        "total_debt_by_year": total_debt_by_year,
        "leverage_by_year": leverage_by_year,
        "ending_balances": balances,
    }
