"""Excel export for LBO model outputs."""

from io import BytesIO
from typing import Optional

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils.dataframe import dataframe_to_rows


def _style_header(ws, row: int, ncol: int):
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="2C3E50", end_color="2C3E50", fill_type="solid")
    for col in range(1, ncol + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")


def _write_df(ws, df: pd.DataFrame, start_row: int = 1, index: bool = False):
    for r_idx, row in enumerate(
        dataframe_to_rows(df, index=index, header=True), start=start_row
    ):
        for c_idx, value in enumerate(row, start=1):
            ws.cell(row=r_idx, column=c_idx, value=value)
    ncol = len(df.columns) + (1 if index else 0)
    _style_header(ws, start_row, ncol)


def export_to_excel(
    entry: dict,
    sources: dict,
    income_df: pd.DataFrame,
    debt_tranches: dict,
    debt_summary: pd.DataFrame,
    cash_flow_df: pd.DataFrame,
    exit_result: dict,
    returns: dict,
    sensitivity_irr: Optional[pd.DataFrame] = None,
    sensitivity_moic: Optional[pd.DataFrame] = None,
) -> bytes:
    """Export full LBO model to Excel and return bytes for download."""
    wb = Workbook()

    # Summary sheet
    ws = wb.active
    ws.title = "Summary"
    summary_data = [
        ("Metric", "Value"),
        ("LTM EBITDA", entry["ltm_ebitda"]),
        ("Entry EV/EBITDA", entry["entry_multiple"]),
        ("Enterprise Value", entry["enterprise_value"]),
        ("Total Uses", entry["total_uses"]),
        ("Sponsor Equity", sources["sponsor_equity"]),
        ("Total Debt", sources["total_debt"]),
        ("Entry Leverage", sources["leverage"]),
        ("Exit Year", exit_result["exit_year"]),
        ("Exit EV/EBITDA", exit_result["exit_multiple"]),
        ("Exit Enterprise Value", exit_result["exit_enterprise_value"]),
        ("Net Equity Proceeds", exit_result["net_equity_proceeds"]),
        ("MOIC", returns["moic"]),
        ("IRR %", returns["irr_pct"]),
        ("Hold Period", returns["hold_period"]),
    ]
    for r, (label, val) in enumerate(summary_data, start=1):
        ws.cell(row=r, column=1, value=label)
        ws.cell(row=r, column=2, value=val)
    _style_header(ws, 1, 2)

    # Income Statement
    ws_is = wb.create_sheet("Income Statement")
    is_display = income_df.copy()
    is_display.columns = [c.replace("_", " ").title() for c in is_display.columns]
    _write_df(ws_is, is_display)

    # Debt Schedule
    ws_debt = wb.create_sheet("Debt Schedule")
    row = 1
    for tranche_name, tranche_df in debt_tranches.items():
        ws_debt.cell(row=row, column=1, value=tranche_name.replace("_", " ").title())
        ws_debt.cell(row=row, column=1).font = Font(bold=True)
        row += 1
        display = tranche_df.copy()
        display.columns = [c.replace("_", " ").title() for c in display.columns]
        for r_idx, data_row in enumerate(
            dataframe_to_rows(display, index=False, header=True), start=row
        ):
            for c_idx, value in enumerate(data_row, start=1):
                ws_debt.cell(row=r_idx, column=c_idx, value=value)
        _style_header(ws_debt, row, len(display.columns))
        row += len(display) + 2

    ws_debt_sum = wb.create_sheet("Debt Summary")
    ds_display = debt_summary.copy()
    ds_display.columns = [c.replace("_", " ").title() for c in ds_display.columns]
    _write_df(ws_debt_sum, ds_display)

    # Cash Flow
    ws_cf = wb.create_sheet("Cash Flow")
    cf_display = cash_flow_df.copy()
    cf_display.columns = [c.replace("_", " ").title() for c in cf_display.columns]
    _write_df(ws_cf, cf_display)

    # Sensitivity
    if sensitivity_irr is not None:
        ws_irr = wb.create_sheet("IRR Sensitivity")
        _write_df(ws_irr, sensitivity_irr, index=True)

    if sensitivity_moic is not None:
        ws_moic = wb.create_sheet("MOIC Sensitivity")
        _write_df(ws_moic, sensitivity_moic, index=True)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()
