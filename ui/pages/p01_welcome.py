"""Page 1: Welcome / Landing Page."""
from __future__ import annotations
import streamlit as st
from config import PALETTE, PROJECT_CODE, PROJECT_NAME
from ui.styles import get_canteen_illustration_svg, render_callout, render_kpi_card


def render(ctx: dict) -> None:
    col_l, col_r = st.columns([1.25, 1.0], gap="large")
    with col_l:
        st.markdown(
            f"""
            <div class="canteen-hero">
                <span class="canteen-badge">{PROJECT_CODE} • Demand Forecast + Decision Analytics</span>
                <h1 style="font-size:2.35rem; margin:0.25rem 0 0.4rem 0; line-height:1.12;">
                    {PROJECT_NAME}
                </h1>
                <p style="font-size:1.08rem; font-weight:700; color:{PALETTE['forest_green']}; margin-bottom:0.55rem;">
                    “Now serve food CONSCIENTIOUSLY — Take What You Want, Eat What You Take.”
                </p>
                <p style="font-size:0.95rem; color:{PALETTE['chocolate_brown']}; line-height:1.55;">
                    Predict upcoming campus canteen meal demand using chronological machine learning, handle early
                    sell-out demand censoring without fabricating sales, and recommend cost-optimal preparation
                    quantities balancing food waste against stock-outs.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        b1, b2, b3, b4 = st.columns(4)
        if b1.button("Home Dashboard", use_container_width=True):
            st.session_state["current_page"] = "2. Home Dashboard"
            st.rerun()
        if b2.button("Datasets & CSV", use_container_width=True):
            st.session_state["current_page"] = "4. Dataset Upload"
            st.rerun()
        if b3.button("Train & Predict", use_container_width=True):
            st.session_state["current_page"] = "7. Demand Prediction"
            st.rerun()
        if b4.button("Waste Log", use_container_width=True):
            st.session_state["current_page"] = "11. Daily Food Waste Log"
            st.rerun()

    with col_r:
        st.markdown(
            f'<div class="canteen-card">{get_canteen_illustration_svg()}</div>',
            unsafe_allow_html=True,
        )

    st.markdown("### Core System Capabilities (FR-01 to FR-05)")
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_kpi_card("FR-01 Reconciliation", "Prepared = Sold + Leftover", "Checks disposal & flags mismatches", PALETTE["forest_green"])
    with c2:
        render_kpi_card("FR-02 Forecasting", "Baseline vs 3 ML Models", "Chronological split, zero leakage", PALETTE["leaf_green"])
    with c3:
        render_kpi_card("FR-03 Censoring", "Early Sell-Out Fix", "Approximates true demand safely", PALETTE["warm_yellow"])
    with c4:
        render_kpi_card("FR-04 Policies", "3-Policy Simulator", "Waste vs Lost-Sales trade-offs", PALETTE["subtle_gold"])
    with c5:
        render_kpi_card("FR-05 Governance", "P10–P90 + Override", "Full manager audit trail", PALETTE["tomato_red"])

    render_callout(
        "Scope & Safety Notice (NFR-01 / NFR-02)",
        "This decision-support tool forecasts service-level demand and recommends preparation quantities under declared unit costs, "
        "shelf-life caps, and shortage penalties. It never recommends expired food reuse and makes no automated food-safety judgments.",
        bg=PALETTE["powder_blue"],
        border=PALETTE["forest_green"],
    )
