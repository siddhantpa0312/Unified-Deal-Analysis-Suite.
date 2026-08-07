"""IRR, MOIC, and equity cash flow calculations."""

from typing import List, Optional

import numpy_financial as npf


def compute_returns(
    sponsor_equity: float,
    net_equity_proceeds: float,
    exit_year: int,
    hold_period: Optional[int] = None,
    interim_distributions: Optional[List[float]] = None,
) -> dict:
    """
    Compute MOIC and IRR for the sponsor equity investment.

    Cash flows: negative equity at year 0, optional interim distributions,
    positive proceeds at exit year.
    """
    if hold_period is None:
        hold_period = exit_year

    moic = net_equity_proceeds / sponsor_equity if sponsor_equity > 0 else 0.0

    cash_flows = [-sponsor_equity]
    if interim_distributions:
        cash_flows.extend(interim_distributions)
    else:
        cash_flows.extend([0.0] * (exit_year - 1))
    cash_flows.append(net_equity_proceeds)

    # Pad or trim to exit_year + 1 length (year 0 through exit year)
    while len(cash_flows) < exit_year + 1:
        cash_flows.insert(-1, 0.0)
    cash_flows = cash_flows[: exit_year + 1]

    irr = None
    irr_valid = False
    irr_error = None

    has_positive = any(cf > 0 for cf in cash_flows)
    has_negative = any(cf < 0 for cf in cash_flows)

    if has_positive and has_negative:
        try:
            irr = npf.irr(cash_flows)
            if irr is not None and not (irr != irr):  # NaN check
                irr_valid = True
            else:
                irr_error = "IRR calculation returned an invalid result."
        except Exception as exc:
            irr_error = str(exc)
    else:
        irr_error = "IRR requires at least one sign change in cash flows."

    return {
        "sponsor_equity": sponsor_equity,
        "net_equity_proceeds": net_equity_proceeds,
        "moic": moic,
        "irr": irr,
        "irr_pct": irr * 100.0 if irr_valid and irr is not None else None,
        "irr_valid": irr_valid,
        "irr_error": irr_error,
        "cash_flows": cash_flows,
        "hold_period": hold_period,
    }
