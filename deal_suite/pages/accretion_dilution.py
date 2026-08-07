"""M&A Accretion / Dilution Analyzer page."""

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from shared.calculations import compute_breakeven_offer_price
from shared.import_bootstrap import setup_ma_imports
from shared.state import init_state, linked_badge_html, register_linked_field, save_ad_outputs

setup_ma_imports()

from logic.deal_structure import AcquirerFinancials, DealInputs, TargetFinancials  # noqa: E402
from logic.eps_analysis import run_eps_analysis  # noqa: E402
from logic.purchase_price import calculate_offer_price  # noqa: E402
from logic.sensitivity import generate_sensitivity_table  # noqa: E402
from export import export_to_excel  # noqa: E402
from formatters import (  # noqa: E402
    format_currency,
    format_currency_per_share,
    format_multiple,
    format_pct,
    format_shares,
)

init_state()
tc = st.session_state.TARGET_COMPANY
lbo = st.session_state.LBO_OUTPUTS
deal_struct = st.session_state.DEAL_STRUCTURE

if tc.get("share_price"):
    register_linked_field("tgt_price", "DCF + Comps")
if tc.get("shares_outstanding"):
    register_linked_field("tgt_shares", "DCF + Comps")
if lbo.get("entry_ev"):
    register_linked_field("ad_ev_hint", "LBO Model")

st.title("M&A Accretion / Dilution Analyzer")
st.caption("Model whether a proposed acquisition is accretive or dilutive to the acquirer's EPS.")

with st.sidebar:
    st.header("Settings")
    synergy_year = st.radio("Synergy Year", options=["Year 1", "Year 2"])
    st.divider()
    if st.button("Load Demo Inputs", use_container_width=True):
        st.session_state["demo_loaded"] = True

if lbo.get("entry_ev") and tc.get("ebitda"):
    implied_ev = lbo["entry_ev"]
    ev_ebitda = implied_ev / tc["ebitda"] if tc["ebitda"] else None
    st.info(
        f"LBO linked enterprise value: ${implied_ev:,.1f}M"
        + (f" ({ev_ebitda:.1f}x EBITDA)" if ev_ebitda else "")
    )

col_a, col_b = st.columns(2)

with col_a:
    st.subheader("1. Acquirer Financials")
    acq_net_income = st.number_input("Net Income ($M)", value=500.0, step=10.0, key="acq_ni")
    acq_shares = st.number_input("Shares Outstanding (M)", value=200.0, step=1.0, key="acq_shares")
    acq_eps = acq_net_income / acq_shares if acq_shares else 0.0
    st.metric("EPS ($)", format_currency_per_share(acq_eps))
    acq_share_price = st.number_input("Share Price ($)", value=50.0, step=1.0, key="acq_price")
    st.metric("Market Cap ($M)", format_currency(acq_share_price * acq_shares))
    acq_cash = st.number_input("Cash on Hand ($M)", value=1000.0, step=50.0, key="acq_cash")
    acq_cost_of_debt = st.number_input("Cost of Debt (%)", value=4.0, step=0.1, key="acq_cod")
    default_acq_tax = float(tc["tax_rate"]) if tc.get("tax_rate") else 25.0
    acq_tax_rate = st.number_input("Tax Rate (%)", value=default_acq_tax, step=0.5, key="acq_tax")

