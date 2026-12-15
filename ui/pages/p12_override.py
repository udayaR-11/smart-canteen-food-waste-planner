"""Page 12: Manager Override & Governance Audit Trail."""
from __future__ import annotations
from datetime import date
import pandas as pd
import streamlit as st
from config import PALETTE
from database.db import get_session
from database.models import RecommendationRecord
from services.log_override_service import get_menu_lookup, get_overrides_df, save_manager_override
from ui.styles import render_callout, render_page_header


def render(ctx: dict) -> None:
    render_page_header(
        "Manager Override & Decision Audit Trail",
        "Allow canteen managers to adjust recommended prep quantities while logging original advice, delta, reason, and staff sign-off.",
        badge="FR-05 • Audit Trail",
    )

    with get_session() as db:
        menu_lookup = get_menu_lookup(db)
        recs = db.query(RecommendationRecord).order_by(RecommendationRecord.created_at.desc()).limit(25).all()
        rec_choices = {
            r.id: f"#{r.id} | {r.target_date} | {r.meal_slot} | {r.item_id} | Model Rec={r.recommended_qty}"
            for r in recs
        }

    st.markdown("### Record a Manager Quantity Override")
    mode = st.radio("Override Source", ["From Saved Model Recommendation", "Manual Item Entry"], horizontal=True)

    if mode == "From Saved Model Recommendation" and rec_choices:
        sel_rec_id = st.selectbox("Select Saved Recommendation", list(rec_choices.keys()), format_func=lambda k: rec_choices[k])
        with get_session() as db:
            rec_obj = db.query(RecommendationRecord).filter(RecommendationRecord.id == sel_rec_id).first()
            r_date, r_slot, r_item, r_qty = rec_obj.target_date, rec_obj.meal_slot, rec_obj.item_id, rec_obj.recommended_qty
    else:
        if mode == "From Saved Model Recommendation" and not rec_choices:
            st.info("No saved recommendations in DB yet — using manual item selection (or save recommendations on Page 8).")
        c_m1, c_m2, c_m3, c_m4 = st.columns(4)
        r_date = c_m1.date_input("Target Service Date", value=date.today())
        r_item = c_m2.selectbox("Item ID", sorted(menu_lookup.keys()) or ["ITEM_THALI"])
        r_slot = c_m3.selectbox("Meal Slot", ["Breakfast", "Lunch", "Snacks", "Dinner"])
        r_qty = int(c_m4.number_input("Original Model Recommended Qty", min_value=0, value=120))
        sel_rec_id = None

    with st.form("override_form"):
        o1, o2, o3 = st.columns(3)
        o1.metric("Model Recommended Qty", f"{r_qty} units")
        mgr_qty = o2.number_input("Manager Selected Qty", min_value=0, value=int(r_qty), step=5)
        delta_preview = int(mgr_qty) - int(r_qty)
        o3.metric("Override Delta", f"{delta_preview:+d} units")

        o4, o5, o6 = st.columns([2.0, 1.0, 1.0])
        reason = o4.text_input("Override Reason (Required)", value="Hostel excursion bus departing early; reduce lunch batch.")
        initials = o5.text_input("Staff Initials", value="UKR")
        role = o6.selectbox("Staff Role", ["Canteen Manager", "Head Chef", "Operations Supervisor"])

        if st.form_submit_button("Submit & Record Override"):
            try:
                with get_session() as db:
                    ov = save_manager_override(
                        db,
                        target_date=r_date,
                        meal_slot=r_slot,
                        item_id=r_item,
                        original_recommended_qty=int(r_qty),
                        manager_selected_qty=int(mgr_qty),
                        override_reason=reason,
                        staff_initials=initials,
                        staff_role=role,
                        recommendation_id=sel_rec_id,
                    )
                st.success(f"Override #{ov.id} recorded: {r_item} {r_qty} -> {mgr_qty} ({ov.delta_qty:+d}) by {ov.staff_initials}.")
                st.rerun()
            except Exception as exc:
                st.error(f"Override failed: {exc}")

    st.markdown("### Override Audit Log")
    with get_session() as db:
        ov_df = get_overrides_df(db)
    if ov_df.empty:
        st.caption("No manager overrides recorded yet.")
    else:
        st.dataframe(ov_df, use_container_width=True, hide_index=True)

    render_callout(
        "Human-in-the-Loop Governance",
        "The model never forces blind automation. Managers retain final authority while every quantity change is preserved for post-service waste vs stock-out attribution.",
        bg=PALETTE["cream"],
        border=PALETTE["forest_green"],
    )
