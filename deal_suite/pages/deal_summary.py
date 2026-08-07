"""Deal Summary — cross-model synthesis page."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from shared.calculations import lbo_max_price_from_multiple
from shared.export import export_full_deal_memo
from shared.formatters import (
    format_currency,
    format_currency_per_share,
    format_multiple,
    format_percent,
    traffic_light,
)
from shared.import_bootstrap import setup_dcf_imports
from shared.state import init_state

init_state()
models = st.session_state.MODELS_RUN
target = st.session_state.TARGET_COMPANY
deal = st.session_state.DEAL_STRUCTURE
dcf_out = st.session_state.DCF_OUTPUTS
lbo_out = st.session_state.LBO_OUTPUTS
ad_out = st.session_state.AD_OUTPUTS

st.title("Deal Summary")
st.caption("Consolidated analyst memo — populated from models you have run and saved.")

if not any(models.values()):
    st.info("Run at least one model and click **Save to Deal Summary** to populate this page.")
    st.stop()

st.markdown('<div class="deal-card"><h3>Transaction Overview</h3></div>', unsafe_allow_html=True)

overview_rows = []
if target.get("name"):
    overview_rows.append(("Target Company", target["name"]))
if deal.get("enterprise_value") or lbo_out.get("entry_ev"):
    ev = deal.get("enterprise_value") or lbo_out.get("entry_ev")
    overview_rows.append(("Enterprise Value", format_currency(ev)))
if deal.get("entry_multiple") or (lbo_out.get("entry_ev") and target.get("ebitda")):
    mult = deal.get("entry_multiple")
    if not mult and lbo_out.get("entry_ev") and target.get("ebitda"):
        mult = lbo_out["entry_ev"] / target["ebitda"]
    overview_rows.append(("Entry EV/EBITDA", format_multiple(mult)))
if deal.get("offer_premium") is not None:
    overview_rows.append(("Offer Premium", format_percent(deal["offer_premium"])))
if deal.get("pct_stock") is not None:
    overview_rows.append((
        "Financing Mix (Stock / Cash / Debt)",
        f"{deal.get('pct_stock', '—')}% / {deal.get('pct_cash', '—')}% / {deal.get('pct_debt', '—')}%",
    ))

if overview_rows:
    st.table(pd.DataFrame(overview_rows, columns=["Metric", "Value"]))
else:
    st.caption("No transaction overview data yet.")

if models.get("dcf") or models.get("lbo") or models.get("ad"):
    st.markdown('<div class="deal-card"><h3>Valuation Summary — Football Field</h3></div>', unsafe_allow_html=True)

    setup_dcf_imports()
    from logic.comps.implied_value import get_comps_football_field_range  # noqa: E402
    from logic.dcf.dcf_engine import get_dcf_football_field_range  # noqa: E402
    from logic.football_field import build_football_field_data, create_football_field_chart  # noqa: E402

    dcf_ranges, comps_ranges, week_52 = {}, {}, None
    ff_price = target.get("share_price") or 0.0
    ff_company = target.get("name") or "Target"

    if models.get("dcf") and st.session_state.get("dcf_snapshot"):
        dcf_ranges = st.session_state.get("dcf_ranges") or get_dcf_football_field_range(
            st.session_state.dcf_snapshot
        )
        ff_price = target.get("share_price") or st.session_state.dcf_snapshot.inputs.current_price

    if models.get("dcf") and st.session_state.get("comps_snapshot"):
        comps = st.session_state.comps_snapshot
        if comps.get("target") and comps.get("peer_stats"):
            comps_ranges = get_comps_football_field_range(comps["target"], comps["peer_stats"])
        week_52 = comps.get("week_52")

    rows = build_football_field_data(dcf_ranges, comps_ranges, week_52)

    if models.get("lbo") and lbo_out.get("max_entry_multiple"):
        lbo_snap = st.session_state.get("lbo_snapshot") or {}
        lbo_price = lbo_max_price_from_multiple(
            lbo_out["max_entry_multiple"],
            lbo_snap.get("ltm_ebitda") or target.get("ebitda") or 0,
            lbo_snap.get("existing_net_debt") if lbo_snap.get("existing_net_debt") is not None else target.get("net_debt") or 0,
            target.get("shares_outstanding"),
        )
        if lbo_price:
            rows.append({
                "label": "LBO Max Entry Price (20% IRR)",
                "low": lbo_price * 0.98,
                "high": lbo_price * 1.02,
                "source": "LBO model",
            })

    if models.get("ad") and ad_out.get("breakeven_offer_price"):
        bp = ad_out["breakeven_offer_price"]
        rows.append({
            "label": "Strategic Buyer Implied Price (A/D Breakeven)",
            "low": bp * 0.98,
            "high": bp * 1.02,
            "source": "Accretion / Dilution",
        })

    st.session_state["football_field_rows"] = rows

    if rows and ff_price:
        fig_ff = create_football_field_chart(rows, ff_price, ff_company)
        fig_ff.update_layout(paper_bgcolor="#0f1117", plot_bgcolor="#1c1f26", font=dict(color="#e8eaed"))
        st.plotly_chart(fig_ff, use_container_width=True)

        summary_rows = [{
            "Methodology": r["label"],
            "Low ($)": f"${r['low']:,.2f}",
            "High ($)": f"${r['high']:,.2f}",
            "Midpoint ($)": f"${(r['low'] + r['high']) / 2:,.2f}",
            "Source": r["source"],
        } for r in rows]
        st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

if models.get("lbo") or models.get("ad"):
    st.markdown('<div class="deal-card"><h3>Returns & Accretion</h3></div>', unsafe_allow_html=True)
    left, right = st.columns(2)

    with left:
        st.markdown("**PE Perspective**")
        if models.get("lbo"):
            lbo_snap = st.session_state.get("lbo_snapshot") or {}
            sponsor_eq = deal.get("sponsor_equity")
            if lbo_snap.get("sources"):
                sponsor_eq = lbo_snap["sources"].get("sponsor_equity", sponsor_eq)
            st.metric("Sponsor Equity Invested", format_currency(sponsor_eq))
            st.metric("IRR", format_percent(lbo_out.get("irr")))
            st.metric("MOIC", format_multiple(lbo_out.get("moic")))
            entry_lev = lbo_snap.get("entry_leverage")
            exit_lev = lbo_snap.get("exit_leverage")
            if entry_lev is not None:
                st.metric(
                    "Entry / Exit Leverage",
                    f"{entry_lev:.1f}x / {exit_lev:.1f}x" if exit_lev else f"{entry_lev:.1f}x",
                )
        else:
            st.caption("LBO model not saved.")

    with right:
        st.markdown("**Strategic Perspective**")
        if models.get("ad"):
            st.metric("Offer Price", format_currency_per_share(ad_out.get("offer_price")))
            st.metric("EPS Accretion / (Dilution)", format_percent(ad_out.get("eps_accretion_pct"), signed=True))
            st.metric("Pro Forma EPS", format_currency_per_share(ad_out.get("pro_forma_eps")))
            st.metric("Implied P/E Paid", format_multiple(ad_out.get("implied_pe")))
        else:
            st.caption("A/D model not saved.")

st.markdown('<div class="deal-card"><h3>Deal Viability Scorecard</h3></div>', unsafe_allow_html=True)

offer_price = ad_out.get("offer_price") or target.get("share_price")
dcf_mid = None
if dcf_out.get("implied_share_price_low") and dcf_out.get("implied_share_price_high"):
    dcf_mid = (dcf_out["implied_share_price_low"] + dcf_out["implied_share_price_high"]) / 2

comps_median_ev_ebitda = None
if st.session_state.get("comps_snapshot"):
    stats = st.session_state.comps_snapshot.get("peer_stats") or {}
    comps_median_ev_ebitda = stats.get("ev_ebitda", {}).get("median")

entry_mult = deal.get("entry_multiple")
if not entry_mult and lbo_out.get("entry_ev") and target.get("ebitda"):
    entry_mult = lbo_out["entry_ev"] / target["ebitda"]

lbo_snap = st.session_state.get("lbo_snapshot") or {}
fcf_positive = None
if models.get("lbo") and lbo_snap.get("cash_flow_df") is not None:
    fcf_positive = all(lbo_snap["cash_flow_df"]["fcf"] >= 0)

scorecard = []

if models.get("dcf") and offer_price and dcf_mid is not None:
    ok = dcf_mid >= offer_price
    scorecard.append({"check": "DCF implied price ≥ offer price", "status": traffic_light(ok), "ok": ok})

if models.get("dcf") and comps_median_ev_ebitda and entry_mult:
    ok = comps_median_ev_ebitda >= entry_mult
    scorecard.append({"check": "Comps median EV/EBITDA ≥ entry multiple", "status": traffic_light(ok), "ok": ok})

if models.get("lbo") and lbo_out.get("irr") is not None:
    ok = lbo_out["irr"] >= 20
    scorecard.append({"check": "LBO IRR ≥ 20%", "status": traffic_light(ok), "ok": ok})

if models.get("lbo") and lbo_snap.get("entry_leverage") is not None:
    ok = lbo_snap["entry_leverage"] <= 6.5
    scorecard.append({"check": "Entry leverage ≤ 6.5x", "status": traffic_light(ok), "ok": ok})

if models.get("ad") and ad_out.get("is_accretive") is not None:
    ok = ad_out["is_accretive"]
    scorecard.append({"check": "Deal accretive to acquirer EPS", "status": traffic_light(ok), "ok": ok})

if models.get("lbo") and fcf_positive is not None:
    scorecard.append({
        "check": "FCF positive in all projected years",
        "status": traffic_light(fcf_positive),
        "ok": fcf_positive,
    })

if scorecard:
    st.session_state["_scorecard_rows"] = scorecard
    st.table(pd.DataFrame([{"Check": r["check"], "Status": r["status"]} for r in scorecard]))
else:
    st.caption("Run more models to populate the scorecard.")

st.divider()
st.subheader("Master Export")
memo = export_full_deal_memo(st.session_state)
st.download_button(
    label="Export Full Deal Memo to Excel",
    data=memo,
    file_name="deal_analysis_memo.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    type="primary",
)