with col_b:
    st.subheader("2. Target Financials")
    tgt_net_income = st.number_input("Net Income ($M)", value=100.0, step=10.0, key="tgt_ni")
    default_shares = float(tc["shares_outstanding"]) if tc.get("shares_outstanding") else 50.0
    tgt_shares = st.number_input("Shares Outstanding (M)", value=default_shares, step=1.0, key="tgt_shares")
    if tc.get("shares_outstanding"):
        st.markdown(linked_badge_html("tgt_shares"), unsafe_allow_html=True)
    tgt_eps = tgt_net_income / tgt_shares if tgt_shares else 0.0
    st.metric("EPS ($)", format_currency_per_share(tgt_eps))
    default_price = float(tc["share_price"]) if tc.get("share_price") else 30.0
    tgt_share_price = st.number_input("Share Price ($)", value=default_price, step=1.0, key="tgt_price")
    if tc.get("share_price"):
        st.markdown(linked_badge_html("tgt_price"), unsafe_allow_html=True)
    st.metric("Market Cap ($M)", format_currency(tgt_share_price * tgt_shares))
    offer_premium = st.number_input("Offer Premium (%)", value=30.0, step=1.0, key="premium")

st.divider()
col_c, col_d = st.columns(2)

with col_c:
    st.subheader("3. Deal Structure")
    calc_offer_price = calculate_offer_price(tgt_share_price, offer_premium)
    use_override = st.checkbox("Override offer price per share", value=False)
    if use_override:
        offer_price = st.number_input(
            "Offer Price Per Share ($)", value=calc_offer_price, step=0.5, key="offer_override",
        )
        offer_override = offer_price
    else:
        offer_price = calc_offer_price
        st.metric("Offer Price Per Share ($)", format_currency_per_share(offer_price))
        offer_override = None

    total_equity_value = offer_price * tgt_shares
    st.metric("Total Equity Offer Value ($M)", format_currency(total_equity_value))

    if lbo.get("entry_ev") and tc.get("net_debt") is not None and tgt_shares:
        lbo_implied_equity = lbo["entry_ev"] - tc["net_debt"]
        lbo_implied_price = lbo_implied_equity / tgt_shares if tgt_shares else None
        if lbo_implied_price:
            st.caption(
                f"LBO-implied equity value: ${lbo_implied_equity:,.1f}M "
                f"(${lbo_implied_price:,.2f}/sh) "
                f"{linked_badge_html('ad_ev_hint')}",
                unsafe_allow_html=True,
            )

    pct_stock = st.slider("% Financed with Stock", 0, 100, 50, key="pct_stock")
    pct_debt = st.slider("% Financed with Debt", 0, 100, 30, key="pct_debt")
    pct_cash = 100 - pct_stock - pct_debt
    st.metric("% Financed with Cash (auto)", f"{pct_cash:.0f}%")
    debt_rate = st.number_input("Debt Interest Rate (%)", value=5.0, step=0.1, key="debt_rate")
    cash_yield = st.number_input("Cash Yield on Lost Interest (%)", value=2.0, step=0.1, key="cash_yield")
    new_shares = (total_equity_value * pct_stock / 100) / acq_share_price if pct_stock > 0 and acq_share_price > 0 else 0.0
    st.metric("New Shares Issued (M)", format_shares(new_shares))

with col_d:
    st.subheader("4. Synergies & Adjustments")
    cost_synergies = st.number_input("Pre-Tax Cost Synergies ($M)", value=20.0, step=1.0, key="cost_syn")
    rev_synergies = st.number_input("Revenue Synergies ($M)", value=0.0, step=1.0, key="rev_syn")
    rev_syn_margin = st.number_input("Revenue Synergy Margin (%)", value=30.0, step=1.0, key="rev_margin")
    synergy_phase_in = st.number_input(
        "Synergy Phase-In (%)",
        value=50.0 if synergy_year == "Year 1" else 100.0,
        min_value=0.0, max_value=100.0, step=5.0,
        key=f"phase_in_{synergy_year}",
    )
    txn_costs = st.number_input("One-Time Transaction Costs ($M)", value=0.0, step=1.0, key="txn_costs")
    amortization = st.number_input("Amortization of Intangibles ($M/yr)", value=5.0, step=1.0, key="amort")

