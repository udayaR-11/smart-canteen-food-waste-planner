"""Main Streamlit entrypoint for Smart Canteen Food Waste Planner (ML-05)."""
from __future__ import annotations
import streamlit as st

from config import PALETTE, PROJECT_CODE, PROJECT_NAME
from database.db import get_session, init_db
from ml.pipeline import load_saved_model_bundle
from services.dataset_service import DATASET_REGISTRY, ensure_all_datasets_exist, load_registered_dataset
from services.validation_service import get_known_item_ids, persist_validated_dataset, validate_dataframe
from ui.pages import (
    p01_welcome,
    p02_home,
    p03_menu,
    p04_upload,
    p05_validation,
    p06_eda,
    p07_prediction,
    p08_recommendations,
    p09_analytics,
    p10_simulator,
    p11_waste_log,
    p12_override,
    p13_reports_tests,
    p14_docs,
)
from ui.styles import inject_custom_css

st.set_page_config(
    page_title=f"{PROJECT_NAME} ({PROJECT_CODE})",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGES = {
    "1. Welcome / Landing": p01_welcome,
    "2. Home Dashboard": p02_home,
    "3. Menu Management": p03_menu,
    "4. Dataset Upload": p04_upload,
    "5. Data Validation": p05_validation,
    "6. Exploratory Data Analysis": p06_eda,
    "7. Demand Prediction": p07_prediction,
    "8. Preparation Recommendations": p08_recommendations,
    "9. Decision Analytics": p09_analytics,
    "10. Scenario Simulator": p10_simulator,
    "11. Daily Food Waste Log": p11_waste_log,
    "12. Manager Override": p12_override,
    "13. Reports and Testing": p13_reports_tests,
    "14. Documentation": p14_docs,
}


def _bootstrap_session() -> None:
    """Initialize SQLite DB, local datasets, and default 6-month active dataset once per session."""
    if "bootstrapped" not in st.session_state:
        init_db()
        ensure_all_datasets_exist()
        default_id = "canteen_6months_synthetic"
        df_raw, meta = load_registered_dataset(default_id)
        with get_session() as db:
            known = get_known_item_ids(db)
            v_df, issues, summary = validate_dataframe(df_raw, known_item_ids=known)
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
        st.session_state["active_dataset_id"] = default_id
        st.session_state["active_df"] = v_df
        st.session_state["active_meta"] = meta
        st.session_state["active_issues"] = issues
        st.session_state["active_val_summary"] = summary
        st.session_state["active_bundle"] = load_saved_model_bundle(meta["dataset_name"])
        st.session_state["current_page"] = "1. Welcome / Landing"
        st.session_state["bootstrapped"] = True


def main() -> None:
    inject_custom_css()
    _bootstrap_session()

    with st.sidebar:
        st.markdown(
            f"""
            <div style="padding:0.4rem 0 0.8rem 0; border-bottom:1px solid rgba(244,201,93,0.3);">
                <div style="font-size:0.74rem; letter-spacing:0.1em; color:{PALETTE['warm_yellow']}; font-weight:700;">
                    CYBERNAUT • {PROJECT_CODE}
                </div>
                <div style="font-family:Fraunces,Georgia,serif; font-size:1.25rem; font-weight:700; color:{PALETTE['white']}; line-height:1.2; margin-top:0.15rem;">
                    Smart Canteen Food Waste Planner
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Quick dataset switcher in sidebar
        ds_ids = [m["dataset_id"] for m in DATASET_REGISTRY]
        cur_ds_id = st.session_state.get("active_dataset_id", "canteen_6months_synthetic")
        if cur_ds_id in ds_ids:
            idx = ds_ids.index(cur_ds_id)
            picked_ds = st.selectbox(
                "Active Dataset",
                ds_ids,
                index=idx,
                format_func=lambda k: next(m["dataset_name"] for m in DATASET_REGISTRY if m["dataset_id"] == k),
            )
            if picked_ds != cur_ds_id:
                df_raw, meta = load_registered_dataset(picked_ds)
                with get_session() as db:
                    v_df, issues, summary = validate_dataframe(df_raw, get_known_item_ids(db))
                st.session_state["active_dataset_id"] = picked_ds
                st.session_state["active_df"] = v_df
                st.session_state["active_meta"] = meta
                st.session_state["active_issues"] = issues
                st.session_state["active_val_summary"] = summary
                st.session_state["active_bundle"] = load_saved_model_bundle(meta["dataset_name"])
                st.rerun()

        page_names = list(PAGES.keys())
        cur_page = st.session_state.get("current_page", page_names[0])
        if cur_page not in page_names:
            cur_page = page_names[0]
        selected_page = st.radio("Navigation (14 Pages)", page_names, index=page_names.index(cur_page))
        st.session_state["current_page"] = selected_page

        st.markdown("---")
        meta = st.session_state["active_meta"]
        bundle = st.session_state.get("active_bundle")
        st.caption(f"Records: {len(st.session_state['active_df']):,}")
        st.caption(f"Origin: {'Synthetic' if meta.get('is_synthetic', True) else 'Real Public'}")
        st.caption(f"Model: {bundle['selected_model_name'] if bundle else 'Not trained yet'}")

    ctx = {
        "active_df": st.session_state["active_df"],
        "active_meta": st.session_state["active_meta"],
        "active_issues": st.session_state.get("active_issues", []),
        "active_val_summary": st.session_state.get("active_val_summary", {}),
        "active_bundle": st.session_state.get("active_bundle"),
    }
    PAGES[st.session_state["current_page"]].render(ctx)


if __name__ == "__main__":
    main()
