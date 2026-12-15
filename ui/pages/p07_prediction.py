"""Page 7: Demand Prediction (Train Chronological ML Pipeline + Generate Upcoming Forecasts)."""
from __future__ import annotations
import json
from datetime import date, timedelta
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from config import PALETTE
from database.db import get_session
from database.models import ForecastRecord, ModelRun
from ml.pipeline import forecast_next_service, train_and_evaluate_pipeline
from services.log_override_service import get_menu_lookup
from ui.styles import apply_plotly_theme, render_callout, render_kpi_card, render_page_header


def render(ctx: dict) -> None:
    df = ctx["active_df"]
    meta = ctx["active_meta"]
    bundle = ctx["active_bundle"]

    render_page_header(
        "Demand Forecasting & Model Comparison",
        f"Chronological 70/15/15 Train/Val/Test split with leak-free lag features — {meta['dataset_name']}",
        badge="FR-02 • Scikit-learn + Joblib",
    )

    if df.empty:
        st.warning("No active dataset loaded.")
        return

    if st.button("Train & Evaluate All Models on Active Dataset"):
        with st.spinner("Training Rolling+Weekday Baseline, Ridge, Random Forest, and HistGradientBoosting..."):
            try:
                new_bundle = train_and_evaluate_pipeline(
                    df=df,
                    dataset_name=meta["dataset_name"],
                    dataset_version="v1.0",
                )
                with get_session() as db:
                    db.add(
                        ModelRun(
                            dataset_name=meta["dataset_name"],
                            dataset_version="v1.0",
                            selected_model=new_bundle["selected_model_name"],
                            baseline_model=new_bundle["baseline_model_name"],
                            ml_outperformed_baseline=bool(new_bundle["ml_outperformed_baseline"]),
                            train_rows=new_bundle["split_info"]["train_rows"],
                            val_rows=new_bundle["split_info"]["val_rows"],
                            test_rows=new_bundle["split_info"]["test_rows"],
                            val_mae=new_bundle["val_metrics"]["mae"],
                            val_rmse=new_bundle["val_metrics"]["rmse"],
                            test_mae=new_bundle["test_metrics"]["mae"],
                            test_rmse=new_bundle["test_metrics"]["rmse"],
                            baseline_test_mae=new_bundle["baseline_test_metrics"]["mae"],
                            baseline_test_rmse=new_bundle["baseline_test_metrics"]["rmse"],
                            features_json=json.dumps(new_bundle["features"]),
                            hyperparams_json=json.dumps(new_bundle["hyperparams"], default=str),
                            metrics_json=json.dumps(new_bundle["leaderboard"]),
                            model_artifact_path=new_bundle["artifact_path"],
                        )
                    )
                st.session_state["active_bundle"] = new_bundle
                bundle = new_bundle
                st.success(f"Training complete! Saved Joblib artifact: {new_bundle['artifact_path']}")
            except Exception as exc:
                st.error(f"Model training error: {exc}")

    if not bundle:
        st.info("Click 'Train & Evaluate All Models on Active Dataset' above to train and save the forecasting model.")
        return

    if bundle["ml_outperformed_baseline"]:
        render_callout(
            f"Selected Model: {bundle['selected_model_name']} (Outperformed Baseline on Validation)",
            f"Validation MAE={bundle['val_metrics']['mae']:.2f} vs Baseline {bundle['baseline_val_metrics']['mae']:.2f}. "
            f"Chronological Splits — Train: {bundle['split_info']['train_range']} ({bundle['split_info']['train_rows']} rows), "
            f"Val: {bundle['split_info']['val_range']} ({bundle['split_info']['val_rows']} rows), "
            f"Test: {bundle['split_info']['test_range']} ({bundle['split_info']['test_rows']} rows).",
            bg=PALETTE["butter_yellow"],
            border=PALETTE["leaf_green"],
        )
    else:
        render_callout(
            "Honest Evaluation: Baseline Selected",
            f"No candidate ML model beat the Rolling + Matching Weekday Baseline on Validation MAE "
            f"(Best ML={bundle['best_ml_candidate']}, Baseline Val MAE={bundle['baseline_val_metrics']['mae']:.2f}). "
            "Per ML-05 policy, the simpler baseline is honestly retained for inference.",
            bg=PALETTE["powder_blue"],
            border=PALETTE["tomato_red"],
        )

    lb_df = pd.DataFrame(bundle["leaderboard"])
    c1, c2 = st.columns([1.15, 1.0])
    with c1:
        st.markdown("#### Model Leaderboard (Chronological Evaluation)")
        st.dataframe(lb_df, use_container_width=True, hide_index=True)
    with c2:
        fig_lb = px.bar(
            lb_df.melt(id_vars=["Model"], value_vars=["Val MAE", "Test MAE"], var_name="Split", value_name="MAE"),
            x="Model",
            y="MAE",
            color="Split",
            barmode="group",
            color_discrete_map={"Val MAE": PALETTE["powder_blue"], "Test MAE": PALETTE["forest_green"]},
        )
        apply_plotly_theme(fig_lb, "Validation vs Test MAE Across Models")
        fig_lb.update_layout(height=300)
        st.plotly_chart(fig_lb, use_container_width=True)

    st.markdown("#### Segmented Errors & Top-3 Error Examples")
    seg_tabs = st.tabs(["By Item", "By Meal Slot", "By Day Type", "Event Days", "Top 3 Test Errors"])
    for tab, key in zip(seg_tabs[:4], ["item_id", "meal_slot", "day_type", "event_flag"]):
        with tab:
            st.dataframe(pd.DataFrame(bundle["segmented_errors"].get(key, [])), use_container_width=True, hide_index=True)
    with seg_tabs[4]:
        st.dataframe(pd.DataFrame(bundle.get("error_examples", [])), use_container_width=True, hide_index=True)

    st.divider()
    st.markdown("### Generate Next-Service Demand Forecast (with P10–P90 Uncertainty)")
    with get_session() as db:
        menu_lookup = get_menu_lookup(db)

    # Match items in active dataset with menu metadata
    active_items = sorted(df["item_id"].unique().tolist())
    items_meta = [
        menu_lookup.get(
            iid,
            {
                "item_id": iid,
                "item_name": iid,
                "meal_slot": str(df[df["item_id"] == iid]["meal_slot"].mode().iloc[0]),
                "price_band": "Standard",
                "unit_cost": 20.0,
                "selling_price": 50.0,
                "shortage_penalty": 15.0,
                "disposal_cost": 4.0,
                "salvage_value": 0.0,
                "shelf_life_hours": 4,
                "max_batch_size": 250,
                "is_perishable": True,
            },
        )
        for iid in active_items
    ]

    max_hist_dt = pd.to_datetime(df["service_date"]).max().date()
    fc1, fc2, fc3, fc4 = st.columns(4)
    target_dt = fc1.date_input("Target Service Date", value=max_hist_dt + timedelta(days=1))
    ev_flag = fc2.selectbox("Campus Event Planned?", [0, 1], format_func=lambda x: "Yes (Event Day)" if x == 1 else "No (Normal)")
    ev_type = fc3.selectbox("Event Type", ["None", "Tech Fest", "Cultural Evening", "Placement Drive", "Seminar"])
    weather = fc4.selectbox("Pre-Service Weather Forecast", ["Clear", "Cloudy", "Rainy", "Humid"])

    if st.button("Generate & Save Forecast"):
        f_df = forecast_next_service(
            history_df=df,
            bundle=bundle,
            target_date=target_dt,
            items_meta=items_meta,
            event_flag=ev_flag,
            event_type=ev_type if ev_flag == 1 else "None",
            weather=weather,
        )
        with get_session() as db:
            for _, r in f_df.iterrows():
                db.add(
                    ForecastRecord(
                        dataset_name=meta["dataset_name"],
                        target_date=r["target_date"],
                        meal_slot=r["meal_slot"],
                        item_id=r["item_id"],
                        event_flag=int(r["event_flag"]),
                        day_type=r["day_type"],
                        predicted_demand=float(r["predicted_demand"]),
                        lower_p10=float(r["lower_p10"]),
                        upper_p90=float(r["upper_p90"]),
                        uncertainty_std=float(r["uncertainty_std"]),
                        baseline_demand=float(r["baseline_demand"]),
                        model_used=str(r["model_used"]),
                    )
                )
        st.session_state["latest_forecast_df"] = f_df
        st.success(f"Generated & saved {len(f_df)} item forecasts for {target_dt}.")

    if "latest_forecast_df" in st.session_state and not st.session_state["latest_forecast_df"].empty:
        fdf = st.session_state["latest_forecast_df"]
        st.dataframe(fdf, use_container_width=True, hide_index=True)
        fig_f = go.Figure()
        fig_f.add_trace(
            go.Bar(
                x=fdf["item_id"],
                y=fdf["predicted_demand"],
                name="ML Predicted Demand",
                marker_color=PALETTE["forest_green"],
                error_y=dict(
                    type="data",
                    symmetric=False,
                    array=(fdf["upper_p90"] - fdf["predicted_demand"]).tolist(),
                    arrayminus=(fdf["predicted_demand"] - fdf["lower_p10"]).tolist(),
                    color=PALETTE["tomato_red"],
                ),
            )
        )
        fig_f.add_trace(go.Scatter(x=fdf["item_id"], y=fdf["baseline_demand"], mode="markers", name="Baseline", marker=dict(color=PALETTE["warm_yellow"], size=11, line=dict(width=1.5, color=PALETTE["chocolate_brown"]))))
        apply_plotly_theme(fig_f, f"Next-Service Demand Forecast with P10–P90 Uncertainty ({fdf['target_date'].iloc[0]})")
        st.plotly_chart(fig_f, use_container_width=True)
