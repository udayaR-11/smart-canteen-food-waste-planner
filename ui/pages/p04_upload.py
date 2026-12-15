"""Page 4: Dataset Upload, Multi-Dataset Selection, Comparison, and Column Mapping."""
from __future__ import annotations
import pandas as pd
import plotly.express as px
import streamlit as st
from config import DATASETS_DIR, PALETTE, REQUIRED_COLUMNS
from database.db import get_session
from services.dataset_service import (
    DATASET_REGISTRY,
    apply_column_mapping,
    compute_dataset_comparison_table,
    load_registered_dataset,
)
from services.validation_service import get_known_item_ids, persist_validated_dataset, validate_dataframe
from ui.styles import apply_plotly_theme, render_callout, render_page_header


def render(ctx: dict) -> None:
    render_page_header(
        "Dataset Selection, Comparison & CSV Upload",
        "Switch between 3-month, 6-month, 12-month synthetic canteen logs and real public datasets, or upload any CSV via Column Mapper.",
        badge="Data Hub",
    )

    st.markdown("### 1. Multi-Dataset Comparison (Local & Verified Open Datasets)")
    comp_df = compute_dataset_comparison_table()
    st.dataframe(comp_df.drop(columns=["dataset_id"]), use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2)
    with c1:
        fig1 = px.bar(
            comp_df,
            x="Duration (Days)",
            y="Dataset Name",
            color="Type",
            orientation="h",
            color_discrete_map={"Synthetic": PALETTE["warm_yellow"], "Real Public": PALETTE["forest_green"]},
        )
        apply_plotly_theme(fig1, "Dataset Span (Days) — Synthetic vs Real Public")
        fig1.update_layout(height=300)
        st.plotly_chart(fig1, use_container_width=True)
    with c2:
        fig2 = px.bar(
            comp_df,
            x="Total Records",
            y="Dataset Name",
            color="Type",
            orientation="h",
            color_discrete_map={"Synthetic": PALETTE["powder_blue"], "Real Public": PALETTE["leaf_green"]},
        )
        apply_plotly_theme(fig2, "Total Service Records Available")
        fig2.update_layout(height=300)
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("### 2. Select Built-in Local Dataset")
    options = {m["dataset_id"]: f"{m['dataset_name']} — [{m['license_info']}]" for m in DATASET_REGISTRY}
    sel_ds = st.selectbox("Choose Dataset", list(options.keys()), format_func=lambda k: options[k], index=1)
    if st.button("Load Selected Dataset into Active Pipeline"):
        df_raw, meta = load_registered_dataset(sel_ds)
        with get_session() as db:
            v_df, issues, summary = validate_dataframe(df_raw, get_known_item_ids(db))
            persist_validated_dataset(
                db,
                dataset_name=meta["dataset_name"],
                validated_df=v_df,
                issues=issues,
                source_type="builtin",
                source_url=meta["source_url"],
                license_info=meta["license_info"],
                is_synthetic=meta["is_synthetic"],
                file_path=meta["file_path"],
            )
        st.session_state["active_dataset_id"] = sel_ds
        st.session_state["active_df"] = v_df
        st.session_state["active_meta"] = meta
        st.session_state["active_issues"] = issues
        st.session_state["active_val_summary"] = summary
        st.success(f"Loaded '{meta['dataset_name']}' ({len(v_df)} rows, {summary['censored_rows']} censored sell-out rows detected).")
        st.rerun()

    st.divider()
    st.markdown("### 3. Upload Custom CSV & Column-Mapping Interface")
    col_tmpl, col_note = st.columns([1.0, 2.0])
    with col_tmpl:
        tmpl_path = DATASETS_DIR / "canteen_template_blank.csv"
        if tmpl_path.exists():
            st.download_button(
                "Download Blank Observation Template CSV",
                data=tmpl_path.read_bytes(),
                file_name="canteen_template_blank.csv",
                mime="text/csv",
            )
    with col_note:
        render_callout(
            "Zero Silent Fabrication",
            "Uploaded CSVs preserve original columns in SQLite raw_json. If your CSV uses different column names (e.g., Date, Item, Qty_Sold), map them below before validating.",
            bg=PALETTE["cream"],
            border=PALETTE["powder_blue"],
        )

    uploaded = st.file_uploader("Upload CSV Dataset", type=["csv"])
    if uploaded is not None:
        try:
            raw_up = pd.read_csv(uploaded)
            if raw_up.empty:
                st.error("Uploaded CSV is empty (0 rows).")
                return
            st.write(f"Preview of uploaded file (`{uploaded.name}`, {len(raw_up)} rows × {len(raw_up.columns)} cols):")
            st.dataframe(raw_up.head(5), use_container_width=True)

            cols_avail = ["-- Use Default / None --"] + list(raw_up.columns)
            st.markdown("#### Map Your Columns to ML-05 Standard Schema")
            mapping = {}
            m_cols = st.columns(3)
            for idx, req_col in enumerate(REQUIRED_COLUMNS):
                default_idx = 0
                for c_idx, c_name in enumerate(cols_avail):
                    if c_name.lower() == req_col.lower():
                        default_idx = c_idx
                        break
                mapping[req_col] = m_cols[idx % 3].selectbox(
                    f"Target: {req_col}",
                    cols_avail,
                    index=default_idx,
                    key=f"map_{req_col}",
                )

            c_def1, c_def2, c_def3 = st.columns(3)
            def_slot = c_def1.selectbox("Default meal_slot (if unmapped)", ["Lunch", "Breakfast", "Snacks", "Dinner"])
            def_band = c_def2.selectbox("Default price_band (if unmapped)", ["Standard", "Budget", "Premium"])
            def_day = c_def3.selectbox("Default day_type (if unmapped)", ["Weekday", "Weekend", "Exam"])

            custom_name = st.text_input("Dataset Name", value=f"Custom Upload: {uploaded.name}")
            is_syn_up = st.checkbox("Label records as Synthetic?", value=False)

            if st.button("Map, Validate & Load Uploaded CSV"):
                mapped = apply_column_mapping(
                    raw_up,
                    mapping,
                    defaults={
                        "meal_slot": def_slot,
                        "price_band": def_band,
                        "event_flag": 0,
                        "day_type": def_day,
                    },
                )
                with get_session() as db:
                    v_df, issues, summary = validate_dataframe(mapped, get_known_item_ids(db))
                    if summary["missing_columns"]:
                        st.error(f"Mapping incomplete — missing required columns: {summary['missing_columns']}")
                    else:
                        persist_validated_dataset(
                            db,
                            dataset_name=custom_name,
                            validated_df=v_df,
                            issues=issues,
                            source_type="csv_upload",
                            source_url=uploaded.name,
                            license_info="User Uploaded CSV",
                            is_synthetic=is_syn_up,
                            column_mapping=mapping,
                        )
                        st.session_state["active_dataset_id"] = "custom_upload"
                        st.session_state["active_df"] = v_df
                        st.session_state["active_meta"] = {
                            "dataset_id": "custom_upload",
                            "dataset_name": custom_name,
                            "source": uploaded.name,
                            "license_info": "User Uploaded CSV",
                            "is_synthetic": is_syn_up,
                            "supports_waste_metrics": "leftover_units" in mapping and mapping["leftover_units"] != "-- Use Default / None --",
                        }
                        st.session_state["active_issues"] = issues
                        st.session_state["active_val_summary"] = summary
                        st.success(f"Validated & loaded {summary['valid_rows']}/{summary['total_rows']} valid rows ({summary['error_count']} errors, {summary['warning_count']} warnings).")
        except Exception as exc:
            st.error(f"Invalid CSV file: {exc}")
