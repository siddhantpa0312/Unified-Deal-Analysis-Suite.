"""Deal Analysis Suite — master entry point."""

from pathlib import Path

import streamlit as st

from shared.state import init_state, render_model_status

st.set_page_config(
    page_title="Deal Analysis Suite",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

_css_path = Path(__file__).parent / "assets" / "style.css"
if _css_path.exists():
    st.markdown(f"<style>{_css_path.read_text()}</style>", unsafe_allow_html=True)

init_state()

home_page = st.Page("home.py", title="Home", icon="🏠", default=True)
dcf_page = st.Page("pages/dcf_comps.py", title="DCF + Comps", icon="📈")
lbo_page = st.Page("pages/lbo_model.py", title="LBO Model", icon="💰")
ad_page = st.Page(
    "pages/accretion_dilution.py",
    title="M&A Accretion / Dilution",
    icon="🤝",
)
summary_page = st.Page("pages/deal_summary.py", title="Deal Summary", icon="📋")

render_model_status()

pg = st.navigation([home_page, dcf_page, lbo_page, ad_page, summary_page])
pg.run()
