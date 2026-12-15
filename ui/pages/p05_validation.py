"""Page 5: Data Validation, Inventory Reconciliation, Censored Demand & Audit Corrections."""
from __future__ import annotations
import pandas as pd
import streamlit as st
from config import PALETTE
from database.db import get_session
from database.models import CorrectionAudit, ServiceRecord
from services.validation_service import apply_manual_correction, get_known_item_ids, validate_dataframe
from ui.styles import render_callout, render_kpi_card, render_page_header


def render(ctx: dict) -> None:
    df = ctx["active_df"]
    meta = ctx["active_meta"]

    render_page_header(
        "Data Validation, Reconciliation & Censoring Audit",
        f"FR-01 Inventory Check (Prepared = Sold + Leftover + Documented Disposal) & Early Sell-Out Censoring — {meta['dataset_name']}",
        badge="FR-01 • FR-03 • NFR-03",
    )

    if df.empty:
        st.warning("No dataset loaded.")
        return

    with get_session() as db:
        known = get_known_item_ids(db)
    v_df, issues, summary = validate_dataframe(df, known_item_ids=known)

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card("Valid Rows", f"{summary['valid_rows']}/{summary['total_rows']}", f"{summary['error_count']} errors", PALETTE["leaf_green"])
    with k2:
        render_kpi_card("Duplicates", f"{summary['duplicate_count']}", "Key: date + slot + item", PALETTE["warm_yellow"])
    with k3:
        render_kpi_card("Recon Mismatches", f"{summary['reconciliation_mismatches']}", "Prepared != Sold+Left+Disp", PALETTE["tomato_red"])
    with k4:
        render_kpi_card("Unknown Items", f"{len(summary['unknown_items'])}", ", ".join(summary["unknown_items"]) or "All in catalog", PALETTE["powder_blue"])
    with k5:
        render_kpi_card("Censored Sell-Outs", f"{summary['censored_rows']}", "Observed sales preserved", PALETTE["subtle_gold"])

    t1, t2, t3 = st.tabs(["Validation Issues Log", "Censored Demand Comparison (AT-01)", "Manual Corrections & Closure Days (NFR-03)"])

    with t1:
        if issues:
            st.dataframe(pd.DataFrame(issues), use_container_width=True, hide_index=True)
        else:
            st.success("Zero schema, duplicate, negative, invalid-date, or reconciliation issues found!")

    with t2:
        render_callout(
            "Censored Demand Policy (AT-01)",
            "When leftover_units == 0 and units_sold >= units_prepared (with no disposal explanation), observed sales understate true demand. "
            "Original units_sold is NEVER overwritten; estimated_demand is clearly labelled as an approximation derived from comparable uncensored services.",
            bg=PALETTE["butter_yellow"],
            border=PALETTE["tomato_red"],
        )
        cens_rows = v_df[v_df.get("censored_flag", 0) == 1] if "censored_flag" in v_df.columns else pd.DataFrame()
        if not cens_rows.empty:
            cols = [c for c in ("service_date", "meal_slot", "item_id", "day_type", "units_prepared", "units_sold", "leftover_units", "estimated_demand", "censoring_method") if c in cens_rows.columns]
            st.dataframe(cens_rows[cols].head(50), use_container_width=True, hide_index=True)
        else:
            st.info("No censored sell-out rows detected in this dataset.")

    with t3:
        st.markdown("#### Apply Explicit Audited Correction (Never Silently Modifies Data)")
        with get_session() as db:
            recs = (
                db.query(ServiceRecord)
                .filter(ServiceRecord.dataset_name == meta["dataset_name"])
                .order_by(ServiceRecord.service_date.desc())
                .limit(100)
                .all()
            )
            rec_options = {
                r.id: f"#{r.id} | {r.service_date} | {r.meal_slot} | {r.item_id} | Prep={r.units_prepared}, Sold={r.units_sold}, Left={r.leftover_units}"
                for r in recs
            }
        if rec_options:
            with st.form("correction_form"):
                sel_rec = st.selectbox("Select Service Record", list(rec_options.keys()), format_func=lambda k: rec_options[k])
                c_a, c_b = st.columns(2)
                fld = c_a.selectbox("Field to Correct", ["units_prepared", "units_sold", "leftover_units", "disposal_units", "is_closure_day"])
                new_val = c_b.text_input("New Value (number or True/False for closure day)", value="0")
                c_c, c_d = st.columns(2)
                reason = c_c.text_input("Audit Reason (required)", value="Unusual campus closure / manual ledger verification")
                who = c_d.text_input("Staff Initials / Role", value="Canteen Manager")
                if st.form_submit_button("Apply Audited Correction"):
                    try:
                        with get_session() as db:
                            apply_manual_correction(db, sel_rec, fld, new_val, reason, who)
                        st.success("Correction saved and logged to audit trail.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Correction failed: {exc}")
        else:
            st.info("Persist the dataset from Dataset Upload to edit records in SQLite.")

        st.markdown("#### Corrections Audit Trail")
        with get_session() as db:
            audits = db.query(CorrectionAudit).order_by(CorrectionAudit.corrected_at.desc()).limit(50).all()
            if audits:
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "Date": a.service_date,
                                "Item": a.item_id,
                                "Field": a.field_changed,
                                "Old": a.old_value,
                                "New": a.new_value,
                                "Reason": a.reason,
                                "By": a.corrected_by,
                                "At": a.corrected_at,
                            }
                            for a in audits
                        ]
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.caption("No manual corrections recorded yet.")
