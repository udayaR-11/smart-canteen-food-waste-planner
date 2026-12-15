"""Page 3: Menu Management."""
from __future__ import annotations
import pandas as pd
import streamlit as st
from config import CURRENCY_SYMBOL, PALETTE
from database.db import get_session
from database.models import MenuItem
from services.decision_service import compute_cost_parameters
from ui.styles import render_page_header


def render(ctx: dict) -> None:
    render_page_header(
        "Menu & Cost Matrix Management",
        "Configure campus menu items, unit costs, selling prices, shortage penalties, disposal costs, and shelf-life limits.",
        badge="SQLite Catalog",
    )

    with get_session() as db:
        items = db.query(MenuItem).order_by(MenuItem.meal_slot, MenuItem.item_name).all()
        rows = []
        for m in items:
            cp = compute_cost_parameters(m.unit_cost, m.selling_price, m.shortage_penalty, m.disposal_cost, m.salvage_value)
            rows.append(
                {
                    "Item ID": m.item_id,
                    "Name": m.item_name,
                    "Slot": m.meal_slot,
                    "Band": m.price_band,
                    f"Unit Cost ({CURRENCY_SYMBOL})": m.unit_cost,
                    f"Price ({CURRENCY_SYMBOL})": m.selling_price,
                    f"Shortage Penalty ({CURRENCY_SYMBOL})": m.shortage_penalty,
                    f"Disposal ({CURRENCY_SYMBOL})": m.disposal_cost,
                    "Critical Ratio": f"{cp['critical_ratio']:.1%}",
                    "Shelf Life (h)": m.shelf_life_hours,
                    "Max Batch": m.max_batch_size,
                    "Active": m.is_active,
                }
            )

    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown("#### Edit Existing Menu Item")
        with get_session() as db:
            all_items = db.query(MenuItem).order_by(MenuItem.item_id).all()
            item_ids = [m.item_id for m in all_items]
        if item_ids:
            sel_id = st.selectbox("Select Menu Item to Update", item_ids)
            with get_session() as db:
                cur = db.query(MenuItem).filter(MenuItem.item_id == sel_id).first()
                cur_vals = {
                    "item_name": cur.item_name,
                    "meal_slot": cur.meal_slot,
                    "unit_cost": cur.unit_cost,
                    "selling_price": cur.selling_price,
                    "shortage_penalty": cur.shortage_penalty,
                    "disposal_cost": cur.disposal_cost,
                    "salvage_value": cur.salvage_value,
                    "shelf_life_hours": cur.shelf_life_hours,
                    "max_batch_size": cur.max_batch_size,
                    "is_active": cur.is_active,
                }
            with st.form("edit_menu_form"):
                u_cost = st.number_input("Unit Cost", min_value=0.0, value=float(cur_vals["unit_cost"]), step=1.0)
                s_price = st.number_input("Selling Price", min_value=0.0, value=float(cur_vals["selling_price"]), step=1.0)
                s_pen = st.number_input("Shortage Penalty", min_value=0.0, value=float(cur_vals["shortage_penalty"]), step=1.0)
                d_cost = st.number_input("Disposal Cost", min_value=0.0, value=float(cur_vals["disposal_cost"]), step=0.5)
                salv = st.number_input("Explicit Salvage Value (0 if none)", min_value=0.0, value=float(cur_vals["salvage_value"]), step=0.5)
                shelf = st.number_input("Shelf Life (hours)", min_value=1, max_value=72, value=int(cur_vals["shelf_life_hours"]))
                batch = st.number_input("Max Batch Size", min_value=10, max_value=2000, value=int(cur_vals["max_batch_size"]))
                active = st.checkbox("Active on Menu", value=bool(cur_vals["is_active"]))
                if st.form_submit_button("Save Menu Changes"):
                    with get_session() as db:
                        target = db.query(MenuItem).filter(MenuItem.item_id == sel_id).first()
                        target.unit_cost = u_cost
                        target.selling_price = s_price
                        target.shortage_penalty = s_pen
                        target.disposal_cost = d_cost
                        target.salvage_value = salv
                        target.shelf_life_hours = int(shelf)
                        target.max_batch_size = int(batch)
                        target.is_active = bool(active)
                    st.success(f"Updated {sel_id} in SQLite.")
                    st.rerun()

    with c2:
        st.markdown("#### Add New Menu Item")
        with st.form("add_menu_form"):
            new_id = st.text_input("Item ID (e.g., ITEM_POHA)").strip().upper()
            new_name = st.text_input("Item Name (e.g., Kanda Poha)").strip()
            new_cat = st.selectbox("Category", ["South Indian", "Main Course", "Snacks", "Comfort Bowl", "Beverages"])
            new_slot = st.selectbox("Meal Slot", ["Breakfast", "Lunch", "Snacks", "Dinner"])
            new_band = st.selectbox("Price Band", ["Budget", "Standard", "Premium"])
            nc1, nc2 = st.columns(2)
            new_uc = nc1.number_input("Unit Cost", min_value=1.0, value=15.0)
            new_sp = nc2.number_input("Selling Price", min_value=1.0, value=35.0)
            nc3, nc4 = st.columns(2)
            new_pen = nc3.number_input("Shortage Penalty", min_value=0.0, value=12.0)
            new_disp = nc4.number_input("Disposal Cost", min_value=0.0, value=3.0)
            nc5, nc6 = st.columns(2)
            new_shelf = nc5.number_input("Shelf Life (hrs)", min_value=1, value=4)
            new_batch = nc6.number_input("Max Batch", min_value=10, value=200)
            if st.form_submit_button("Add Menu Item"):
                if not new_id or not new_name:
                    st.error("Item ID and Item Name are required.")
                else:
                    try:
                        with get_session() as db:
                            db.add(
                                MenuItem(
                                    item_id=new_id,
                                    item_name=new_name,
                                    category=new_cat,
                                    meal_slot=new_slot,
                                    price_band=new_band,
                                    unit_cost=new_uc,
                                    selling_price=new_sp,
                                    shortage_penalty=new_pen,
                                    disposal_cost=new_disp,
                                    salvage_value=0.0,
                                    shelf_life_hours=int(new_shelf),
                                    max_batch_size=int(new_batch),
                                    is_perishable=True,
                                )
                            )
                        st.success(f"Added {new_id} ({new_name}) to Menu Catalog.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not add item: {exc}")
