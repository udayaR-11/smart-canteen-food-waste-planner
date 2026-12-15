"""Page 10: Interactive Scenario Simulator (Before vs After What-If Analysis)."""
from __future__ import annotations
from datetime import timedelta
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from config import CURRENCY_SYMBOL, PALETTE
from database.db import get_session
from ml.pipeline import forecast_next_service
from services.decision_service import compute_preparation_recommendation
from services.log_override_service import get_menu_lookup, save_scenario
from ui.styles import apply_plotly_theme, render_kpi_card, render_page_header


def render(ctx: dict) -> None:
    df = ctx["active_df"]
    bundle = ctx["active_bundle"]

    render_page_header(
        "Interactive Scenario Simulator",
        "Stress-test event cancellations, demand surges, shortage penalties, unit costs, and batch limits with instant Before-vs-After impact.",
        badge="AT-02 • AT-03 • CP-5",
    )

    if df.empty or not bundle:
        st.warning("Load a dataset and train a model on Page 7 (Demand Prediction) first.")
        return

    with get_session() as db:
        menu_lookup = get_menu_lookup(db)

    items_avail = sorted(df["item_id"].unique().tolist())
    sel_item = st.selectbox("Select Menu Item to Simulate", items_avail)
    meta_item = menu_lookup.get(
        sel_item,
        {
            "item_id": sel_item,
            "item_name": sel_item,
            "meal_slot": "Lunch",
            "price_band": "Standard",
            "unit_cost": 25.0,
            "selling_price": 60.0,
            "shortage_penalty": 15.0,
            "disposal_cost": 4.0,
            "salvage_value": 0.0,
            "shelf_life_hours": 4,
            "max_batch_size": 250,
            "is_perishable": True,
        },
    )

    target_dt = pd.to_datetime(df["service_date"]).max().date() + timedelta(days=1)
    # Compute Baseline ("Before": Normal day, menu defaults)
    base_f = forecast_next_service(df, bundle, target_dt, [meta_item], event_flag=0, event_type="None").iloc[0]
    res_samples = (bundle.get("residual_map") or {}).get(sel_item) or bundle.get("global_residuals")
    before = compute_preparation_recommendation(
        predicted_demand=float(base_f["predicted_demand"]),
        residual_samples=res_samples,
        uncertainty_std=float(base_f["uncertainty_std"]),
        unit_cost=float(meta_item["unit_cost"]),
        selling_price=float(meta_item["selling_price"]),
        shortage_penalty=float(meta_item["shortage_penalty"]),
        disposal_cost=float(meta_item["disposal_cost"]),
        salvage_value=float(meta_item.get("salvage_value", 0.0)),
        max_batch_size=int(meta_item["max_batch_size"]),
        shelf_life_hours=int(meta_item["shelf_life_hours"]),
    )

    st.markdown("#### Adjust Scenario Assumptions (After)")
    sc1, sc2, sc3, sc4 = st.columns(4)
    sim_event = sc1.selectbox("Event Status", [0, 1], format_func=lambda x: "Event Active (1)" if x == 1 else "Normal / Cancelled (0)")
    sim_mult = sc2.slider("Demand Assumption Multiplier", 0.50, 1.80, 1.00, 0.05)
    sim_pen = sc3.number_input(f"Shortage Penalty ({CURRENCY_SYMBOL})", min_value=0.0, value=float(meta_item["shortage_penalty"]), step=2.5)
    sim_disp = sc4.number_input(f"Disposal Cost ({CURRENCY_SYMBOL})", min_value=0.0, value=float(meta_item["disposal_cost"]), step=1.0)

    sc5, sc6, sc7 = st.columns(3)
    sim_uc = sc5.number_input(f"Unit Cost ({CURRENCY_SYMBOL})", min_value=1.0, value=float(meta_item["unit_cost"]), step=1.0)
    sim_sp = sc6.number_input(f"Selling Price ({CURRENCY_SYMBOL})", min_value=1.0, value=float(meta_item["selling_price"]), step=1.0)
    sim_maxb = sc7.number_input("Max Prep Quantity (Batch Cap)", min_value=10, max_value=2000, value=int(meta_item["max_batch_size"]), step=10)

    sim_f = forecast_next_service(
        df,
        bundle,
        target_dt,
        [meta_item],
        event_flag=sim_event,
        event_type="Tech Fest" if sim_event == 1 else "None",
    ).iloc[0]
    sim_pred = round(float(sim_f["predicted_demand"]) * sim_mult, 1)

    after = compute_preparation_recommendation(
        predicted_demand=sim_pred,
        residual_samples=res_samples,
        uncertainty_std=float(sim_f["uncertainty_std"]),
        unit_cost=sim_uc,
        selling_price=sim_sp,
        shortage_penalty=sim_pen,
        disposal_cost=sim_disp,
        salvage_value=float(meta_item.get("salvage_value", 0.0)),
        max_batch_size=int(sim_maxb),
        shelf_life_hours=int(meta_item["shelf_life_hours"]),
    )

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Predicted Demand", f"{after['predicted_demand']:.1f}", f"Before: {before['predicted_demand']:.1f} ({after['predicted_demand'] - before['predicted_demand']:+.1f})", PALETTE["powder_blue"])
    with k2:
        render_kpi_card("Recommended Prep", f"{after['recommended_qty']} units", f"Before: {before['recommended_qty']} ({after['recommended_qty'] - before['recommended_qty']:+d})", PALETTE["forest_green"])
    with k3:
        render_kpi_card("Exp. Leftover / Shortage", f"{after['expected_leftover']:.1f} / {after['expected_shortage']:.1f}", f"CR: {before['critical_ratio']:.1%} -> {after['critical_ratio']:.1%}", PALETTE["warm_yellow"])
    with k4:
        render_kpi_card("Total Expected Cost", f"{CURRENCY_SYMBOL}{after['expected_total_cost']:.2f}", f"Before: {CURRENCY_SYMBOL}{before['expected_total_cost']:.2f} ({after['expected_total_cost'] - before['expected_total_cost']:+.2f})", PALETTE["tomato_red"])

    comp_tbl = pd.DataFrame(
        [
            {"Metric": "Predicted Demand", "Before": before["predicted_demand"], "After": after["predicted_demand"], "Delta": round(after["predicted_demand"] - before["predicted_demand"], 2)},
            {"Metric": "Critical Ratio", "Before": round(before["critical_ratio"], 3), "After": round(after["critical_ratio"], 3), "Delta": round(after["critical_ratio"] - before["critical_ratio"], 3)},
            {"Metric": "Recommended Prep Qty", "Before": before["recommended_qty"], "After": after["recommended_qty"], "Delta": after["recommended_qty"] - before["recommended_qty"]},
            {"Metric": "Expected Leftover", "Before": before["expected_leftover"], "After": after["expected_leftover"], "Delta": round(after["expected_leftover"] - before["expected_leftover"], 2)},
            {"Metric": "Expected Shortage", "Before": before["expected_shortage"], "After": after["expected_shortage"], "Delta": round(after["expected_shortage"] - before["expected_shortage"], 2)},
            {"Metric": f"Total Expected Cost ({CURRENCY_SYMBOL})", "Before": before["expected_total_cost"], "After": after["expected_total_cost"], "Delta": round(after["expected_total_cost"] - before["expected_total_cost"], 2)},
        ]
    )

    c_l, c_r = st.columns([1.0, 1.15])
    c_l.dataframe(comp_tbl, use_container_width=True, hide_index=True)

    fig = go.Figure()
    cats = ["Predicted Demand", "Recommended Qty", "Exp. Leftover", "Exp. Shortage"]
    fig.add_trace(go.Bar(x=cats, y=[before["predicted_demand"], before["recommended_qty"], before["expected_leftover"], before["expected_shortage"]], name="Before (Baseline)", marker_color=PALETTE["powder_blue"]))
    fig.add_trace(go.Bar(x=cats, y=[after["predicted_demand"], after["recommended_qty"], after["expected_leftover"], after["expected_shortage"]], name="After (Simulated)", marker_color=PALETTE["forest_green"]))
    apply_plotly_theme(fig, f"Before vs After Scenario Comparison ({sel_item})")
    fig.update_layout(barmode="group", height=320)
    c_r.plotly_chart(fig, use_container_width=True)

    scen_name = st.text_input("Scenario Name to Save", value=f"{sel_item} | Event={sim_event} | Pen={sim_pen}")
    if st.button("Save Scenario Snapshot to SQLite"):
        with get_session() as db:
            save_scenario(
                db,
                {
                    "scenario_name": scen_name,
                    "item_id": sel_item,
                    "event_flag": sim_event,
                    "demand_multiplier": sim_mult,
                    "shortage_penalty": sim_pen,
                    "unit_cost": sim_uc,
                    "selling_price": sim_sp,
                    "disposal_cost": sim_disp,
                    "max_batch_size": int(sim_maxb),
                    "baseline_qty": before["recommended_qty"],
                    "new_recommended_qty": after["recommended_qty"],
                    "expected_total_cost": after["expected_total_cost"],
                    "notes": after["explanation"],
                },
            )
        st.success(f"Saved scenario '{scen_name}' to SQLite.")
