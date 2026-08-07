"""Football field chart — aggregate valuation ranges."""

from typing import Any, Dict, List, Optional

import plotly.graph_objects as go

from config import FOOTBALL_FIELD_BAR_COLOR, FOOTBALL_FIELD_CURRENT_PRICE_COLOR


def build_football_field_data(
    dcf_ranges: Optional[Dict[str, Dict[str, float]]] = None,
    comps_ranges: Optional[Dict[str, Dict[str, float]]] = None,
    week_52_range: Optional[Dict[str, float]] = None,
) -> List[Dict[str, Any]]:
    """Aggregate all valuation ranges into football field rows."""
    rows = []

    if dcf_ranges:
        for label, vals in dcf_ranges.items():
            if vals.get("low") is not None and vals.get("high") is not None:
                rows.append({
                    "label": label,
                    "low": vals["low"],
                    "high": vals["high"],
                    "source": "DCF sensitivity",
                })

    if comps_ranges:
        for label, vals in comps_ranges.items():
            if vals.get("low") is not None and vals.get("high") is not None:
                rows.append({
                    "label": label,
                    "low": vals["low"],
                    "high": vals["high"],
                    "source": "Comps module",
                })

    if week_52_range and week_52_range.get("low") and week_52_range.get("high"):
        rows.append({
            "label": "52-Week Range",
            "low": week_52_range["low"],
            "high": week_52_range["high"],
            "source": "FMP API",
        })

    return rows


def create_football_field_chart(
    rows: List[Dict[str, Any]],
    current_price: float,
    company_name: str = "Company",
) -> go.Figure:
    """Create horizontal bar football field chart."""
    if not rows:
        fig = go.Figure()
        fig.add_annotation(
            text="Run DCF and Comps analyses to populate the football field.",
            xref="paper", yref="paper", x=0.5, y=0.5,
            showarrow=False, font=dict(size=16),
        )
        fig.update_layout(title=f"Implied Share Price — {company_name}")
        return fig

    labels = [r["label"] for r in rows]
    lows = [r["low"] for r in rows]
    highs = [r["high"] for r in rows]

    # Ensure low <= high
    for i in range(len(lows)):
        if lows[i] > highs[i]:
            lows[i], highs[i] = highs[i], lows[i]

    fig = go.Figure()

    for i, (label, low, high) in enumerate(zip(labels, lows, highs)):
        fig.add_trace(go.Bar(
            y=[label],
            x=[high - low],
            base=[low],
            orientation="h",
            marker_color=FOOTBALL_FIELD_BAR_COLOR,
            marker_line_color="steelblue",
            marker_line_width=1,
            showlegend=False,
            hovertemplate=(
                f"{label}<br>"
                f"Low: ${low:,.2f}<br>"
                f"High: ${high:,.2f}<extra></extra>"
            ),
            text=[f"${low:,.0f} — ${high:,.0f}"],
            textposition="outside",
        ))

    # Current price vertical line
    all_vals = lows + highs + [current_price]
    x_min = min(all_vals) * 0.9
    x_max = max(all_vals) * 1.1

    fig.add_vline(
        x=current_price,
        line=dict(color=FOOTBALL_FIELD_CURRENT_PRICE_COLOR, width=3),
    )
    fig.add_annotation(
        x=current_price,
        y=1.05,
        yref="paper",
        text=f"Current: ${current_price:,.2f}",
        showarrow=False,
        font=dict(color=FOOTBALL_FIELD_CURRENT_PRICE_COLOR, size=14, weight="bold"),
        xanchor="center",
    )

    fig.update_layout(
        title=dict(
            text=f"Implied Share Price — {company_name}",
            font=dict(size=20),
        ),
        xaxis=dict(
            title="Share Price ($)",
            range=[x_min, x_max],
            showgrid=True,
            gridcolor="lightgray",
        ),
        yaxis=dict(
            autorange="reversed",
            showgrid=False,
        ),
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=50 + len(rows) * 60,
        margin=dict(l=180, r=80, t=80, b=60),
        bargap=0.3,
    )

    return fig
