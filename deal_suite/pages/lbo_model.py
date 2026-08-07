"""LBO Model page."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from shared.import_bootstrap import setup_lbo_imports

setup_lbo_imports()

from logic.lbo.cash_flow import run_projection
from logic.lbo.entry import compute_entry, compute_sources
from logic.lbo.exit import compute_exit
from logic.lbo.export import export_to_excel
from logic.lbo.formatters import fmt_currency, fmt_multiple, fmt_pct, irr_color, moic_color
from logic.lbo.returns import compute_returns
from logic.lbo.sensitivity import build_sensitivity_tables
from shared.calculations import compute_max_entry_multiple
from shared.state import init_state, linked_badge_html, register_linked_field, save_lbo_outputs

init_state()
tc = st.session_state.TARGET_COMPANY

if tc.get("ebitda"):
    register_linked_field("lbo_ebitda", "DCF + Comps")
if tc.get("net_debt") is not None:
    register_linked_field("lbo_net_debt", "DCF + Comps")
if tc.get("revenue"):
    register_linked_field("lbo_revenue", "DCF + Comps")
if tc.get("ebitda_margin"):
    register_linked_field("lbo_margin", "DCF + Comps")
if tc.get("tax_rate"):
    register_linked_field("lbo_tax", "DCF + Comps")

st.title("Leveraged Buyout (LBO) Model")
st.caption("Simulate a PE acquisition, 5-year hold, and exit — IRR & MOIC")

with st.sidebar:
    st.header("Section 1 — Entry")
    default_ebitda = float(tc["ebitda"]) if tc.get("ebitda") else 50.0
    ltm_ebitda = st.number_input("LTM EBITDA ($M)", value=default_ebitda, min_value=0.0, step=1.0, key="lbo_ebitda")
    if tc.get("ebitda"):
        st.markdown(linked_badge_html("lbo_ebitda"), unsafe_allow_html=True)

    entry_multiple = st.number_input("Entry EV/EBITDA (x)", value=10.0, min_value=0.0, step=0.5, key="lbo_entry_mult")

    default_nd = float(tc["net_debt"]) if tc.get("net_debt") is not None else 0.0
    existing_net_debt = st.number_input(
        "Existing Net Debt ($M)", value=default_nd, step=1.0, key="lbo_net_debt",
    )
    if tc.get("net_debt") is not None:
        st.markdown(linked_badge_html("lbo_net_debt"), unsafe_allow_html=True)

    transaction_fees_pct = st.number_input("Transaction Fees (% of EV)", value=3.0, step=0.1)

    st.header("Section 2 — Debt Structure")
    revolver = st.number_input("Revolving Credit Facility ($M)", value=0.0, min_value=0.0, step=5.0)
    term_loan_b = st.number_input("Term Loan B ($M)", value=200.0, min_value=0.0, step=5.0)
    senior_notes = st.number_input("Senior Notes ($M)", value=100.0, min_value=0.0, step=5.0)
    mezzanine = st.number_input("Subordinated / Mezzanine ($M)", value=0.0, min_value=0.0, step=5.0)
    revolver_rate = st.number_input("Revolver Rate (%)", value=5.0, step=0.25)
    tlb_rate = st.number_input("Term Loan B Rate (%)", value=6.0, step=0.25)
    senior_notes_rate = st.number_input("Senior Notes Rate (%)", value=8.0, step=0.25)
    mezzanine_rate = st.number_input("Mezzanine Rate (%)", value=10.0, step=0.25)
    tlb_amort_pct = st.number_input("TLB Amortization (%/yr of original)", value=1.0, step=0.25)
    mezzanine_pik = st.checkbox("Mezzanine PIK Interest", value=False)
    cash_sweep_on = st.checkbox("TLB Cash Sweep", value=True)

    st.header("Section 3 — Operations")
    default_rev = float(tc["revenue"]) if tc.get("revenue") else 220.0
    revenue_y0 = st.number_input(
        "Revenue Year 0 ($M)", value=default_rev, min_value=0.0, step=10.0, key="lbo_revenue",
    )
    if tc.get("revenue"):
        st.markdown(linked_badge_html("lbo_revenue"), unsafe_allow_html=True)

    use_per_year_ops = st.checkbox("Per-year revenue growth & margins", value=False)
    default_margin = (tc["ebitda_margin"] * 100) if tc.get("ebitda_margin") else 25.0
    default_tax = float(tc["tax_rate"]) if tc.get("tax_rate") else 25.0

    if use_per_year_ops:
        revenue_growth_by_year = [
            st.number_input(f"Y{y} Growth", value=8.0, key=f"rg{y}") for y in range(1, 6)
        ]
        revenue_growth = 8.0
        ebitda_margin_by_year = [
            st.number_input(f"Y{y} Margin", value=default_margin, key=f"em{y}") for y in range(1, 6)
        ]
        ebitda_margin = default_margin
    else:
        revenue_growth = st.number_input("Revenue Growth Rate (%)", value=8.0, step=0.5)
        revenue_growth_by_year = None
        ebitda_margin = st.number_input(
            "EBITDA Margin (%)", value=default_margin, step=0.5, key="lbo_margin",
        )
        if tc.get("ebitda_margin"):
            st.markdown(linked_badge_html("lbo_margin"), unsafe_allow_html=True)
        ebitda_margin_by_year = None

    da_pct = st.number_input("D&A (% of Revenue)", value=3.0, step=0.25)
    tax_rate = st.number_input("Tax Rate (%)", value=default_tax, step=0.5, key="lbo_tax")
    if tc.get("tax_rate"):
        st.markdown(linked_badge_html("lbo_tax"), unsafe_allow_html=True)
    capex_pct = st.number_input("Capex (% of Revenue)", value=3.0, step=0.25)
    wc_pct = st.number_input("Change in WC (% of Revenue)", value=0.0, step=0.25)

    st.header("Section 4 — Exit")
    exit_year = st.selectbox("Exit Year", options=[3, 4, 5], index=2)
    exit_multiple = st.number_input("Exit EV/EBITDA (x)", value=10.0, min_value=0.0, step=0.5)
    exit_fees_pct = st.number_input("Transaction Fees at Exit (% of EV)", value=1.5, step=0.1)

entry = compute_entry(ltm_ebitda, entry_multiple, existing_net_debt, transaction_fees_pct)
sources = compute_sources(
    revolver, term_loan_b, senior_notes, mezzanine, entry["total_uses"], ltm_ebitda,
)

debt_params = {
    "revolver": revolver,
    "term_loan_b": term_loan_b,
    "senior_notes": senior_notes,
    "mezzanine": mezzanine,
    "revolver_rate": revolver_rate,
    "tlb_rate": tlb_rate,
    "senior_notes_rate": senior_notes_rate,
    "mezzanine_rate": mezzanine_rate,
    "tlb_amort_pct": tlb_amort_pct,
    "mezzanine_pik": mezzanine_pik,
    "cash_sweep_on": cash_sweep_on,
}
operating_params = {
    "revenue_y0": revenue_y0,
    "revenue_growth": revenue_growth,
    "revenue_growth_by_year": revenue_growth_by_year,
    "ebitda_margin": ebitda_margin,
    "ebitda_margin_by_year": ebitda_margin_by_year,
    "da_pct": da_pct,
    "tax_rate": tax_rate,
    "capex_pct": capex_pct,
    "wc_pct": wc_pct,
}

projection = run_projection(**operating_params, **debt_params, years=5)
income_df = projection["income_statement"]
debt_result = projection["debt_schedule"]
cash_flow_df = projection["cash_flow"]

exit_ebitda = income_df[income_df["year"] == exit_year]["ebitda"].iloc[0]
remaining_debt = debt_result["total_debt_by_year"][exit_year - 1]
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

if not sources["sources_balanced"]:
    st.error(
        f"Sources do not equal Uses: Debt + Equity = "
        f"{fmt_currency(sources['total_debt'] + sources['sponsor_equity'])} "
        f"vs Uses = {fmt_currency(entry['total_uses'])}"
    )
if sources["leverage"] > 7.0:
    st.warning(f"High leverage at entry: {fmt_multiple(sources['leverage'])} Debt/EBITDA (>7.0x)")
if projection["fcf_shortfall_years"]:
    st.warning(f"Cash shortfall in Year(s) {', '.join(map(str, projection['fcf_shortfall_years']))}")
if not returns["irr_valid"]:
    st.warning(f"IRR: {returns['irr_error']}")

col1, col2 = st.columns(2)
with col1:
    st.subheader("Entry Assumptions")
    st.dataframe(pd.DataFrame({
        "Metric": [
            "LTM EBITDA", "Entry EV/EBITDA", "Enterprise Value", "Existing Net Debt",
            "Equity Purchase Price", "Transaction Fees", "Total Uses of Funds",
        ],
        "Value": [
            fmt_currency(entry["ltm_ebitda"]),
            fmt_multiple(entry["entry_multiple"]),
            fmt_currency(entry["enterprise_value"]),
            fmt_currency(entry["existing_net_debt"]),
            fmt_currency(entry["equity_purchase_price"]),
            fmt_currency(entry["transaction_fees"]),
            fmt_currency(entry["total_uses"]),
        ],
    }), hide_index=True, use_container_width=True)

with col2:
    st.subheader("Sources of Funds")
    st.dataframe(pd.DataFrame({
        "Source": [
            "Revolver", "Term Loan B", "Senior Notes", "Mezzanine",
            "Total Debt", "Sponsor Equity", "Equity Contribution %", "Debt/EBITDA",
        ],
        "Amount": [
            fmt_currency(sources["revolver"]),
            fmt_currency(sources["term_loan_b"]),
            fmt_currency(sources["senior_notes"]),
            fmt_currency(sources["mezzanine"]),
            fmt_currency(sources["total_debt"]),
            fmt_currency(sources["sponsor_equity"]),
            fmt_pct(sources["equity_pct"]),
            fmt_multiple(sources["leverage"]),
        ],
    }), hide_index=True, use_container_width=True)

st.subheader("Returns Summary")
irr_val, moic_val = returns["irr_pct"], returns["moic"]
r1, r2, r3, r4, r5, r6 = st.columns(6)
r1.metric("Sponsor Equity", fmt_currency(returns["sponsor_equity"]))
r2.metric("Net Equity Proceeds", fmt_currency(returns["net_equity_proceeds"]))
r3.metric("MOIC", fmt_multiple(moic_val))
r4.metric("IRR", fmt_pct(irr_val) if irr_val is not None else "N/A")
r5.metric("Hold Period", f"{returns['hold_period']} years")
r6.metric("Entry Leverage", fmt_multiple(sources["leverage"]))

st.markdown(
    f"<div style='display:flex;gap:20px;margin-top:8px'>"
    f"<span style='color:{irr_color(irr_val)};font-weight:bold'>"
    f"IRR Benchmark: {'Above' if irr_val and irr_val > 20 else 'Below'} 20% hurdle</span>"
    f"<span style='color:{moic_color(moic_val)};font-weight:bold'>"
    f"MOIC Benchmark: {'Above' if moic_val and moic_val >= 2 else 'Below'} 2.0x target</span>"
    f"<span>Exit Leverage: {fmt_multiple(exit_result['exit_leverage'])}</span></div>",
    unsafe_allow_html=True,
)

st.subheader("Exit Assumptions")
st.dataframe(pd.DataFrame({
    "Metric": [
        "Exit Year", "Exit EV/EBITDA", "Exit EBITDA", "Exit Enterprise Value",
        "Remaining Debt", "Gross Equity Proceeds", "Exit Fees", "Net Equity Proceeds",
    ],
    "Value": [
        str(exit_result["exit_year"]),
        fmt_multiple(exit_result["exit_multiple"]),
        fmt_currency(exit_result["exit_ebitda"]),
        fmt_currency(exit_result["exit_enterprise_value"]),
        fmt_currency(exit_result["remaining_debt"]),
        fmt_currency(exit_result["gross_equity_proceeds"]),
        fmt_currency(exit_result["exit_fees"]),
        fmt_currency(exit_result["net_equity_proceeds"]),
    ],
}), hide_index=True, use_container_width=True)

st.subheader("Projected Income Statement")
is_pivot = income_df.set_index("year").T
is_pivot.index = is_pivot.index.str.replace("_", " ").str.title()
st.dataframe(is_pivot.style.format("{:,.1f}", na_rep="—"), use_container_width=True)

st.subheader("Debt Schedule")
for tranche_name, tranche_df in debt_result["tranches"].items():
    if tranche_df["beginning_balance"].sum() == 0:
        continue
    st.markdown(f"**{tranche_name.replace('_', ' ').title()}**")
    display = tranche_df.copy()
    display.columns = [c.replace("_", " ").title() for c in display.columns]
    st.dataframe(display.style.format("{:,.1f}", subset=display.columns[1:]), hide_index=True, use_container_width=True)

st.markdown("**Total Debt Summary**")
debt_sum_display = debt_result["summary"].copy()
debt_sum_display.columns = [c.replace("_", " ").title() for c in debt_sum_display.columns]
st.dataframe(
    debt_sum_display.style.format("{:,.1f}", subset=debt_sum_display.columns[1:]),
    hide_index=True, use_container_width=True,
)

st.subheader("Free Cash Flow Bridge")
fcf_row = cash_flow_df[cash_flow_df["year"] == exit_year].iloc[0]
inc_row = income_df[income_df["year"] == exit_year].iloc[0]
fig_wf = go.Figure(go.Waterfall(
    x=["EBITDA", "Taxes", "Capex", "Working Capital", "Cash Interest", "Mandatory Amort", "FCF"],
    y=[
        inc_row["ebitda"], -inc_row["taxes"], -fcf_row["capex"], -fcf_row["wc_change"],
        -fcf_row["cash_interest"], -fcf_row["mandatory_amort"], fcf_row["fcf"],
    ],
    measure=["absolute", "relative", "relative", "relative", "relative", "relative", "total"],
    increasing={"marker": {"color": "#00d4aa"}},
    decreasing={"marker": {"color": "#ff4d4d"}},
    totals={"marker": {"color": "#3498db"}},
))
fig_wf.update_layout(title=f"FCF Bridge — Year {exit_year}", yaxis_title="$M", height=450, showlegend=False)
st.plotly_chart(fig_wf, use_container_width=True)

st.subheader("Debt Paydown & Value Creation")
years = list(range(1, 6))
tranche_colors = {"revolver": "#1abc9c", "term_loan_b": "#3498db", "senior_notes": "#9b59b6", "mezzanine": "#e67e22"}
fig_debt = go.Figure()
for tranche_name, tranche_df in debt_result["tranches"].items():
    balances = tranche_df["ending_balance"].tolist()
    if sum(balances) == 0:
        continue
    fig_debt.add_trace(go.Bar(
        name=tranche_name.replace("_", " ").title(),
        x=years, y=balances,
        marker_color=tranche_colors.get(tranche_name, "#95a5a6"),
    ))
equity_values = []
for y in years:
    ebitda_y = income_df[income_df["year"] == y]["ebitda"].iloc[0]
    debt_y = debt_result["total_debt_by_year"][y - 1]
    equity_values.append(max(ebitda_y * exit_multiple - debt_y, 0))
fig_debt.add_trace(go.Bar(name="Implied Equity Value", x=years, y=equity_values, marker_color="#00d4aa", opacity=0.6))
fig_debt.update_layout(barmode="stack", title="Debt Composition & Implied Equity Value", height=450)
st.plotly_chart(fig_debt, use_container_width=True)

st.subheader("Sensitivity Analysis")
entry_multiples = [7.0, 8.0, 9.0, 10.0, 11.0]
exit_multiples = [7.0, 8.0, 9.0, 10.0, 11.0]
with st.spinner("Computing sensitivity tables..."):
    sensitivity = build_sensitivity_tables(
        ltm_ebitda=ltm_ebitda,
        entry_multiples=entry_multiples,
        exit_multiples=exit_multiples,
        existing_net_debt=existing_net_debt,
        transaction_fees_pct=transaction_fees_pct,
        exit_fees_pct=exit_fees_pct,
        exit_year=exit_year,
        debt_params=debt_params,
        operating_params=operating_params,
    )

sens_col1, sens_col2 = st.columns(2)
with sens_col1:
    irr_df = sensitivity["irr"]
    fig_irr = go.Figure(data=go.Heatmap(
        z=irr_df.values, x=irr_df.columns.tolist(), y=irr_df.index.tolist(),
        colorscale=[[0, "#ff4d4d"], [0.5, "#f5a623"], [1, "#00d4aa"]],
        zmid=20,
        text=[[f"{v:.1f}%" if v is not None else "N/A" for v in row] for row in irr_df.values],
        texttemplate="%{text}",
    ))
    fig_irr.update_layout(xaxis_title="Exit EV/EBITDA", yaxis_title="Entry EV/EBITDA", height=400)
    st.plotly_chart(fig_irr, use_container_width=True)

with sens_col2:
    moic_df = sensitivity["moic"]
    fig_moic = go.Figure(data=go.Heatmap(
        z=moic_df.values, x=moic_df.columns.tolist(), y=moic_df.index.tolist(),
        colorscale=[[0, "#ff4d4d"], [0.5, "#f5a623"], [1, "#00d4aa"]],
        zmid=2.0,
        text=[[f"{v:.2f}x" for v in row] for row in moic_df.values],
        texttemplate="%{text}",
    ))
    fig_moic.update_layout(xaxis_title="Exit EV/EBITDA", yaxis_title="Entry EV/EBITDA", height=400)
    st.plotly_chart(fig_moic, use_container_width=True)

st.subheader("Export")
excel_bytes = export_to_excel(
    entry=entry, sources=sources, income_df=income_df,
    debt_tranches=debt_result["tranches"], debt_summary=debt_result["summary"],
    cash_flow_df=cash_flow_df, exit_result=exit_result, returns=returns,
    sensitivity_irr=sensitivity["irr"], sensitivity_moic=sensitivity["moic"],
)
st.download_button(
    label="Download Excel Model",
    data=excel_bytes,
    file_name="lbo_model.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)

if st.button("Save to Deal Summary", type="primary", key="save_lbo"):
    with st.spinner("Computing max entry multiple at 20% IRR..."):
        max_mult = compute_max_entry_multiple(
            ltm_ebitda, existing_net_debt, transaction_fees_pct,
            exit_year, exit_multiple, exit_fees_pct,
            debt_params, operating_params,
        )
    save_lbo_outputs(
        target={
            "ebitda": ltm_ebitda,
            "revenue": revenue_y0,
            "net_debt": existing_net_debt,
            "tax_rate": tax_rate,
        },
        deal={
            "enterprise_value": entry["enterprise_value"],
            "entry_multiple": entry_multiple,
            "total_debt": sources["total_debt"],
            "sponsor_equity": sources["sponsor_equity"],
        },
        outputs={
            "irr": irr_val,
            "moic": moic_val,
            "entry_ev": entry["enterprise_value"],
            "exit_ev": exit_result["exit_enterprise_value"],
            "max_entry_multiple": max_mult,
        },
        snapshot={
            "entry": entry,
            "sources": sources,
            "income_df": income_df,
            "debt_summary": debt_result["summary"],
            "debt_tranches": debt_result["tranches"],
            "cash_flow_df": cash_flow_df,
            "exit_result": exit_result,
            "returns": returns,
            "sensitivity": sensitivity,
            "entry_leverage": sources["leverage"],
            "exit_leverage": exit_result["exit_leverage"],
            "fcf_shortfall_years": projection["fcf_shortfall_years"],
            "ltm_ebitda": ltm_ebitda,
            "existing_net_debt": existing_net_debt,
            "debt_params": debt_params,
            "operating_params": operating_params,
            "exit_year": exit_year,
            "exit_multiple": exit_multiple,
            "exit_fees_pct": exit_fees_pct,
            "transaction_fees_pct": transaction_fees_pct,
        },
    )
    st.success("LBO outputs saved to Deal Summary.")
