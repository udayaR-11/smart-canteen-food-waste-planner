"""Page 9: Decision Analytics (Three-Policy Cost & Service Backtest)."""
from __future__ import annotations
import pandas as pd
import plotly.express as px
import streamlit as st
from config import CURRENCY_SYMBOL, PALETTE
from database.db import get_session
from services.decision_service import evaluate_three_policies
from services.log_override_service import get_menu_lookup
from ui.styles import apply_plotly_theme, render_callout, render_kpi_card, render_page_header


def render(ctx: dict) -> None:
    meta = ctx["active_meta"]
    bundle = ctx["active_bundle"]

    render_page_header(
        "Decision Analytics — Three-Policy Comparison",
        "Evaluates Policy A (Rolling Baseline), Policy B (ML Point Forecast), and Policy C (Cost-Aware Quantile) over the exact same holdout test horizon.",
        badge="FR-04 • NFR-02",
    )

    if not bundle or "test_predictions_df" not in bundle:
        st.warning("Train a model on Page 7 (Demand Prediction) first to run the chronological test-period policy comparison.")
        return

    test_df = bundle["test_predictions_df"]
    with get_session() as db:
        menu_lookup = get_menu_lookup(db)

    st.markdown("#### Cost Assumption Overrides (Live Sensitivity)")
    c1, c2 = st.columns(2)
    use_custom = c1.checkbox("Override Menu Cost Penalties for All Items?", value=False)
    pen_val = c1.number_input("Global Shortage Penalty", min_value=0.0, value=15.0, step=2.5, disabled=not use_custom)
    disp_val = c2.number_input("Global Disposal Cost", min_value=0.0, value=4.0, step=1.0, disabled=not use_custom)

    summary_df, detail_df = evaluate_three_policies(
        test_df=test_df,
        menu_lookup=menu_lookup,
        residual_map=bundle.get("residual_map"),
        global_residuals=bundle.get("global_residuals"),
        shortage_penalty_override=pen_val if use_custom else None,
        disposal_cost_override=disp_val if use_custom else None,
    )

    if summary_df.empty:
        st.info("Test partition is empty.")
        return

    best_row = summary_df.loc[summary_df["total_estimated_cost"].idxmin()]
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Lowest Total Cost Policy", str(best_row["policy"]).split(":")[0], f"{CURRENCY_SYMBOL}{best_row['total_estimated_cost']:,.2f}", PALETTE["forest_green"])
    with k2:
        render_kpi_card("Test Horizon", bundle["split_info"]["test_range"], f"{len(test_df)} item-services", PALETTE["powder_blue"])
    with k3:
        render_kpi_card("Best Fill Rate", f"{summary_df['fill_rate_pct'].max():.1f}%", "Demand served immediately", PALETTE["leaf_green"])
    with k4:
        render_kpi_card("Lowest Waste Qty", f"{summary_df['waste_qty'].min():,.0f} units", "Across test period", PALETTE["warm_yellow"])

    st.dataframe(summary_df, use_container_width=True, hide_index=True)

    g1, g2 = st.columns(2)
    with g1:
        cost_melt = summary_df.melt(
            id_vars=["policy"],
            value_vars=["waste_cost", "lost_sales_cost"],
            var_name="Cost Component",
            value_name="Amount",
        )
        fig1 = px.bar(
            cost_melt,
            x="policy",
            y="Amount",
            color="Cost Component",
            barmode="stack",
            color_discrete_map={"waste_cost": PALETTE["warm_yellow"], "lost_sales_cost": PALETTE["tomato_red"]},
            labels={"policy": "Policy", "Amount": f"Estimated Cost ({CURRENCY_SYMBOL})"},
        )
        apply_plotly_theme(fig1, "Waste Cost vs Lost-Sales Cost by Policy")
        fig1.update_layout(height=360)
        st.plotly_chart(fig1, use_container_width=True)

    with g2:
        fig2 = px.bar(
            summary_df,
            x="policy",
            y=["fill_rate_pct", "stockout_rate_pct"],
            barmode="group",
            labels={"policy": "Policy", "value": "Percentage (%)"},
        )
        apply_plotly_theme(fig2, "Fill Rate (%) vs Stock-out Rate (%)")
        fig2.update_layout(height=360)
        st.plotly_chart(fig2, use_container_width=True)

    render_callout(
        "Declared Assumptions & Evaluation Scope (NFR-02)",
        f"Data Source: {meta['dataset_name']} | Chronological Test Window: {bundle['split_info']['test_range']} | "
        f"Cost Basis: {'Global Override (Penalty=' + CURRENCY_SYMBOL + str(pen_val) + ', Disposal=' + CURRENCY_SYMBOL + str(disp_val) + ')' if use_custom else 'Per-Item Menu Catalog Matrix'}. "
        "Note: Realized demand uses estimated_demand on censored stock-out days and observed units_sold otherwise.",
        bg=PALETTE["cream"],
        border=PALETTE["subtle_gold"],
    )
