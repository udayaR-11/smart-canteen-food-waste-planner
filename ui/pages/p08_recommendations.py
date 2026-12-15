"""Page 8: Cost-Aware Preparation Recommendations (Newsvendor Quantile + Shelf-Life Caps)."""
from __future__ import annotations
from datetime import timedelta
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from config import CURRENCY_SYMBOL, PALETTE
from database.db import get_session
from database.models import RecommendationRecord
from ml.pipeline import forecast_next_service
from services.decision_service import compute_preparation_recommendation
from services.log_override_service import get_menu_lookup
from ui.styles import apply_plotly_theme, render_callout, render_kpi_card, render_page_header


def render(ctx: dict) -> None:
    df = ctx["active_df"]
    meta = ctx["active_meta"]
    bundle = ctx["active_bundle"]

    render_page_header(
        "Preparation Recommendations (Cost-Aware Newsvendor)",
        "Computes Critical Ratio = Cu / (Cu + Co) and selects optimal preparation quantities from validation residual distributions.",
        badge="FR-03 • FR-05 • NFR-01/02",
    )

    if df.empty or not bundle:
        st.warning("Train a model on Page 7 (Demand Prediction) first so residual uncertainty intervals are available.")
        return

    with get_session() as db:
        menu_lookup = get_menu_lookup(db)

    if "latest_forecast_df" not in st.session_state or st.session_state["latest_forecast_df"].empty:
        max_dt = pd.to_datetime(df["service_date"]).max().date() + timedelta(days=1)
        active_items = sorted(df["item_id"].unique().tolist())
        items_meta = [menu_lookup.get(i, {"item_id": i, "meal_slot": "Lunch", "price_band": "Standard"}) for i in active_items]
        st.session_state["latest_forecast_df"] = forecast_next_service(df, bundle, max_dt, items_meta)

    fdf = st.session_state["latest_forecast_df"]

    c_adj1, c_adj2 = st.columns(2)
    pen_mult = c_adj1.slider("Shortage Penalty Multiplier (Global Sensitivity)", 0.5, 2.5, 1.0, 0.1)
    disp_mult = c_adj2.slider("Disposal Cost Multiplier (Global Sensitivity)", 0.5, 2.5, 1.0, 0.1)

    rec_rows = []
    for _, r in fdf.iterrows():
        iid = r["item_id"]
        m = menu_lookup.get(iid, {})
        uc = float(m.get("unit_cost", 20.0))
        sp = float(m.get("selling_price", 50.0))
        pen = float(m.get("shortage_penalty", 15.0)) * pen_mult
        disp = float(m.get("disposal_cost", 4.0)) * disp_mult
        salv = float(m.get("salvage_value", 0.0))
        max_b = int(m.get("max_batch_size", 250))
        shelf = int(m.get("shelf_life_hours", 4))
        is_per = bool(m.get("is_perishable", True))

        res_samples = (bundle.get("residual_map") or {}).get(iid) or bundle.get("global_residuals")
        rec = compute_preparation_recommendation(
            predicted_demand=float(r["predicted_demand"]),
            residual_samples=res_samples,
            uncertainty_std=float(r["uncertainty_std"]),
            unit_cost=uc,
            selling_price=sp,
            shortage_penalty=pen,
            disposal_cost=disp,
            salvage_value=salv,
            max_batch_size=max_b,
            shelf_life_hours=shelf,
            is_perishable=is_per,
        )
        rec_rows.append(
            {
                "Target Date": r["target_date"],
                "Meal Slot": r["meal_slot"],
                "Item ID": iid,
                "Item Name": m.get("item_name", iid),
                "Predicted Demand": rec["predicted_demand"],
                "P10–P90 Range": f"{rec['lower_p10']:.0f} – {rec['upper_p90']:.0f}",
                "Recommended Prep Qty": rec["recommended_qty"],
                "Critical Ratio": f"{rec['critical_ratio']:.1%}",
                "Exp. Leftover": rec["expected_leftover"],
                "Exp. Shortage": rec["expected_shortage"],
                f"Est. Waste Cost ({CURRENCY_SYMBOL})": rec["expected_waste_cost"],
                f"Est. Lost Sales Cost ({CURRENCY_SYMBOL})": rec["expected_lost_sales_cost"],
                f"Total Exp. Cost ({CURRENCY_SYMBOL})": rec["expected_total_cost"],
                "Explanation": rec["explanation"],
                "_raw": rec,
            }
        )

    rec_df = pd.DataFrame(rec_rows)
    st.session_state["latest_recommendations_df"] = rec_df

    tot_prep = int(rec_df["Recommended Prep Qty"].sum())
    tot_waste_c = float(rec_df[f"Est. Waste Cost ({CURRENCY_SYMBOL})"].sum())
    tot_lost_c = float(rec_df[f"Est. Lost Sales Cost ({CURRENCY_SYMBOL})"].sum())

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Total Recommended Prep", f"{tot_prep:,} units", f"Across {len(rec_df)} items", PALETTE["forest_green"])
    with k2:
        render_kpi_card("Est. Waste Cost", f"{CURRENCY_SYMBOL}{tot_waste_c:,.2f}", "Overage = Unit - Salvage + Disposal", PALETTE["warm_yellow"])
    with k3:
        render_kpi_card("Est. Lost-Sales Cost", f"{CURRENCY_SYMBOL}{tot_lost_c:,.2f}", "Underage = Margin + Penalty", PALETTE["tomato_red"])
    with k4:
        render_kpi_card("Total Expected Risk Cost", f"{CURRENCY_SYMBOL}{(tot_waste_c + tot_lost_c):,.2f}", "Horizon: 1 upcoming service", PALETTE["subtle_gold"])

    display_cols = [c for c in rec_df.columns if c not in ("_raw", "Explanation")]
    st.dataframe(rec_df[display_cols], use_container_width=True, hide_index=True)

    fig = go.Figure()
    fig.add_trace(go.Bar(x=rec_df["Item ID"], y=rec_df["Predicted Demand"], name="Predicted Point Demand", marker_color=PALETTE["powder_blue"]))
    fig.add_trace(go.Bar(x=rec_df["Item ID"], y=rec_df["Recommended Prep Qty"], name="Cost-Aware Recommended Prep", marker_color=PALETTE["forest_green"]))
    apply_plotly_theme(fig, "Predicted Demand vs Recommended Preparation Quantity")
    fig.update_layout(barmode="group", height=360)
    st.plotly_chart(fig, use_container_width=True)

    with st.expander("View Per-Item Recommendation Explanations"):
        for _, rr in rec_df.iterrows():
            st.markdown(f"**{rr['Item ID']} ({rr['Item Name']})**: {rr['Explanation']}")

    b1, b2 = st.columns([1, 1])
    if b1.button("Save Recommendations to SQLite"):
        with get_session() as db:
            for _, rr in rec_df.iterrows():
                raw = rr["_raw"]
                db.add(
                    RecommendationRecord(
                        target_date=pd.to_datetime(rr["Target Date"]).date(),
                        meal_slot=rr["Meal Slot"],
                        item_id=rr["Item ID"],
                        predicted_demand=raw["predicted_demand"],
                        recommended_qty=raw["recommended_qty"],
                        critical_ratio=raw["critical_ratio"],
                        overage_cost=raw["overage_cost"],
                        underage_cost=raw["underage_cost"],
                        expected_leftover=raw["expected_leftover"],
                        expected_shortage=raw["expected_shortage"],
                        expected_waste_cost=raw["expected_waste_cost"],
                        expected_lost_sales_cost=raw["expected_lost_sales_cost"],
                        expected_total_cost=raw["expected_total_cost"],
                        explanation=raw["explanation"],
                    )
                )
        st.success("Recommendations saved to SQLite (`recommendations` table).")

    b2.download_button(
        "Download Kitchen Prep Sheet (CSV)",
        data=rec_df[display_cols + ["Explanation"]].to_csv(index=False).encode("utf-8"),
        file_name="canteen_prep_recommendations.csv",
        mime="text/csv",
    )

    render_callout(
        "Food Safety & Cost Assumption Disclosure (NFR-01 / NFR-02)",
        f"Assumptions: Shortage penalty multiplier={pen_mult:.1f}x, Disposal multiplier={disp_mult:.1f}x, salvage=₹0 unless explicitly entered in Menu Management. "
        "Perishable items are strictly capped at single-service shelf life; expired food reuse is never recommended.",
        bg=PALETTE["cream"],
        border=PALETTE["forest_green"],
    )
