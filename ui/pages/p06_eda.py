"""Page 6: Exploratory Data Analysis (EDA)."""
from __future__ import annotations
import pandas as pd
import plotly.express as px
import streamlit as st
from config import PALETTE
from ui.styles import apply_plotly_theme, render_page_header


def render(ctx: dict) -> None:
    df = ctx["active_df"]
    meta = ctx["active_meta"]

    render_page_header(
        "Exploratory Data Analysis",
        f"Distributions, day-type & event seasonality, waste drivers, and data-leakage guardrails — {meta['dataset_name']}",
        badge="Task T3 • EDA",
    )

    if df.empty:
        st.warning("No dataset loaded.")
        return

    work = df.copy()
    work["service_date"] = pd.to_datetime(work["service_date"])
    work["weekday"] = work["service_date"].dt.day_name()

    f1, f2 = st.columns(2)
    slots = sorted(work["meal_slot"].dropna().unique().tolist())
    sel_slots = f1.multiselect("Filter Meal Slots", slots, default=slots)
    items = sorted(work["item_id"].dropna().unique().tolist())
    sel_items = f2.multiselect("Filter Menu Items", items, default=items)

    filt = work[work["meal_slot"].isin(sel_slots) & work["item_id"].isin(sel_items)]
    if filt.empty:
        st.info("No records match the selected filters.")
        return

    c1, c2 = st.columns(2)
    with c1:
        fig1 = px.box(
            filt,
            x="item_id",
            y="units_sold",
            color="meal_slot",
            labels={"item_id": "Menu Item", "units_sold": "Observed Units Sold"},
        )
        apply_plotly_theme(fig1, "Observed Sales Distribution & Outliers by Item")
        fig1.update_layout(height=370)
        st.plotly_chart(fig1, use_container_width=True)

    with c2:
        dt_grp = filt.groupby(["day_type", "event_flag"], as_index=False)["units_sold"].mean()
        dt_grp["Event Status"] = dt_grp["event_flag"].map({0: "Normal Day", 1: "Campus Event"})
        fig2 = px.bar(
            dt_grp,
            x="day_type",
            y="units_sold",
            color="Event Status",
            barmode="group",
            color_discrete_map={"Normal Day": PALETTE["forest_green"], "Campus Event": PALETTE["warm_yellow"]},
            labels={"day_type": "Day Type", "units_sold": "Mean Units Sold"},
        )
        apply_plotly_theme(fig2, "Mean Demand by Day Type & Event Status")
        fig2.update_layout(height=370)
        st.plotly_chart(fig2, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        wd_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        wd_grp = filt.groupby("weekday", as_index=False)["units_sold"].mean()
        wd_grp["weekday"] = pd.Categorical(wd_grp["weekday"], categories=wd_order, ordered=True)
        wd_grp = wd_grp.sort_values("weekday")
        fig3 = px.line(wd_grp, x="weekday", y="units_sold", markers=True, labels={"weekday": "Day of Week", "units_sold": "Mean Sold"})
        fig3.update_traces(line_color=PALETTE["leaf_green"], line_width=3, marker_size=9)
        apply_plotly_theme(fig3, "Weekly Cyclicality Across Days")
        fig3.update_layout(height=340)
        st.plotly_chart(fig3, use_container_width=True)

    with c4:
        item_stats = filt.groupby("item_id", as_index=False).agg(
            services=("units_sold", "count"),
            mean_sold=("units_sold", "mean"),
            std_sold=("units_sold", "std"),
            total_leftover=("leftover_units", "sum"),
            total_prepared=("units_prepared", "sum"),
        )
        item_stats["waste_rate_pct"] = (
            (item_stats["total_leftover"] / item_stats["total_prepared"].clip(lower=1)) * 100.0
        ).round(2)
        fig4 = px.bar(
            item_stats,
            x="item_id",
            y="waste_rate_pct",
            color="waste_rate_pct",
            color_continuous_scale=[PALETTE["leaf_green"], PALETTE["warm_yellow"], PALETTE["tomato_red"]],
            labels={"item_id": "Menu Item", "waste_rate_pct": "Leftover Rate (%)"},
        )
        apply_plotly_theme(fig4, "Observed Leftover Waste Percentage by Item")
        fig4.update_layout(height=340)
        st.plotly_chart(fig4, use_container_width=True)

    st.markdown("#### Missingness & Summary Statistics")
    missing_df = pd.DataFrame(
        {
            "Column": filt.columns,
            "Missing Count": [int(filt[c].isna().sum()) for c in filt.columns],
            "Dtype": [str(filt[c].dtype) for c in filt.columns],
        }
    )
    sc1, sc2 = st.columns([1.0, 1.4])
    sc1.dataframe(missing_df, use_container_width=True, hide_index=True)
    sc2.dataframe(filt[["units_prepared", "units_sold", "leftover_units"]].describe().round(2), use_container_width=True)
