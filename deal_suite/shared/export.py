"""Master Excel export across all Deal Analysis Suite models."""

from __future__ import annotations

from io import BytesIO
from typing import Any

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows

from shared.formatters import format_percent

HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
HEADER_FONT = Font(bold=True, color="FFFFFF")
GREEN_FILL = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
RED_FILL = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")


def _style_header_row(ws, row: int, ncol: int) -> None:
    for col in range(1, ncol + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center")


def _write_kv_section(ws, start_row: int, title: str, items: list[tuple[str, Any]]) -> int:
    ws.cell(row=start_row, column=1, value=title).font = Font(bold=True, size=12)
    row = start_row + 1
    for label, value in items:
        ws.cell(row=row, column=1, value=label)
        val_cell = ws.cell(row=row, column=2, value=value)
        if isinstance(value, (int, float)) and "price" not in label.lower():
            val_cell.alignment = Alignment(horizontal="right")
        row += 1
    return row + 1


def export_full_deal_memo(session_state: dict) -> BytesIO:
    """Build multi-sheet workbook from session snapshots."""
    wb = Workbook()

    target = session_state.get("TARGET_COMPANY", {})
    deal = session_state.get("DEAL_STRUCTURE", {})
    dcf_out = session_state.get("DCF_OUTPUTS", {})
    lbo_out = session_state.get("LBO_OUTPUTS", {})
    ad_out = session_state.get("AD_OUTPUTS", {})
    models = session_state.get("MODELS_RUN", {})
    scorecard = session_state.get("_scorecard_rows", [])

    ws = wb.active
    ws.title = "Deal Summary"
    ws["A1"] = "Deal Analysis Suite — Deal Memo"
    ws["A1"].font = Font(bold=True, size=16)
    row = 3
    row = _write_kv_section(
        ws,
        row,
        "Transaction Overview",
        [
            ("Target Company", target.get("name") or "—"),
            ("Enterprise Value ($M)", deal.get("enterprise_value")),
            ("Entry EV/EBITDA", deal.get("entry_multiple")),
            ("Offer Premium (%)", deal.get("offer_premium")),
            (
                "Financing Mix (Stock / Cash / Debt)",
                f"{deal.get('pct_stock') or '—'}% / {deal.get('pct_cash') or '—'}% / {deal.get('pct_debt') or '—'}%",
            ),
        ],
    )

    ws.cell(row=row, column=1, value="Deal Viability Scorecard").font = Font(bold=True, size=12)
    row += 1
    ws.cell(row=row, column=1, value="Check")
    ws.cell(row=row, column=2, value="Status")
    _style_header_row(ws, row, 2)
    row += 1
    for check_row in scorecard:
        ws.cell(row=row, column=1, value=check_row["check"])
        status_cell = ws.cell(row=row, column=2, value=check_row["status"])
        if check_row.get("ok") is True:
            status_cell.fill = GREEN_FILL
        elif check_row.get("ok") is False:
            status_cell.fill = RED_FILL
        row += 1

    ws_dcf = wb.create_sheet("DCF Model")
    dcf_snap = session_state.get("dcf_snapshot")
    if models.get("dcf") and dcf_snap is not None:
        ws_dcf["A1"] = "DCF Model"
        ws_dcf["A1"].font = Font(bold=True, size=14)
        summary = [
            ("WACC", format_percent(dcf_out.get("wacc")) if dcf_out.get("wacc") else "—"),
            ("Implied EV ($M)", dcf_out.get("implied_ev")),
            ("Implied Price Low", dcf_out.get("implied_share_price_low")),
            ("Implied Price High", dcf_out.get("implied_share_price_high")),
        ]
        r = _write_kv_section(ws_dcf, 3, "Summary", summary)
        fcf_df = dcf_snap.fcf_table.copy()
        for i, data_row in enumerate(dataframe_to_rows(fcf_df, index=False, header=True), start=r):
            for j, val in enumerate(data_row, start=1):
                ws_dcf.cell(row=i, column=j, value=val)
            if i == r:
                _style_header_row(ws_dcf, i, len(data_row))
    else:
        ws_dcf["A1"] = "DCF not run"

    ws_lbo = wb.create_sheet("LBO Model")
    lbo_snap = session_state.get("lbo_snapshot")
    if models.get("lbo") and lbo_snap:
        ws_lbo["A1"] = "LBO Model"
        ws_lbo["A1"].font = Font(bold=True, size=14)
        lbo_summary = [
            ("IRR (%)", lbo_out.get("irr")),
            ("MOIC", lbo_out.get("moic")),
            ("Entry EV ($M)", lbo_out.get("entry_ev")),
            ("Exit EV ($M)", lbo_out.get("exit_ev")),
            ("Max Entry Multiple @ 20% IRR", lbo_out.get("max_entry_multiple")),
        ]
        r = _write_kv_section(ws_lbo, 3, "Returns", lbo_summary)
        income_df = lbo_snap.get("income_df")
        if income_df is not None:
            for i, data_row in enumerate(
                dataframe_to_rows(income_df, index=False, header=True), start=r
            ):
                for j, val in enumerate(data_row, start=1):
                    ws_lbo.cell(row=i, column=j, value=val)
                if i == r:
                    _style_header_row(ws_lbo, i, len(data_row))
    else:
        ws_lbo["A1"] = "LBO not run"

    ws_ad = wb.create_sheet("Accretion Dilution")
    ad_snap = session_state.get("ad_snapshot")
    if models.get("ad") and ad_snap:
        ws_ad["A1"] = "Accretion / Dilution"
        ws_ad["A1"].font = Font(bold=True, size=14)
        ad_summary = [
            ("Pro Forma EPS", ad_out.get("pro_forma_eps")),
            ("EPS Accretion (%)", ad_out.get("eps_accretion_pct")),
            ("Accretive?", "Yes" if ad_out.get("is_accretive") else "No"),
            ("Breakeven Offer Price", ad_out.get("breakeven_offer_price")),
        ]
        r = _write_kv_section(ws_ad, 3, "Summary", ad_summary)
        bridge = ad_snap.get("bridge_table")
        if bridge:
            for i, data_row in enumerate(bridge, start=r):
                for j, val in enumerate(data_row, start=1):
                    ws_ad.cell(row=i, column=j, value=val)
    else:
        ws_ad["A1"] = "A/D not run"

    ws_ff = wb.create_sheet("Football Field")
    ff_rows = session_state.get("football_field_rows", [])
    ws_ff["A1"] = "Football Field Valuation Ranges"
    ws_ff["A1"].font = Font(bold=True, size=14)
    headers = ["Methodology", "Low ($)", "High ($)", "Midpoint ($)", "Source"]
    for j, h in enumerate(headers, start=1):
        ws_ff.cell(row=3, column=j, value=h)
    _style_header_row(ws_ff, 3, len(headers))
    for i, ff_row in enumerate(ff_rows, start=4):
        low = ff_row.get("low", 0)
        high = ff_row.get("high", 0)
        ws_ff.cell(row=i, column=1, value=ff_row.get("label"))
        ws_ff.cell(row=i, column=2, value=low).alignment = Alignment(horizontal="right")
        ws_ff.cell(row=i, column=3, value=high).alignment = Alignment(horizontal="right")
        ws_ff.cell(row=i, column=4, value=(low + high) / 2).alignment = Alignment(horizontal="right")
        ws_ff.cell(row=i, column=5, value=ff_row.get("source"))

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer
