"""Excel export utilities."""

from io import BytesIO
from typing import Any, Dict, Optional

import pandas as pd


def export_dcf_to_excel(
    summary: Dict[str, Any],
    fcf_table: pd.DataFrame,
    sensitivity: Optional[pd.DataFrame] = None,
) -> BytesIO:
    """Export DCF results to an Excel workbook."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary_df = pd.DataFrame([summary]).T
        summary_df.columns = ["Value"]
        summary_df.index.name = "Metric"
        summary_df.to_excel(writer, sheet_name="Summary")

        fcf_table.to_excel(writer, sheet_name="FCF Projections")

        if sensitivity is not None:
            sensitivity.to_excel(writer, sheet_name="Sensitivity")

    output.seek(0)
    return output


def export_comps_to_excel(
    comps_table: pd.DataFrame,
    implied_table: pd.DataFrame,
) -> BytesIO:
    """Export Comps results to an Excel workbook."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        comps_table.to_excel(writer, sheet_name="Peer Comparison", index=False)
        implied_table.to_excel(writer, sheet_name="Implied Valuation", index=False)
    output.seek(0)
    return output
