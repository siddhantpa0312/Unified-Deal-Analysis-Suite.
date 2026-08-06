"""Shared session state manager for Deal Analysis Suite."""

from __future__ import annotations

from typing import Any

import streamlit as st

TARGET_COMPANY_DEFAULT = {
    "name": None,
    "revenue": None,
    "ebitda": None,
    "ebitda_margin": None,
    "net_debt": None,
    "shares_outstanding": None,
    "share_price": None,
    "tax_rate": None,
    "eps": None,
}

DEAL_STRUCTURE_DEFAULT = {
    "enterprise_value": None,
    "entry_multiple": None,
    "offer_premium": None,
    "pct_stock": None,
    "pct_cash": None,
    "pct_debt": None,
    "total_debt": None,
    "sponsor_equity": None,
}

DCF_OUTPUTS_DEFAULT = {
    "implied_share_price_low": None,
    "implied_share_price_high": None,
    "implied_ev": None,
    "wacc": None,
}

LBO_OUTPUTS_DEFAULT = {
    "irr": None,
    "moic": None,
    "entry_ev": None,
    "exit_ev": None,
    "max_entry_multiple": None,
}

AD_OUTPUTS_DEFAULT = {
    "pro_forma_eps": None,
    "eps_accretion_pct": None,
    "is_accretive": None,
    "breakeven_offer_price": None,
    "offer_price": None,
    "implied_pe": None,
}

MODELS_RUN_DEFAULT = {"dcf": False, "lbo": False, "ad": False}


def init_state() -> None:
    """Initialize shared session state keys."""
    defaults = {
        "TARGET_COMPANY": TARGET_COMPANY_DEFAULT.copy(),
        "DEAL_STRUCTURE": DEAL_STRUCTURE_DEFAULT.copy(),
        "DCF_OUTPUTS": DCF_OUTPUTS_DEFAULT.copy(),
        "LBO_OUTPUTS": LBO_OUTPUTS_DEFAULT.copy(),
        "AD_OUTPUTS": AD_OUTPUTS_DEFAULT.copy(),
        "MODELS_RUN": MODELS_RUN_DEFAULT.copy(),
        "_linked_fields": {},
        "dcf_snapshot": None,
        "comps_snapshot": None,
        "lbo_snapshot": None,
        "ad_snapshot": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value.copy() if isinstance(value, dict) else value


def _update_dict(target_key: str, updates: dict) -> None:
    current = st.session_state[target_key]
    current.update({k: v for k, v in updates.items() if v is not None})
    st.session_state[target_key] = current


def register_linked_field(field_key: str, source: str) -> None:
    st.session_state["_linked_fields"][field_key] = source


def clear_linked_field(field_key: str) -> None:
    st.session_state["_linked_fields"].pop(field_key, None)


def get_linked_source(field_key: str) -> str | None:
    return st.session_state.get("_linked_fields", {}).get(field_key)


def linked_badge_html(field_key: str) -> str:
    source = get_linked_source(field_key)
    if not source:
        return ""
    return f'<span class="linked-badge">Linked from {source}</span>'


def save_dcf_outputs(
    *,
    target: dict,
    outputs: dict,
    dcf_result: Any,
    comps_result: dict | None = None,
    dcf_ranges: dict | None = None,
) -> None:
    _update_dict("TARGET_COMPANY", target)
    _update_dict("DCF_OUTPUTS", outputs)
    st.session_state["dcf_snapshot"] = dcf_result
    st.session_state["comps_snapshot"] = comps_result
    st.session_state["dcf_ranges"] = dcf_ranges
    models = st.session_state["MODELS_RUN"]
    models["dcf"] = True
    st.session_state["MODELS_RUN"] = models


def save_lbo_outputs(
    *,
    target: dict,
    deal: dict,
    outputs: dict,
    snapshot: dict,
) -> None:
    _update_dict("TARGET_COMPANY", target)
    _update_dict("DEAL_STRUCTURE", deal)
    _update_dict("LBO_OUTPUTS", outputs)
    st.session_state["lbo_snapshot"] = snapshot
    models = st.session_state["MODELS_RUN"]
    models["lbo"] = True
    st.session_state["MODELS_RUN"] = models


def save_ad_outputs(
    *,
    deal: dict,
    outputs: dict,
    snapshot: dict,
) -> None:
    _update_dict("DEAL_STRUCTURE", deal)
    _update_dict("AD_OUTPUTS", outputs)
    st.session_state["ad_snapshot"] = snapshot
    models = st.session_state["MODELS_RUN"]
    models["ad"] = True
    st.session_state["MODELS_RUN"] = models


def render_model_status() -> None:
    """Sidebar indicator for which models have been run."""
    with st.sidebar:
        st.markdown("### Model Status")
        models = st.session_state.get("MODELS_RUN", MODELS_RUN_DEFAULT)
        labels = [
            ("dcf", "DCF + Comps"),
            ("lbo", "LBO Model"),
            ("ad", "M&A A/D"),
        ]
        for key, label in labels:
            icon = "✅" if models.get(key) else "○"
            st.markdown(f"{icon} {label}")
