"""Landing page for Deal Analysis Suite."""

import streamlit as st

st.title("Deal Analysis Suite")
st.markdown(
    """
    <div class="home-hero">
        <h1>Unified Deal Analysis</h1>
        <p>
            Run DCF + Comps, LBO, and M&A Accretion/Dilution models in one workspace.
            Outputs flow between models — finish with a consolidated Deal Summary memo.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.subheader("Recommended Workflow")

steps = [
    (
        "1. DCF + Comps",
        "Establish intrinsic valuation and peer benchmarks. Save target company data "
        "to shared session state for downstream models.",
    ),
    (
        "2. LBO Model",
        "Model PE returns at various entry multiples. Target inputs auto-fill from DCF. "
        "Save entry EV and max price ceiling to Deal Summary.",
    ),
    (
        "3. M&A Accretion / Dilution",
        "Evaluate strategic buyer EPS impact. Enterprise value can link from LBO. "
        "Save accretion metrics and breakeven price.",
    ),
    (
        "4. Deal Summary",
        "View football field, returns vs. accretion, viability scorecard, and export "
        "the full deal memo to Excel.",
    ),
]

for title, body in steps:
    st.markdown(
        f'<div class="workflow-step"><strong>{title}</strong><br>{body}</div>',
        unsafe_allow_html=True,
    )

models = st.session_state.get("MODELS_RUN", {})
st.subheader("Session Progress")
col1, col2, col3 = st.columns(3)
col1.metric("DCF + Comps", "Complete" if models.get("dcf") else "Pending")
col2.metric("LBO Model", "Complete" if models.get("lbo") else "Pending")
col3.metric("M&A A/D", "Complete" if models.get("ad") else "Pending")

target = st.session_state.get("TARGET_COMPANY", {})
if target.get("name"):
    revenue_txt = (
        f"${target['revenue']:,.0f}M revenue"
        if target.get("revenue")
        else "Revenue TBD"
    )
    st.markdown(
        f'<div class="deal-card"><h3>Active Target</h3>'
        f'<p><strong>{target["name"]}</strong> — {revenue_txt}</p></div>',
        unsafe_allow_html=True,
    )
