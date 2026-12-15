"""Page 14: Documentation, Mentor Checkpoints, Campus Event Calendar & Surprise Day Log."""
from __future__ import annotations
from datetime import date
import pandas as pd
import streamlit as st
from config import DOCS_DIR, PALETTE
from database.db import get_session
from database.models import CampusEvent, SurpriseDayRecord
from services.log_override_service import add_surprise_day
from ui.styles import render_page_header


def render(ctx: dict) -> None:
    render_page_header(
        "Documentation, Checkpoints, Event Calendar & Surprise Day",
        "Official ML-05 traceability, mentor checkpoints (CP-1 to CP-5), approved campus events, documented surprise demand days, and presentation script.",
        badge="Review-Ready Evidence",
    )

    tabs = st.tabs(
        [
            "Campus Event Calendar (CP-2)",
            "Surprise Day Log (Sec 08)",
            "Checkpoints & Traceability",
            "3–5 Min Demo Script",
            "Project Markdown Docs",
        ]
    )

    with tabs[0]:
        st.markdown("#### Campus Event Calendar (Used for Event Awareness & AT-02 Cancellation)")
        with get_session() as db:
            evs = db.query(CampusEvent).order_by(CampusEvent.event_date).all()
            ev_rows = [
                {
                    "ID": e.id,
                    "Date": e.event_date,
                    "Slot": e.meal_slot,
                    "Event Name": e.event_name,
                    "Type": e.event_type,
                    "Multiplier": e.expected_multiplier,
                    "Cancelled": e.is_cancelled,
                    "Approved By": e.approved_by,
                }
                for e in evs
            ]
        if ev_rows:
            st.dataframe(pd.DataFrame(ev_rows), use_container_width=True, hide_index=True)

        c1, c2 = st.columns(2)
        with c1:
            with st.form("add_event_form"):
                st.markdown("**Add Approved Campus Event**")
                e_dt = st.date_input("Event Date", value=date(2026, 12, 20))
                e_slot = st.selectbox("Meal Slot", ["Lunch", "Breakfast", "Snacks", "Dinner", "All"])
                e_name = st.text_input("Event Name", value="Alumni Meet Lunch")
                e_type = st.selectbox("Event Type", ["Tech Fest", "Cultural Fest", "Seminar", "Placement Drive", "Sports Meet"])
                e_mult = st.number_input("Expected Demand Multiplier", 1.0, 2.5, 1.25, 0.05)
                e_app = st.text_input("Approved By", value="Student Affairs")
                if st.form_submit_button("Save Event"):
                    try:
                        with get_session() as db:
                            db.add(
                                CampusEvent(
                                    event_date=e_dt,
                                    meal_slot=e_slot,
                                    event_name=e_name,
                                    event_type=e_type,
                                    expected_multiplier=e_mult,
                                    approved_by=e_app,
                                )
                            )
                        st.success(f"Added event '{e_name}' on {e_dt}.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not add event: {exc}")

        with c2:
            if ev_rows:
                st.markdown("**Toggle Event Cancellation (AT-02 Demo)**")
                sel_ev = st.selectbox("Select Event", [r["ID"] for r in ev_rows], format_func=lambda i: next(f"{r['Date']} — {r['Event Name']} (Cancelled={r['Cancelled']})" for r in ev_rows if r["ID"] == i))
                if st.button("Toggle Cancelled Status"):
                    with get_session() as db:
                        obj = db.query(CampusEvent).filter(CampusEvent.id == sel_ev).first()
                        obj.is_cancelled = not obj.is_cancelled
                    st.success("Updated event cancellation status.")
                    st.rerun()

    with tabs[1]:
        st.markdown("#### Documented Surprising Demand Days (Unique Team Constraint — Sec 08)")
        with get_session() as db:
            surprises = db.query(SurpriseDayRecord).order_by(SurpriseDayRecord.surprise_date.desc()).all()
            if surprises:
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "Date": s.surprise_date,
                                "Slot": s.meal_slot,
                                "Item": s.item_id,
                                "Expected": s.expected_demand,
                                "Actual Observed": s.actual_observed_demand,
                                "Root Cause": s.root_cause,
                                "Lesson Learned": s.lesson_learned,
                            }
                            for s in surprises
                        ]
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
        with st.form("surprise_day_form"):
            sc1, sc2, sc3 = st.columns(3)
            s_dt = sc1.date_input("Surprise Date", value=date(2026, 11, 12))
            s_slot = sc2.selectbox("Slot", ["Lunch", "Breakfast", "Snacks", "Dinner"])
            s_item = sc3.text_input("Item ID", value="ITEM_SAMOSA")
            sc4, sc5 = st.columns(2)
            s_exp = sc4.number_input("Expected Demand", min_value=0.0, value=160.0)
            s_act = sc5.number_input("Actual Observed Demand", min_value=0.0, value=255.0)
            s_cause = st.text_input("Root Cause", value="Unexpected evening rainstorm kept commuters on campus.")
            s_lesson = st.text_input("Lesson Learned", value="Increase rainy-day Snacks buffer by +20%.")
            if st.form_submit_button("Document Surprise Day"):
                with get_session() as db:
                    add_surprise_day(db, s_dt, s_slot, s_item, s_exp, s_act, s_cause, s_lesson)
                st.success("Surprise day documented in SQLite.")
                st.rerun()

    with tabs[2]:
        st.markdown("#### Mentor Checkpoints (CP-1 to CP-5) & Requirement Traceability")
        cp_df = pd.DataFrame(
            [
                {"Checkpoint": "CP-1", "Evidence": "Verify inventory reconciliation and identify censored days", "Where to Demo": "Page 5: Data Validation"},
                {"Checkpoint": "CP-2", "Evidence": "Approve event calendar and prohibit fabricated observed sales", "Where to Demo": "Page 14: Event Calendar & Page 4/5"},
                {"Checkpoint": "CP-3", "Evidence": "Check baseline, forecast intervals and by-item errors", "Where to Demo": "Page 7: Demand Prediction"},
                {"Checkpoint": "CP-4", "Evidence": "Defend waste-vs-stock-out penalty choices", "Where to Demo": "Page 8 & Page 9: Recommendations & Decision Analytics"},
                {"Checkpoint": "CP-5", "Evidence": "Vary perishability or penalty during live demonstration", "Where to Demo": "Page 10: Scenario Simulator & Page 13: AT-03"},
            ]
        )
        st.dataframe(cp_df, use_container_width=True, hide_index=True)

    with tabs[3]:
        demo_path = DOCS_DIR / "demo_script.md"
        if demo_path.exists():
            st.markdown(demo_path.read_text(encoding="utf-8"))
        else:
            st.info("3–5 minute presentation script will appear here once docs are generated.")

    with tabs[4]:
        md_files = sorted(DOCS_DIR.glob("*.md"))
        if md_files:
            sel_doc = st.selectbox("Select Documentation File", md_files, format_func=lambda p: p.name)
            st.markdown(sel_doc.read_text(encoding="utf-8"))
        else:
            st.info("No markdown documentation files found in `docs/` yet.")
