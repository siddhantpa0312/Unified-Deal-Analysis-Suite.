"""DCF engine — orchestrates full valuation."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from config import (
    EXIT_MULTIPLE_SENSITIVITY_PCT,
    TERMINAL_GROWTH_SENSITIVITY,
    TERMINAL_GROWTH_STEP,
    TV_PCT_WARNING_THRESHOLD,
    WACC_SENSITIVITY_BPS,
    WACC_SENSITIVITY_STEP,
)
from logic.dcf.fcf import add_pv_columns, calculate_unlevered_fcf
from logic.dcf.revenue_model import project_revenue_ebitda
from logic.dcf.terminal_value import calculate_terminal_values
from logic.dcf.wacc import WACCResult, calculate_wacc


@dataclass
class DCFInputs:
    company_name: str
    current_price: float
    shares_outstanding: float
    net_debt: float
    tax_rate: float
    base_revenue: float
    revenue_growth_rates: List[float]
    ebitda_margins: List[float]
    da_pct: List[float]
    capex_pct: List[float]
    wc_change_pct: List[float]
    risk_free_rate: float
    equity_risk_premium: float
    beta: float
    pre_tax_cost_of_debt: float
    debt_weight: float
    terminal_growth: float
    exit_multiple: float
    terminal_method: str = "gordon_growth"


@dataclass
class DCFResult:
    inputs: DCFInputs
    wacc_result: WACCResult
    fcf_table: pd.DataFrame
    terminal_value: Any
    sum_pv_fcfs: float
    pv_terminal_value: float
    enterprise_value: float
    equity_value: float
    implied_price: float
    premium_discount_pct: float
    tv_pct_of_ev: float
    warnings: List[str] = field(default_factory=list)


def run_dcf(inputs: DCFInputs) -> DCFResult:
    """Execute full DCF valuation."""
    warnings = []

    wacc_result = calculate_wacc(
        risk_free_rate=inputs.risk_free_rate,
        equity_risk_premium=inputs.equity_risk_premium,
        beta=inputs.beta,
        pre_tax_cost_of_debt=inputs.pre_tax_cost_of_debt,
        tax_rate=inputs.tax_rate,
        debt_weight=inputs.debt_weight,
    )
    wacc = wacc_result.wacc

    projections = project_revenue_ebitda(
        base_revenue=inputs.base_revenue,
        revenue_growth_rates=inputs.revenue_growth_rates,
        ebitda_margins=inputs.ebitda_margins,
        da_pct_of_revenue=inputs.da_pct,
    )

    fcf_df = calculate_unlevered_fcf(
        projections=projections,
        tax_rate=inputs.tax_rate,
        capex_pct=inputs.capex_pct,
        wc_change_pct=inputs.wc_change_pct,
    )
    fcf_df = add_pv_columns(fcf_df, wacc)

    fcf_year5 = fcf_df["Unlevered_FCF"].iloc[-1]
    ebitda_year5 = fcf_df["EBITDA"].iloc[-1]

    tv_result = calculate_terminal_values(
        fcf_year5=fcf_year5,
        ebitda_year5=ebitda_year5,
        terminal_growth=inputs.terminal_growth,
        exit_multiple=inputs.exit_multiple,
        wacc=wacc,
        selected_method=inputs.terminal_method,
    )

    sum_pv_fcfs = fcf_df["PV_of_FCF"].sum()
    pv_terminal = tv_result.selected_tv / (1 + wacc) ** 5
    enterprise_value = sum_pv_fcfs + pv_terminal
    equity_value = enterprise_value - inputs.net_debt
    implied_price = equity_value / inputs.shares_outstanding
    premium_discount = (
        (implied_price - inputs.current_price) / inputs.current_price * 100
    )
    tv_pct = (pv_terminal / enterprise_value * 100) if enterprise_value > 0 else 0

    if tv_pct > TV_PCT_WARNING_THRESHOLD:
        warnings.append(
            f"DCF heavily terminal-value dependent ({tv_pct:.0f}% of EV) — check assumptions."
        )

    return DCFResult(
        inputs=inputs,
        wacc_result=wacc_result,
        fcf_table=fcf_df,
        terminal_value=tv_result,
        sum_pv_fcfs=sum_pv_fcfs,
        pv_terminal_value=pv_terminal,
        enterprise_value=enterprise_value,
        equity_value=equity_value,
        implied_price=implied_price,
        premium_discount_pct=premium_discount,
        tv_pct_of_ev=tv_pct,
        warnings=warnings,
    )


def _implied_price_from_ev(
    ev: float,
    net_debt: float,
    shares: float,
) -> float:
    """Equity bridge to implied share price."""
    return (ev - net_debt) / shares


def _run_dcf_quick(
    inputs: DCFInputs,
    wacc: float,
    terminal_growth: Optional[float] = None,
    exit_multiple: Optional[float] = None,
    terminal_method: Optional[str] = None,
) -> float:
    """Run a lightweight DCF for sensitivity — returns implied price only."""
    method = terminal_method or inputs.terminal_method
    tg = terminal_growth if terminal_growth is not None else inputs.terminal_growth
    em = exit_multiple if exit_multiple is not None else inputs.exit_multiple

    projections = project_revenue_ebitda(
        base_revenue=inputs.base_revenue,
        revenue_growth_rates=inputs.revenue_growth_rates,
        ebitda_margins=inputs.ebitda_margins,
        da_pct_of_revenue=inputs.da_pct,
    )
    fcf_df = calculate_unlevered_fcf(
        projections=projections,
        tax_rate=inputs.tax_rate,
        capex_pct=inputs.capex_pct,
        wc_change_pct=inputs.wc_change_pct,
    )
    fcf_df = add_pv_columns(fcf_df, wacc)

    fcf_y5 = fcf_df["Unlevered_FCF"].iloc[-1]
    ebitda_y5 = fcf_df["EBITDA"].iloc[-1]

    tv_result = calculate_terminal_values(
        fcf_year5=fcf_y5,
        ebitda_year5=ebitda_y5,
        terminal_growth=tg,
        exit_multiple=em,
        wacc=wacc,
        selected_method=method,
    )

    sum_pv = fcf_df["PV_of_FCF"].sum()
    pv_tv = tv_result.selected_tv / (1 + wacc) ** 5
    ev = sum_pv + pv_tv
    return _implied_price_from_ev(ev, inputs.net_debt, inputs.shares_outstanding)


def build_sensitivity_table(
    dcf_result: DCFResult,
    use_exit_multiple: bool = False,
) -> pd.DataFrame:
    """Build implied share price sensitivity heatmap data."""
    inputs = dcf_result.inputs
    base_wacc = dcf_result.wacc_result.wacc

    wacc_step = WACC_SENSITIVITY_STEP / 10000
    wacc_range = WACC_SENSITIVITY_BPS / 10000
    wacc_values = [
        base_wacc + wacc_range - 2 * wacc_step * i
        for i in range(5)
    ]

    if use_exit_multiple:
        base_em = inputs.exit_multiple
        col_values = [
            base_em * (1 - EXIT_MULTIPLE_SENSITIVITY_PCT),
            base_em * (1 - EXIT_MULTIPLE_SENSITIVITY_PCT / 2),
            base_em,
            base_em * (1 + EXIT_MULTIPLE_SENSITIVITY_PCT / 2),
            base_em * (1 + EXIT_MULTIPLE_SENSITIVITY_PCT),
        ]
        col_labels = [f"{v:.1f}x" for v in col_values]
    else:
        tg_step = TERMINAL_GROWTH_STEP / 100
        tg_range = TERMINAL_GROWTH_SENSITIVITY / 100
        col_values = [
            inputs.terminal_growth + tg_range - 2 * tg_step * i
            for i in range(5)
        ]
        col_labels = [f"{v * 100:.2f}%" for v in col_values]

    data = []
    for wacc in wacc_values:
        row = []
        for col_val in col_values:
            try:
                if use_exit_multiple:
                    price = _run_dcf_quick(
                        inputs, wacc, exit_multiple=col_val,
                        terminal_method="exit_multiple",
                    )
                else:
                    if wacc <= col_val:
                        row.append(np.nan)
                        continue
                    price = _run_dcf_quick(
                        inputs, wacc, terminal_growth=col_val,
                        terminal_method="gordon_growth",
                    )
                row.append(price)
            except (ValueError, ZeroDivisionError):
                row.append(np.nan)
        data.append(row)

    wacc_labels = [f"{w * 100:.2f}%" for w in wacc_values]
    return pd.DataFrame(data, index=wacc_labels, columns=col_labels)


def get_dcf_football_field_range(
    dcf_result: DCFResult,
) -> Dict[str, Dict[str, float]]:
    """
    Extract low/high implied prices for football field from DCF sensitivity.

    DCF (Gordon Growth): WACC+1%, g-0.5% (low) to WACC-1%, g+0.5% (high)
    DCF (Exit Multiple): low/high exit multiple from sensitivity
    """
    inputs = dcf_result.inputs
    wacc = dcf_result.wacc_result.wacc

    # Gordon Growth range
    try:
        gg_low = _run_dcf_quick(
            inputs, wacc + 0.01, terminal_growth=inputs.terminal_growth - 0.005,
            terminal_method="gordon_growth",
        )
        gg_high = _run_dcf_quick(
            inputs, wacc - 0.01, terminal_growth=inputs.terminal_growth + 0.005,
            terminal_method="gordon_growth",
        )
    except ValueError:
        gg_low = gg_high = dcf_result.implied_price

    # Exit multiple range (±20%)
    em = inputs.exit_multiple
    em_low = em * (1 - EXIT_MULTIPLE_SENSITIVITY_PCT)
    em_high = em * (1 + EXIT_MULTIPLE_SENSITIVITY_PCT)
    exit_low = _run_dcf_quick(
        inputs, wacc, exit_multiple=em_low, terminal_method="exit_multiple",
    )
    exit_high = _run_dcf_quick(
        inputs, wacc, exit_multiple=em_high, terminal_method="exit_multiple",
    )

    return {
        "DCF (Gordon Growth)": {"low": min(gg_low, gg_high), "high": max(gg_low, gg_high)},
        "DCF (Exit Multiple)": {"low": min(exit_low, exit_high), "high": max(exit_low, exit_high)},
    }


def build_value_bridge(dcf_result: DCFResult) -> Dict[str, float]:
    """Build waterfall chart data for value bridge."""
    return {
        "PV of FCFs": dcf_result.sum_pv_fcfs,
        "PV of Terminal Value": dcf_result.pv_terminal_value,
        "Enterprise Value": dcf_result.enterprise_value,
        "Net Debt": -dcf_result.inputs.net_debt,
        "Equity Value": dcf_result.equity_value,
    }
