"""Excel export logic for the M&A model."""

from __future__ import annotations

from io import BytesIO

import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from logic.eps_analysis import EPSAnalysisResult


def _header_style():
    return Font(bold=True), PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")


def _accretion_fill(value: float) -> PatternFill | None:
    if not np.isfinite(value):
        return None
    if value > 0:
        return PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
    if value < 0:
        return PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
    return PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")


def export_to_excel(
    inputs: dict,
    result: EPSAnalysisResult,
    premium_labels: list[float],
    stock_labels: list[float],
    sensitivity_matrix: np.ndarray,
) -> BytesIO:
    """Export model to Excel workbook with three sheets."""
    wb = Workbook()

    # Sheet 1: Inputs
    ws_inputs = wb.active
    ws_inputs.title = "Inputs"
    header_font, header_fill = _header_style()

    ws_inputs["A1"] = "M&A Accretion/Dilution Model — Inputs"
    ws_inputs["A1"].font = Font(bold=True, size=14)

    row = 3
    for section, fields in inputs.items():
        ws_inputs.cell(row=row, column=1, value=section).font = Font(bold=True, size=12)
        row += 1
        for label, value in fields.items():
            ws_inputs.cell(row=row, column=1, value=label)
            ws_inputs.cell(row=row, column=2, value=value)
            row += 1
        row += 1

    # Sheet 2: Pro Forma Bridge
    ws_bridge = wb.create_sheet("Pro Forma Bridge")
    ws_bridge["A1"] = "Pro Forma Income Statement Bridge"
    ws_bridge["A1"].font = Font(bold=True, size=14)

    bridge_headers = ["Item", "Value ($M)"]
    for col, h in enumerate(bridge_headers, 1):
        cell = ws_bridge.cell(row=3, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.font = Font(bold=True, color="FFFFFF")

    bridge_rows = [
        ("Acquirer Net Income", inputs.get("Acquirer", {}).get("Net Income ($M)", 0)),
        ("Target Net Income", inputs.get("Target", {}).get("Net Income ($M)", 0)),
        ("After-Tax Cost Synergies", result.synergies.after_tax_cost_synergies if result.synergies else 0),
        ("After-Tax Revenue Synergies", result.synergies.after_tax_revenue_synergies if result.synergies else 0),
        ("Pro Forma Net Income", result.pro_forma_net_income),
        ("", ""),
        ("Acquirer Shares (M)", inputs.get("Acquirer", {}).get("Shares Outstanding (M)", 0)),
        ("New Shares Issued (M)", result.financing.new_shares_issued if result.financing else 0),
        ("Pro Forma Shares (M)", result.pro_forma_shares),
        ("", ""),
        ("Standalone EPS", result.standalone_eps),
        ("Pro Forma EPS", result.pro_forma_eps),
        ("EPS Change ($)", result.eps_change_dollar),
        ("EPS Change (%)", result.eps_change_pct),
    ]

    for i, (label, value) in enumerate(bridge_rows, 4):
        ws_bridge.cell(row=i, column=1, value=label)
        ws_bridge.cell(row=i, column=2, value=value)

    # Sheet 3: Sensitivity
    ws_sens = wb.create_sheet("Sensitivity")
    ws_sens["A1"] = "EPS Accretion / (Dilution) % Sensitivity"
    ws_sens["A1"].font = Font(bold=True, size=14)
    ws_sens["A3"] = "Offer Premium ↓ / % Stock →"
    ws_sens["A3"].font = Font(bold=True)

    for j, stock in enumerate(stock_labels):
        cell = ws_sens.cell(row=3, column=j + 2, value=f"{stock:.0f}%")
        cell.font = header_font
        cell.fill = header_fill
        cell.font = Font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center")

    for i, premium in enumerate(premium_labels):
        row_num = i + 4
        label_cell = ws_sens.cell(row=row_num, column=1, value=f"{premium:.0f}%")
        label_cell.font = Font(bold=True)
        for j in range(len(stock_labels)):
            val = sensitivity_matrix[i, j]
            cell = ws_sens.cell(row=row_num, column=j + 2, value=val if np.isfinite(val) else "N/A")
            cell.alignment = Alignment(horizontal="center")
            if np.isfinite(val):
                cell.number_format = '0.0"%"'
                fill = _accretion_fill(val)
                if fill:
                    cell.fill = fill

    for ws in [ws_inputs, ws_bridge, ws_sens]:
        for col in range(1, 6):
            ws.column_dimensions[get_column_letter(col)].width = 28

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer
