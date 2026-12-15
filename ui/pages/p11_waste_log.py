"""Page 11: Daily Food Waste Log (Inspired by CozyOak Daily Food Waste Log reference)."""
from __future__ import annotations
from datetime import date, timedelta
import pandas as pd
import plotly.express as px
import streamlit as st
from config import CURRENCY_SYMBOL, PALETTE
from database.db import get_session
from services.log_override_service import add_waste_log_entry, get_menu_lookup, get_waste_logs_df
from ui.styles import apply_plotly_theme, render_page_header


def render(ctx: dict) -> None:
    render_page_header(
        "Daily Food Waste Log",
        "Record food loss as it happens — Item • Quantity • Reason • Cost — stored persistently in SQLite.",
        badge="Kitchen Operations Ledger",
    )

    with get_session() as db:
        menu_lookup = get_menu_lookup(db)
        logs_df = get_waste_logs_df(db)

    item_ids = sorted(menu_lookup.keys()) or ["ITEM_THALI", "ITEM_DOSA", "ITEM_BIRYANI"]

    st.markdown('<div class="waste-log-sheet">', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:2px solid {PALETTE['forest_green']}; padding-bottom:0.5rem; margin-bottom:0.85rem;">
            <div>
                <div style="font-size:0.75rem; font-weight:700; color:{PALETTE['leaf_green']}; letter-spacing:0.08em;">CAMPUS CANTEEN OPERATIONS • FORM LOG</div>
                <div style="font-family:Fraunces,Georgia,serif; font-size:1.35rem; font-weight:700; color:{PALETTE['chocolate_brown']};">FOOD WASTE LOG</div>
            </div>
            <div style="text-align:right; font-size:0.85rem; color:{PALETTE['chocolate_brown']};">
                <strong>Date:</strong> {date.today().isoformat()} &nbsp;|&nbsp; <strong>Currency:</strong> {CURRENCY_SYMBOL}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form("waste_log_form"):
        c1, c2, c3, c4 = st.columns(4)
        w_date = c1.date_input("Service Date", value=date.today())
        w_slot = c2.selectbox("Meal Slot", ["Breakfast", "Lunch", "Snacks", "Dinner"])
        w_item = c3.selectbox("Menu Item", item_ids)
        default_uc = float(menu_lookup.get(w_item, {}).get("unit_cost", 20.0))
        w_uc = c4.number_input(f"Unit Cost ({CURRENCY_SYMBOL})", min_value=0.0, value=default_uc, step=1.0)

        c5, c6, c7, c8 = st.columns(4)
        w_prep = c5.number_input("Units Prepared", min_value=0.0, value=100.0, step=5.0)
        w_sold = c6.number_input("Units Sold", min_value=0.0, value=88.0, step=5.0)
        w_left = c7.number_input("Leftover Units", min_value=0.0, value=10.0, step=1.0)
        w_disp = c8.number_input("Documented Disposal Units", min_value=0.0, value=2.0, step=1.0)

        c9, c10, c11 = st.columns(3)
        w_reason = c9.selectbox("Disposal / Waste Reason", ["Overproduction", "Spoilage", "Expired", "Prep Error", "Damaged", "Rainy Drop"])
        w_rec_by = c10.text_input("Recorded By", value="R. Patel")
        w_rev_by = c11.text_input("Manager Review", value="Canteen Manager")
        w_note = st.text_input("Corrective Action / Prevention Note", value="Check next-day forecast and adjust buffer.")

        if st.form_submit_button("Log Waste Entry to SQLite"):
            try:
                with get_session() as db:
                    entry = add_waste_log_entry(
                        db,
                        log_date=w_date,
                        meal_slot=w_slot,
                        item_id=w_item,
                        units_prepared=w_prep,
                        units_sold=w_sold,
                        leftover_units=w_left,
                        disposal_units=w_disp,
                        disposal_reason=w_reason,
                        unit_cost=w_uc,
                        corrective_note=w_note,
                        recorded_by=w_rec_by,
                        reviewed_by=w_rev_by,
                    )
                st.success(f"Logged entry #{entry.id} ({w_item}): Estimated Loss Cost = {CURRENCY_SYMBOL}{entry.estimated_loss_cost:.2f}")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not log entry: {exc}")

    st.markdown('<div class="waste-log-pill">ITEM • QUANTITY • REASON • COST</div>', unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("### Historical Waste Log & Summaries")
    if logs_df.empty:
        st.info("No manual waste log entries recorded yet. Submit the form above to record your first observation.")
        return

    f1, f2 = st.columns(2)
    items_logged = sorted(logs_df["item_id"].unique().tolist())
    sel_filter_items = f1.multiselect("Filter by Item", items_logged, default=items_logged)
    min_d = pd.to_datetime(logs_df["log_date"]).min().date()
    max_d = pd.to_datetime(logs_df["log_date"]).max().date()
    date_rng = f2.date_input("Filter Date Range", value=(min_d, max_d))

    filt = logs_df[logs_df["item_id"].isin(sel_filter_items)].copy()
    if isinstance(date_rng, tuple) and len(date_rng) == 2:
        d_s, d_e = date_rng
        filt = filt[(pd.to_datetime(filt["log_date"]).dt.date >= d_s) & (pd.to_datetime(filt["log_date"]).dt.date <= d_e)]

    tot_loss = float(filt["estimated_loss_cost"].sum())
    st.metric(f"Total Estimated Waste Cost (Filtered Log)", f"{CURRENCY_SYMBOL}{tot_loss:,.2f}")
    st.dataframe(filt, use_container_width=True, hide_index=True)

    c_sum1, c_sum2 = st.columns(2)
    with c_sum1:
        daily_sum = filt.groupby("log_date", as_index=False)[["leftover_units", "disposal_units", "estimated_loss_cost"]].sum()
        fig_d = px.bar(daily_sum, x="log_date", y="estimated_loss_cost", labels={"log_date": "Date", "estimated_loss_cost": f"Loss ({CURRENCY_SYMBOL})"})
        apply_plotly_theme(fig_d, "Daily Waste Loss Cost")
        fig_d.update_layout(height=300)
        st.plotly_chart(fig_d, use_container_width=True)
    with c_sum2:
        rsn_sum = filt.groupby("disposal_reason", as_index=False)["estimated_loss_cost"].sum()
        fig_r = px.pie(rsn_sum, names="disposal_reason", values="estimated_loss_cost", hole=0.45)
        apply_plotly_theme(fig_r, "Waste Cost by Reason")
        fig_r.update_layout(height=300)
        st.plotly_chart(fig_r, use_container_width=True)
