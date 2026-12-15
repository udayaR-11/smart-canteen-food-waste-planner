"""Page 2: Home Dashboard."""
from __future__ import annotations
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import streamlit as st
from config import CURRENCY_SYMBOL, PALETTE
from ui.styles import apply_plotly_theme, render_callout, render_kpi_card, render_page_header


def render(ctx: dict) -> None:
    df = ctx["active_df"]
    meta = ctx["active_meta"]
    bundle = ctx["active_bundle"]

    render_page_header(
        "Canteen Operations Home Dashboard",
        f"Active Dataset: {meta['dataset_name']} ({'Synthetic' if meta.get('is_synthetic', True) else 'Real Public Data'})",
        badge="Executive Overview",
    )

    if df.empty:
        st.warning("No active dataset loaded. Go to Dataset Upload to select or upload a dataset.")
        return

    total_prep = float(df["units_prepared"].sum())
    total_sold = float(df["units_sold"].sum())
    total_left = float(df["leftover_units"].sum())
    total_disp = float(df.get("disposal_units", pd.Series(0, index=df.index)).sum())
    censored_cnt = int(df.get("censored_flag", pd.Series(0, index=df.index)).sum())
    supports_waste = meta.get("supports_waste_metrics", True)

    daily = (
        df.assign(service_date=pd.to_datetime(df["service_date"]))
        .groupby("service_date", as_index=False)
        .agg(prepared=("units_prepared", "sum"), sold=("units_sold", "sum"), leftover=("leftover_units", "sum"))
        .sort_values("service_date")
    )
    avg_daily_sold = float(daily["sold"].mean()) if not daily.empty else 0.0
    waste_pct = ((total_left + total_disp) / total_prep * 100.0) if (supports_waste and total_prep > 0) else None

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card("Service Records", f"{len(df):,}", f"{df['item_id'].nunique()} active items", PALETTE["forest_green"])
    with k2:
        render_kpi_card("Avg Daily Sales", f"{avg_daily_sold:,.1f}", f"{len(daily)} service days", PALETTE["leaf_green"])
    with k3:
        w_str = f"{waste_pct:.2f}%" if waste_pct is not None else "N/A (POS)"
        render_kpi_card("Food Waste Rate", w_str, f"{total_left + total_disp:,.0f} leftover/disposal units", PALETTE["warm_yellow"])
    with k4:
        render_kpi_card("Censored Sell-Outs", f"{censored_cnt}", "Early stock-out services detected", PALETTE["tomato_red"])
    with k5:
        if bundle:
            render_kpi_card("Active Model MAE", f"{bundle['test_metrics']['mae']:.2f}", bundle["selected_model_name"], PALETTE["subtle_gold"])
        else:
            render_kpi_card("Model Status", "Not Trained", "Train on Demand Prediction page", PALETTE["powder_blue"])

    col1, col2 = st.columns([1.45, 1.0], gap="medium")
    with col1:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=daily["service_date"], y=daily["prepared"], name="Prepared", line=dict(color=PALETTE["subtle_gold"], width=2)))
        fig.add_trace(go.Scatter(x=daily["service_date"], y=daily["sold"], name="Observed Sold", line=dict(color=PALETTE["forest_green"], width=2.5)))
        if supports_waste:
            fig.add_trace(go.Bar(x=daily["service_date"], y=daily["leftover"], name="Leftover", marker_color=PALETTE["tomato_red"], opacity=0.55))
        apply_plotly_theme(fig, "Daily Prepared vs Sold vs Leftover Units")
        fig.update_layout(hovermode="x unified", height=370)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        by_item = (
            df.groupby("item_id", as_index=False)
            .agg(
                avg_sold=("units_sold", "mean"),
                total_leftover=("leftover_units", "sum"),
                censored_days=("censored_flag", "sum") if "censored_flag" in df.columns else ("units_sold", "count"),
            )
            .sort_values("avg_sold", ascending=True)
        )
        fig2 = px.bar(
            by_item,
            x="avg_sold",
            y="item_id",
            orientation="h",
            color="total_leftover" if supports_waste else "avg_sold",
            color_continuous_scale=[PALETTE["powder_blue"], PALETTE["leaf_green"], PALETTE["warm_yellow"], PALETTE["tomato_red"]],
            labels={"avg_sold": "Avg Sold / Service", "item_id": "Menu Item", "total_leftover": "Total Leftover"},
        )
        apply_plotly_theme(fig2, "Average Demand & Leftovers by Item")
        fig2.update_layout(height=370)
        st.plotly_chart(fig2, use_container_width=True)

    render_callout(
        "Quick Presentation Flow",
        "1) Inspect Dataset Comparison & Validation -> 2) Train & Compare Models in Demand Prediction -> "
        "3) Review Newsvendor Preparation Recommendations -> 4) Stress-test Penalty/Events in Scenario Simulator -> 5) Run Acceptance Tests AT-01/02/03.",
    )
