"""DCF + Comps valuation page."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from shared.import_bootstrap import setup_dcf_imports
from shared.state import init_state, linked_badge_html, register_linked_field, save_dcf_outputs

setup_dcf_imports()

from config import (  # noqa: E402
    DEFAULT_ERP,
    DEFAULT_TAX_RATE,
    DEFAULT_TERMINAL_GROWTH,
    FMP_API_KEY,
    PROJECTION_YEARS,
)
from logic.comps.api_client import FMPClient  # noqa: E402
from logic.comps.implied_value import (  # noqa: E402
    calculate_implied_values,
    get_comps_football_field_range,
)
from logic.comps.multiples import (  # noqa: E402
    build_comps_table,
    calculate_multiples,
    get_peer_statistics,
)
from logic.dcf.dcf_engine import (  # noqa: E402
    DCFInputs,
    build_sensitivity_table,
    build_value_bridge,
    get_dcf_football_field_range,
    run_dcf,
)
from logic.dcf.revenue_model import build_growth_margin_arrays  # noqa: E402
from logic.dcf.wacc import calculate_wacc  # noqa: E402
from export import export_comps_to_excel, export_dcf_to_excel  # noqa: E402
from formatters import format_currency, format_percent, format_price  # noqa: E402
from validators import parse_ticker_list, validate_dcf_inputs  # noqa: E402
from logic.football_field import (  # noqa: E402
    build_football_field_data,
    create_football_field_chart,
)

init_state()

if "dcf_result" not in st.session_state:
    st.session_state.dcf_result = None
if "comps_result" not in st.session_state:
    st.session_state.comps_result = None
if "api_warnings" not in st.session_state:
    st.session_state.api_warnings = []

tc = st.session_state.TARGET_COMPANY
if tc.get("name"):
    register_linked_field("dcf_company_name_input", "DCF + Comps")
if tc.get("share_price"):
    register_linked_field("dcf_price", "DCF + Comps")
if tc.get("shares_outstanding"):
    register_linked_field("dcf_shares", "DCF + Comps")
if tc.get("net_debt") is not None:
    register_linked_field("dcf_net_debt", "DCF + Comps")
if tc.get("tax_rate"):
    register_linked_field("dcf_tax", "DCF + Comps")
if tc.get("revenue"):
    register_linked_field("dcf_revenue", "DCF + Comps")

with st.sidebar:
    st.header("Settings")
    api_key = st.text_input(
        "FMP API Key",
        value=st.session_state.get("fmp_api_key", FMP_API_KEY),
        type="password",
        help="Get a free key at financialmodelingprep.com",
    )
    st.session_state.fmp_api_key = api_key
    if st.button("Clear API Cache"):
        st.session_state.fmp_cache = {}
        st.success("Cache cleared.")
    st.divider()
    st.caption("FMP free tier: 250 API calls/day. Responses are cached in session.")

st.title("DCF + Comparable Company Analysis")
st.caption("Investment banking valuation tool — DCF, Comps, and Football Field")

tab_dcf, tab_comps, tab_football = st.tabs([
    "DCF Model",
    "Comps Analysis",
    "Football Field",
])

with tab_dcf:
    st.header("Discounted Cash Flow Model")

    st.subheader("Company Basics")
    col1, col2, col3 = st.columns(3)
    with col1:
        default_name = tc.get("name") or "Microsoft"
        company_name = st.text_input("Company Name", value=default_name, key="dcf_company_name_input")
        if tc.get("name"):
            st.markdown(linked_badge_html("dcf_company_name_input"), unsafe_allow_html=True)

        default_price = float(tc["share_price"]) if tc.get("share_price") else 420.0
        current_price = st.number_input(
            "Current Share Price ($)", value=default_price, min_value=0.01, key="dcf_price"
        )
        if tc.get("share_price"):
            st.markdown(linked_badge_html("dcf_price"), unsafe_allow_html=True)

        default_shares = float(tc["shares_outstanding"]) if tc.get("shares_outstanding") else 7430.0
        shares_outstanding = st.number_input(
            "Shares Outstanding (M)", value=default_shares, min_value=0.01, key="dcf_shares"
        )
        if tc.get("shares_outstanding"):
            st.markdown(linked_badge_html("dcf_shares"), unsafe_allow_html=True)

    with col2:
        default_nd = float(tc["net_debt"]) if tc.get("net_debt") is not None else -50000.0
        net_debt = st.number_input(
            "Net Debt ($M)", value=default_nd,
            help="Total debt minus cash. Negative = net cash.", key="dcf_net_debt",
        )
        if tc.get("net_debt") is not None:
            st.markdown(linked_badge_html("dcf_net_debt"), unsafe_allow_html=True)

        default_tax = float(tc["tax_rate"]) if tc.get("tax_rate") else DEFAULT_TAX_RATE
        tax_rate = st.number_input(
            "Tax Rate (%)", value=default_tax, min_value=0.0, max_value=100.0, key="dcf_tax"
        ) / 100
        if tc.get("tax_rate"):
            st.markdown(linked_badge_html("dcf_tax"), unsafe_allow_html=True)
        fiscal_year_end = st.text_input("Fiscal Year End", value="June 30")

    with col3:
        default_rev = float(tc["revenue"]) if tc.get("revenue") else 245100.0
        base_revenue = st.number_input(
            "Base Revenue ($M)", value=default_rev, min_value=0.0, key="dcf_revenue",
            help="LTM or most recent fiscal year revenue",
        )
        if tc.get("revenue"):
            st.markdown(linked_badge_html("dcf_revenue"), unsafe_allow_html=True)

    st.subheader("Revenue & Margin Projections (Years 1–5)")
    projection_mode = st.radio("Projection Mode", ["Simple", "Advanced"], horizontal=True)

    if projection_mode == "Simple":
        sc1, sc2 = st.columns(2)
        default_margin_pct = (tc["ebitda_margin"] * 100) if tc.get("ebitda_margin") else 40.0
        with sc1:
            simple_growth = st.number_input("Revenue Growth (%)", value=10.0) / 100
        with sc2:
            simple_margin = st.number_input("EBITDA Margin (%)", value=default_margin_pct) / 100
        per_year_growth = [simple_growth] * PROJECTION_YEARS
        per_year_margin = [simple_margin] * PROJECTION_YEARS
    else:
        st.markdown("**Per-Year Assumptions**")
        growth_cols = st.columns(5)
        margin_cols = st.columns(5)
        default_growths = [12.0, 11.0, 10.0, 9.0, 8.0]
        default_margins = [40.0] * 5
        per_year_growth, per_year_margin = [], []
        for i in range(PROJECTION_YEARS):
            with growth_cols[i]:
                per_year_growth.append(
                    st.number_input(f"Y{i+1} Growth (%)", value=default_growths[i], key=f"growth_y{i}") / 100
                )
            with margin_cols[i]:
                per_year_margin.append(
                    st.number_input(f"Y{i+1} Margin (%)", value=default_margins[i], key=f"margin_y{i}") / 100
                )

    st.markdown("**D&A, Capex & Working Capital (% of Revenue)**")
    da_pct, capex_pct, wc_pct = [], [], []
    for i in range(PROJECTION_YEARS):
        dc = st.columns(3)
        with dc[0]:
            da_pct.append(st.number_input(f"Y{i+1} D&A (%)", value=3.0, key=f"da_y{i}") / 100)
        with dc[1]:
            capex_pct.append(st.number_input(f"Y{i+1} Capex (%)", value=5.0, key=f"capex_y{i}") / 100)
        with dc[2]:
            wc_pct.append(st.number_input(f"Y{i+1} ΔWC (%)", value=1.0, key=f"wc_y{i}") / 100)

    st.subheader("WACC Calculator")
    wc1, wc2, wc3 = st.columns(3)
    with wc1:
        risk_free = st.number_input("Risk-Free Rate (%)", value=4.5) / 100
        erp = st.number_input("Equity Risk Premium (%)", value=DEFAULT_ERP) / 100
    with wc2:
        beta = st.number_input("Beta (Levered)", value=0.95, min_value=0.0)
        pre_tax_debt = st.number_input("Pre-Tax Cost of Debt (%)", value=4.0) / 100
    with wc3:
        debt_weight = st.number_input("Debt / (Debt + Equity)", value=0.15, min_value=0.0, max_value=1.0)

    wacc_preview = calculate_wacc(risk_free, erp, beta, pre_tax_debt, tax_rate, debt_weight)
    wm1, wm2, wm3 = st.columns(3)
    wm1.metric("Cost of Equity", f"{wacc_preview.cost_of_equity * 100:.2f}%")
    wm2.metric("WACC", f"{wacc_preview.wacc * 100:.2f}%")
    wm3.metric("Unlevered Beta", f"{wacc_preview.unlevered_beta:.2f}")

    st.subheader("Terminal Value")
    tc1, tc2 = st.columns(2)
    with tc1:
        terminal_growth = st.number_input("Terminal Growth Rate (%)", value=DEFAULT_TERMINAL_GROWTH) / 100
    with tc2:
        exit_multiple = st.number_input("Exit EV/EBITDA Multiple (x)", value=18.0, min_value=0.1)

    terminal_method = st.radio(
        "Terminal Value Method for Main Output",
        ["gordon_growth", "exit_multiple"],
        format_func=lambda x: "Gordon Growth (Perpetuity)" if x == "gordon_growth" else "Exit Multiple",
        horizontal=True,
    )

    if st.button("Run DCF", type="primary", key="run_dcf"):
        growth_margin = build_growth_margin_arrays(
            "simple" if projection_mode == "Simple" else "advanced",
            simple_growth if projection_mode == "Simple" else 0,
            simple_margin if projection_mode == "Simple" else 0,
            per_year_growth,
            per_year_margin,
            PROJECTION_YEARS,
        )
        dcf_inputs = DCFInputs(
            company_name=company_name,
            current_price=current_price,
            shares_outstanding=shares_outstanding,
            net_debt=net_debt,
            tax_rate=tax_rate,
            base_revenue=base_revenue,
            revenue_growth_rates=growth_margin["revenue_growth"],
            ebitda_margins=growth_margin["ebitda_margin"],
            da_pct=da_pct,
            capex_pct=capex_pct,
            wc_change_pct=wc_pct,
            risk_free_rate=risk_free,
            equity_risk_premium=erp,
            beta=beta,
            pre_tax_cost_of_debt=pre_tax_debt,
            debt_weight=debt_weight,
            terminal_growth=terminal_growth,
            exit_multiple=exit_multiple,
            terminal_method=terminal_method,
        )
        errors = validate_dcf_inputs(
            shares_outstanding, current_price, wacc_preview.wacc, terminal_growth, terminal_method,
        )
        if errors:
            for err in errors:
                st.error(err)
        else:
            try:
                result = run_dcf(dcf_inputs)
                st.session_state.dcf_result = result
                st.session_state.dcf_company_name = company_name
                st.session_state.dcf_current_price = current_price
                for w in result.warnings:
                    st.warning(w)
                st.success("DCF model complete.")
            except ValueError as e:
                st.error(str(e))

    if st.session_state.dcf_result:
        result = st.session_state.dcf_result
        tv = result.terminal_value
        st.divider()
        st.subheader("DCF Summary")

        term_label = (
            f"{result.inputs.terminal_growth * 100:.1f}%"
            if result.inputs.terminal_method == "gordon_growth"
            else f"{result.inputs.exit_multiple:.1f}x"
        )
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("WACC", format_percent(result.wacc_result.wacc * 100))
        m2.metric("Terminal Assumption", term_label)
        m3.metric("Implied Share Price", format_price(result.implied_price))
        m4.metric("Premium / (Discount)", format_percent(result.premium_discount_pct))

        m5, m6, m7, m8 = st.columns(4)
        m5.metric("Enterprise Value", format_currency(result.enterprise_value))
        m6.metric("Equity Value", format_currency(result.equity_value))
        m7.metric("PV of FCFs", format_currency(result.sum_pv_fcfs))
        m8.metric("% EV from Terminal", format_percent(result.tv_pct_of_ev))

        st.markdown("**Terminal Value Comparison**")
        tv_df = pd.DataFrame({
            "Method": ["Gordon Growth", "Exit Multiple"],
            "Terminal Value ($M)": [tv.gordon_growth_tv, tv.exit_multiple_tv],
            "Implied Growth Rate": [
                f"{result.inputs.terminal_growth * 100:.2f}%",
                f"{tv.implied_growth_from_exit * 100:.2f}%" if tv.implied_growth_from_exit else "N/A",
            ],
        })
        st.dataframe(tv_df, use_container_width=True, hide_index=True)

        st.subheader("Projected Free Cash Flows")
        display_fcf = result.fcf_table.copy()
        display_cols = [
            "Year", "Revenue", "EBITDA", "EBIT", "NOPAT", "D&A",
            "Capex", "Change_in_WC", "Unlevered_FCF", "Discount_Factor", "PV_of_FCF",
        ]
        display_fcf = display_fcf[display_cols]
        display_fcf.columns = [
            "Year", "Revenue", "EBITDA", "EBIT", "NOPAT", "D&A",
            "Capex", "ΔWC", "Unlevered FCF", "Discount Factor", "PV of FCF",
        ]
        st.dataframe(
            display_fcf.style.format({c: "{:,.1f}" for c in display_fcf.columns if c != "Year"}).format(
                {"Discount Factor": "{:.4f}"}
            ),
            use_container_width=True,
            hide_index=True,
        )

        st.subheader("Sensitivity Analysis — Implied Share Price")
        use_exit = result.inputs.terminal_method == "exit_multiple"
        sensitivity = build_sensitivity_table(result, use_exit_multiple=use_exit)
        fig_heat = go.Figure(data=go.Heatmap(
            z=sensitivity.values,
            x=sensitivity.columns.tolist(),
            y=sensitivity.index.tolist(),
            colorscale=[[0, "#ff4d4d"], [0.5, "#1c1f26"], [1, "#00d4aa"]],
            zmid=current_price,
            text=[[f"${v:,.0f}" if not np.isnan(v) else "" for v in row] for row in sensitivity.values],
            texttemplate="%{text}",
            textfont={"size": 11},
        ))
        ylabel = "Exit Multiple" if use_exit else "Terminal Growth"
        fig_heat.update_layout(
            title=f"Implied Share Price Sensitivity (vs. Current ${current_price:,.2f})",
            xaxis_title=ylabel,
            yaxis_title="WACC",
            height=400,
            paper_bgcolor="#0f1117",
            plot_bgcolor="#1c1f26",
            font=dict(color="#e8eaed"),
        )
        st.plotly_chart(fig_heat, use_container_width=True)

        st.subheader("Value Bridge")
        bridge = build_value_bridge(result)
        fig_wf = go.Figure(go.Waterfall(
            x=["PV of FCFs", "PV of Terminal Value", "Enterprise Value", "Net Debt", "Equity Value"],
            y=[bridge["PV of FCFs"], bridge["PV of Terminal Value"], 0, bridge["Net Debt"], 0],
            measure=["relative", "relative", "total", "relative", "total"],
            text=[
                f"${bridge['PV of FCFs']:,.0f}M",
                f"${bridge['PV of Terminal Value']:,.0f}M",
                f"${bridge['Enterprise Value']:,.0f}M",
                f"${bridge['Net Debt']:,.0f}M",
                f"${bridge['Equity Value']:,.0f}M",
            ],
            textposition="outside",
            connector={"line": {"color": "gray"}},
        ))
        fig_wf.update_layout(title="DCF Value Bridge ($M)", height=450, showlegend=False)
        st.plotly_chart(fig_wf, use_container_width=True)

        summary_dict = {
            "WACC": f"{result.wacc_result.wacc * 100:.2f}%",
            "Implied Price": result.implied_price,
            "Enterprise Value ($M)": result.enterprise_value,
            "Equity Value ($M)": result.equity_value,
            "Premium/Discount (%)": result.premium_discount_pct,
        }
        excel_bytes = export_dcf_to_excel(summary_dict, display_fcf, sensitivity)
        st.download_button(
            "Download DCF Excel",
            data=excel_bytes,
            file_name=f"{company_name}_DCF.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        if st.button("Save to Deal Summary", type="primary", key="save_dcf"):
            dcf_ranges = get_dcf_football_field_range(result)
            all_prices = []
            for vals in dcf_ranges.values():
                all_prices.extend([vals["low"], vals["high"]])
            ebitda_y1 = float(result.fcf_table["EBITDA"].iloc[0])
            margin = (
                ebitda_y1 / float(result.fcf_table["Revenue"].iloc[0])
                if result.fcf_table["Revenue"].iloc[0]
                else None
            )
            save_dcf_outputs(
                target={
                    "name": company_name,
                    "revenue": base_revenue,
                    "ebitda": ebitda_y1,
                    "ebitda_margin": margin,
                    "net_debt": net_debt,
                    "shares_outstanding": shares_outstanding,
                    "share_price": current_price,
                    "tax_rate": tax_rate * 100,
                },
                outputs={
                    "implied_share_price_low": min(all_prices) if all_prices else result.implied_price,
                    "implied_share_price_high": max(all_prices) if all_prices else result.implied_price,
                    "implied_ev": result.enterprise_value,
                    "wacc": result.wacc_result.wacc * 100,
                },
                dcf_result=result,
                comps_result=st.session_state.comps_result,
                dcf_ranges=dcf_ranges,
            )
            st.session_state["dcf_sensitivity"] = sensitivity
            st.success("DCF outputs saved to Deal Summary.")

with tab_comps:
    st.header("Comparable Company Analysis")
    cc1, cc2 = st.columns(2)
    with cc1:
        target_ticker = st.text_input("Target Company Ticker", value="MSFT").upper()
    with cc2:
        peer_tickers_str = st.text_input(
            "Peer Tickers (comma-separated)",
            value="AAPL, GOOGL, META, ORCL, CRM",
        )
    period_toggle = st.radio("Financial Period", ["LTM", "NTM"], horizontal=True)

    if st.button("Run Comps", type="primary", key="run_comps"):
        if not api_key:
            st.error("Please enter your FMP API key in the sidebar.")
        else:
            peer_tickers = parse_ticker_list(peer_tickers_str)
            all_tickers = [target_ticker] + [t for t in peer_tickers if t != target_ticker]
            warnings, companies = [], []
            try:
                client = FMPClient(api_key)
            except ValueError as e:
                st.error(str(e))
                client = None
            if client:
                progress = st.progress(0, text="Fetching data...")
                for i, ticker in enumerate(all_tickers):
                    try:
                        raw = client.fetch_company_data(ticker, period=period_toggle)
                        if raw.get("warnings"):
                            warnings.extend(raw["warnings"])
                        if raw.get("price"):
                            mult = calculate_multiples(raw)
                            companies.append(mult)
                        else:
                            warnings.append(f"Skipped {ticker}: insufficient data.")
                    except ConnectionError as e:
                        warnings.append(f"Skipped {ticker}: {e}")
                    progress.progress((i + 1) / len(all_tickers), text=f"Fetched {ticker}...")
                progress.empty()
                if companies:
                    comps_table = build_comps_table(companies, target_ticker)
                    peer_stats = get_peer_statistics(companies, target_ticker)
                    target_data = next((c for c in companies if c["ticker"] == target_ticker), None)
                    implied_df = pd.DataFrame()
                    if target_data and peer_stats:
                        implied_df = calculate_implied_values(target_data, peer_stats)
                    week_52 = client.get_52_week_range(target_ticker)
                    st.session_state.comps_result = {
                        "companies": companies,
                        "comps_table": comps_table,
                        "peer_stats": peer_stats,
                        "target": target_data,
                        "implied": implied_df,
                        "week_52": week_52,
                        "target_ticker": target_ticker,
                    }
                    st.session_state.api_warnings = warnings
                    st.success(f"Comps analysis complete for {len(companies)} companies.")
                else:
                    st.error("No company data retrieved. Check tickers and API key.")
                for w in warnings:
                    st.warning(w)

    if st.session_state.comps_result:
        comps = st.session_state.comps_result
        target_ticker = comps["target_ticker"]
        target = comps["target"]
        st.divider()
        st.subheader("Peer Comparison")
        display_table = comps["comps_table"].copy()
        for col in ["rev_growth", "ebitda_margin", "net_margin"]:
            if col in display_table.columns:
                display_table[col] = display_table[col].apply(
                    lambda x: f"{x * 100:.1f}%" if pd.notna(x) else ""
                )
        for col in ["ev_revenue", "ev_ebitda", "pe", "pb"]:
            if col in display_table.columns:
                display_table[col] = display_table[col].apply(
                    lambda x: f"{x:.1f}x" if pd.notna(x) else "N/A"
                )
        for col in ["market_cap", "enterprise_value"]:
            if col in display_table.columns:
                display_table[col] = display_table[col].apply(
                    lambda x: f"${x:,.0f}M" if pd.notna(x) else ""
                )
        rename_map = {
            "ticker": "Company", "market_cap": "Mkt Cap", "enterprise_value": "EV",
            "ev_revenue": "EV/Rev", "ev_ebitda": "EV/EBITDA", "pe": "P/E", "pb": "P/B",
            "rev_growth": "Rev Growth", "ebitda_margin": "EBITDA Margin", "net_margin": "Net Margin",
        }
        display_table = display_table.rename(columns=rename_map)
        show_cols = [c for c in [
            "Company", "Mkt Cap", "EV", "EV/Rev", "EV/EBITDA", "P/E", "P/B",
            "Rev Growth", "EBITDA Margin",
        ] if c in display_table.columns]
        st.dataframe(display_table[show_cols], use_container_width=True, hide_index=True)

        if not comps["implied"].empty:
            st.subheader("Implied Valuation from Comps")
            imp = comps["implied"].copy()
            imp["Implied EV ($M)"] = imp["Implied EV ($M)"].apply(
                lambda x: f"${x:,.0f}M" if pd.notna(x) else "N/A"
            )
            imp["Implied Share Price ($)"] = imp["Implied Share Price ($)"].apply(
                lambda x: f"${x:,.2f}" if pd.notna(x) else "N/A"
            )
            imp["vs. Current (%)"] = imp["vs. Current (%)"].apply(
                lambda x: f"{x:+.1f}%" if pd.notna(x) else "N/A"
            )
            imp["Multiple"] = imp["Multiple"].apply(lambda x: f"{x:.1f}x" if pd.notna(x) else "N/A")
            st.dataframe(imp, use_container_width=True, hide_index=True)

        if target and len(comps["companies"]) > 1:
            st.subheader("Quality vs. Valuation")
            peers = [c for c in comps["companies"] if c["ticker"] != target_ticker]
            fig_scatter = go.Figure()
            fig_scatter.add_trace(go.Scatter(
                x=[p["ebitda_margin"] * 100 if pd.notna(p.get("ebitda_margin")) else None for p in peers],
                y=[p["ev_ebitda"] if pd.notna(p.get("ev_ebitda")) else None for p in peers],
                mode="markers+text",
                text=[p["ticker"] for p in peers],
                textposition="top center",
                marker=dict(size=12, color="#00d4aa", line=dict(width=1, color="#00d4aa")),
                name="Peers",
            ))
            if pd.notna(target.get("ebitda_margin")) and pd.notna(target.get("ev_ebitda")):
                fig_scatter.add_trace(go.Scatter(
                    x=[target["ebitda_margin"] * 100],
                    y=[target["ev_ebitda"]],
                    mode="markers+text",
                    text=[target["ticker"]],
                    textposition="top center",
                    marker=dict(size=25, color="#ff4d4d", symbol="diamond"),
                    name="Target",
                ))
            fig_scatter.update_layout(
                title="EBITDA Margin vs. EV/EBITDA",
                xaxis_title="EBITDA Margin (%)",
                yaxis_title="EV/EBITDA",
                height=500,
                paper_bgcolor="#0f1117",
                plot_bgcolor="#1c1f26",
            )
            st.plotly_chart(fig_scatter, use_container_width=True)

        if not comps["implied"].empty:
            excel_bytes = export_comps_to_excel(comps["comps_table"], comps["implied"])
            st.download_button(
                "Download Comps Excel",
                data=excel_bytes,
                file_name=f"{target_ticker}_Comps.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

        if st.session_state.dcf_result and st.button("Save Comps to Deal Summary", key="save_comps_only"):
            result = st.session_state.dcf_result
            dcf_ranges = get_dcf_football_field_range(result)
            save_dcf_outputs(
                target=st.session_state.TARGET_COMPANY,
                outputs=st.session_state.DCF_OUTPUTS,
                dcf_result=result,
                comps_result=comps,
                dcf_ranges=dcf_ranges,
            )
            st.success("Comps data linked to Deal Summary.")

with tab_football:
    st.header("Football Field Chart")
    dcf_done = st.session_state.dcf_result is not None
    comps_done = st.session_state.comps_result is not None

    if not dcf_done and not comps_done:
        st.info("Run both the DCF Model and Comps Analysis tabs to populate the football field.")
    else:
        if not dcf_done:
            st.warning("DCF model not yet run — DCF bars will be missing.")
        if not comps_done:
            st.warning("Comps analysis not yet run — Comps bars will be missing.")

    dcf_ranges, comps_ranges, week_52 = {}, {}, None
    ff_company, ff_price = "Company", 0.0

    if dcf_done:
        dcf_ranges = get_dcf_football_field_range(st.session_state.dcf_result)
        ff_company = st.session_state.get("dcf_company_name", "Company")
        ff_price = st.session_state.get("dcf_current_price", st.session_state.dcf_result.inputs.current_price)

    if comps_done:
        comps = st.session_state.comps_result
        if comps.get("target") and comps.get("peer_stats"):
            comps_ranges = get_comps_football_field_range(comps["target"], comps["peer_stats"])
        week_52 = comps.get("week_52")
        if comps.get("target"):
            ff_price = ff_price or comps["target"].get("price", 0)
            ff_company = comps.get("target_ticker", ff_company)

    rows = build_football_field_data(dcf_ranges, comps_ranges, week_52)
    fig_ff = create_football_field_chart(rows, ff_price, ff_company)
    fig_ff.update_layout(paper_bgcolor="#0f1117", plot_bgcolor="#1c1f26", font=dict(color="#e8eaed"))
    st.plotly_chart(fig_ff, use_container_width=True)

    if rows:
        st.subheader("Valuation Summary")
        summary_rows = [{
            "Methodology": r["label"],
            "Low ($)": f"${r['low']:,.2f}",
            "High ($)": f"${r['high']:,.2f}",
            "Midpoint ($)": f"${(r['low'] + r['high']) / 2:,.2f}",
            "Source": r["source"],
        } for r in rows]
        st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)