acquirer = AcquirerFinancials(
    net_income=acq_net_income, shares_outstanding=acq_shares, share_price=acq_share_price,
    cash_on_hand=acq_cash, cost_of_debt_pct=acq_cost_of_debt, tax_rate_pct=acq_tax_rate,
)
target = TargetFinancials(
    net_income=tgt_net_income, shares_outstanding=tgt_shares,
    share_price=tgt_share_price, offer_premium_pct=offer_premium,
)
deal = DealInputs(
    offer_price_override=offer_override, pct_stock=pct_stock, pct_debt=pct_debt,
    debt_interest_rate_pct=debt_rate, cash_yield_pct=cash_yield,
    pre_tax_cost_synergies=cost_synergies, revenue_synergies=rev_synergies,
    revenue_synergy_margin_pct=rev_syn_margin, synergy_phase_in_pct=synergy_phase_in,
    one_time_transaction_costs=txn_costs, amortization_intangibles=amortization,
)

financing_valid = pct_stock + pct_debt <= 100
if not financing_valid:
    st.error(f"Financing mix exceeds 100%: Stock ({pct_stock}%) + Debt ({pct_debt}%) = {pct_stock + pct_debt}%.")

if financing_valid:
    result = run_eps_analysis(acquirer, target, deal)
    if not result.is_valid:
        st.error(result.validation_error)
    else:
        st.divider()
        pct_display = result.eps_change_pct
        if result.is_accretive:
            headline, banner_class = f"Accretive {format_pct(pct_display, signed=True)}", "headline-accretive"
        elif result.is_dilutive:
            headline, banner_class = f"Dilutive {format_pct(pct_display, signed=True)}", "headline-dilutive"
        else:
            headline, banner_class = "Breakeven — No EPS Impact", "headline-breakeven"

        st.markdown(
            f'<div class="headline-banner {banner_class}"><h1>{headline}</h1></div>',
            unsafe_allow_html=True,
        )

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Standalone EPS", format_currency_per_share(result.standalone_eps))
        m2.metric("Pro Forma EPS", format_currency_per_share(result.pro_forma_eps))
        m3.metric("EPS Change ($)", format_currency_per_share(result.eps_change_dollar), delta=format_pct(pct_display, signed=True))
        purchase = result.purchase_price
        m4.metric("Implied P/E Paid", format_multiple(purchase.implied_pe_multiple))

        st.subheader("EPS Bridge")
        bridge = result.bridge_items
        fig_waterfall = go.Figure(go.Waterfall(
            name="EPS Bridge", orientation="v",
            measure=[item.measure for item in bridge],
            x=[item.label for item in bridge],
            y=[item.value for item in bridge],
            connector={"line": {"color": "rgb(100, 100, 100)"}},
            increasing={"marker": {"color": "#00d4aa"}},
            decreasing={"marker": {"color": "#ff4d4d"}},
            totals={"marker": {"color": "#2C3E50"}},
        ))
        fig_waterfall.update_layout(yaxis_title="EPS ($)", showlegend=False, height=450)
        st.plotly_chart(fig_waterfall, use_container_width=True)

        st.subheader("Deal Summary")
        fin = result.financing
        st.table({
            "Metric": [
                "Offer Price Per Share", "Offer Premium", "Total Transaction Value",
                "% Stock / % Cash / % Debt", "New Shares Issued", "Implied P/E Multiple Paid",
                "Acquirer Standalone EPS", "Pro Forma EPS",
                "EPS Accretion / (Dilution) $", "EPS Accretion / (Dilution) %",
            ],
            "Value": [
                format_currency_per_share(purchase.offer_price_per_share),
                format_pct(purchase.offer_premium_pct),
                format_currency(purchase.total_equity_value),
                f"{fin.pct_stock:.0f}% / {fin.pct_cash:.0f}% / {fin.pct_debt:.0f}%",
                format_shares(fin.new_shares_issued),
                format_multiple(purchase.implied_pe_multiple),
                format_currency_per_share(result.standalone_eps),
                format_currency_per_share(result.pro_forma_eps),
                format_currency_per_share(result.eps_change_dollar),
                format_pct(result.eps_change_pct, signed=True),
            ],
        })

        st.subheader("Sensitivity Analysis")
        premium_labels, stock_labels, sens_matrix = generate_sensitivity_table(acquirer, target, deal)
        text_matrix = [
            [format_pct(sens_matrix[i, j], signed=True) if np.isfinite(sens_matrix[i, j]) else "N/A"
             for j in range(len(stock_labels))]
            for i in range(len(premium_labels))
        ]
        fig_heatmap = go.Figure(data=go.Heatmap(
            z=sens_matrix,
            x=[f"{s:.0f}%" for s in stock_labels],
            y=[f"{p:.0f}%" for p in premium_labels],
            text=text_matrix, texttemplate="%{text}",
            colorscale=[[0.0, "#ff4d4d"], [0.5, "#1c1f26"], [1.0, "#00d4aa"]],
            zmid=0, colorbar=dict(title="EPS Change %"),
        ))
        fig_heatmap.update_layout(xaxis_title="% Stock Consideration", yaxis_title="Offer Premium", height=400)
        st.plotly_chart(fig_heatmap, use_container_width=True)

        st.subheader("Export")
        inputs_dict = {
            "Acquirer": {
                "Net Income ($M)": acq_net_income, "Shares Outstanding (M)": acq_shares,
                "Share Price ($)": acq_share_price, "Cash on Hand ($M)": acq_cash,
                "Cost of Debt (%)": acq_cost_of_debt, "Tax Rate (%)": acq_tax_rate,
            },
            "Target": {
                "Net Income ($M)": tgt_net_income, "Shares Outstanding (M)": tgt_shares,
                "Share Price ($)": tgt_share_price, "Offer Premium (%)": offer_premium,
            },
            "Deal Structure": {
                "Offer Price Per Share ($)": purchase.offer_price_per_share,
                "% Stock": pct_stock, "% Cash": pct_cash, "% Debt": pct_debt,
                "Debt Interest Rate (%)": debt_rate,
            },
            "Synergies": {
                "Pre-Tax Cost Synergies ($M)": cost_synergies,
                "Revenue Synergies ($M)": rev_synergies,
                "Synergy Phase-In (%)": synergy_phase_in,
                "Amortization ($M/yr)": amortization,
            },
        }
        excel_buffer = export_to_excel(inputs_dict, result, premium_labels, stock_labels, sens_matrix)
        st.download_button(
            label="Export to Excel",
            data=excel_buffer,
            file_name="ma_accretion_dilution_model.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        if st.button("Save to Deal Summary", type="primary", key="save_ad"):
            breakeven = compute_breakeven_offer_price(acquirer, target, deal, run_eps_analysis)
            bridge_table = [["EPS Bridge Item", "Value ($)"]] + [
                [item.label, item.value] for item in result.bridge_items
            ]
            save_ad_outputs(
                deal={
                    "enterprise_value": lbo.get("entry_ev") or deal_struct.get("enterprise_value"),
                    "offer_premium": offer_premium,
                    "pct_stock": pct_stock,
                    "pct_cash": pct_cash,
                    "pct_debt": pct_debt,
                },
                outputs={
                    "pro_forma_eps": result.pro_forma_eps,
                    "eps_accretion_pct": result.eps_change_pct,
                    "is_accretive": result.is_accretive,
                    "breakeven_offer_price": breakeven,
                    "offer_price": purchase.offer_price_per_share,
                    "implied_pe": purchase.implied_pe_multiple,
                },
                snapshot={
                    "result": result,
                    "inputs_dict": inputs_dict,
                    "bridge_table": bridge_table,
                    "premium_labels": premium_labels,
                    "stock_labels": stock_labels,
                    "sens_matrix": sens_matrix,
                    "acquirer": acquirer,
                    "target": target,
                    "deal": deal,
                },
            )
            st.success("A/D outputs saved to Deal Summary.")
