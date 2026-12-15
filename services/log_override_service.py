"""Daily Food Waste Log, Manager Override, Campus Events, and Surprise Day persistence services."""
from __future__ import annotations
from datetime import date, datetime
import pandas as pd
from sqlalchemy.orm import Session

from database.models import (
    CampusEvent,
    MenuItem,
    OverrideRecord,
    RecommendationRecord,
    ScenarioRecord,
    SurpriseDayRecord,
    WasteLogEntry,
)


def add_waste_log_entry(
    db: Session,
    log_date: date,
    meal_slot: str,
    item_id: str,
    units_prepared: float,
    units_sold: float,
    leftover_units: float,
    disposal_units: float,
    disposal_reason: str,
    unit_cost: float,
    corrective_note: str = "",
    recorded_by: str = "Kitchen Supervisor",
    reviewed_by: str = "",
) -> WasteLogEntry:
    """Validate and store a daily food waste observation in SQLite."""
    if min(units_prepared, units_sold, leftover_units, disposal_units, unit_cost) < 0:
        raise ValueError("Quantities and unit cost must be non-negative.")

    loss_qty = max(leftover_units, disposal_units)
    loss_cost = round(loss_qty * unit_cost, 2)
    entry = WasteLogEntry(
        log_date=log_date,
        meal_slot=meal_slot,
        item_id=item_id,
        units_prepared=float(units_prepared),
        units_sold=float(units_sold),
        leftover_units=float(leftover_units),
        disposal_units=float(disposal_units),
        disposal_reason=disposal_reason or "Overproduction",
        unit_cost=float(unit_cost),
        estimated_loss_cost=loss_cost,
        corrective_note=corrective_note.strip(),
        recorded_by=recorded_by.strip() or "Kitchen Supervisor",
        reviewed_by=reviewed_by.strip() or None,
    )
    db.add(entry)
    db.flush()
    return entry


def get_waste_logs_df(db: Session) -> pd.DataFrame:
    rows = db.query(WasteLogEntry).order_by(WasteLogEntry.log_date.desc(), WasteLogEntry.id.desc()).all()
    if not rows:
        return pd.DataFrame(
            columns=[
                "id",
                "log_date",
                "meal_slot",
                "item_id",
                "units_prepared",
                "units_sold",
                "leftover_units",
                "disposal_units",
                "disposal_reason",
                "unit_cost",
                "estimated_loss_cost",
                "corrective_note",
                "recorded_by",
                "reviewed_by",
            ]
        )
    return pd.DataFrame(
        [
            {
                "id": r.id,
                "log_date": r.log_date,
                "meal_slot": r.meal_slot,
                "item_id": r.item_id,
                "units_prepared": r.units_prepared,
                "units_sold": r.units_sold,
                "leftover_units": r.leftover_units,
                "disposal_units": r.disposal_units,
                "disposal_reason": r.disposal_reason,
                "unit_cost": r.unit_cost,
                "estimated_loss_cost": r.estimated_loss_cost,
                "corrective_note": r.corrective_note,
                "recorded_by": r.recorded_by,
                "reviewed_by": r.reviewed_by,
            }
            for r in rows
        ]
    )


def save_manager_override(
    db: Session,
    target_date: date,
    meal_slot: str,
    item_id: str,
    original_recommended_qty: int,
    manager_selected_qty: int,
    override_reason: str,
    staff_initials: str,
    staff_role: str = "Canteen Manager",
    recommendation_id: int | None = None,
) -> OverrideRecord:
    """Persist a manager quantity override with full delta and audit fields."""
    if manager_selected_qty < 0:
        raise ValueError("Manager selected quantity cannot be negative.")
    if not override_reason or not override_reason.strip():
        raise ValueError("Override reason is mandatory.")
    if not staff_initials or not staff_initials.strip():
        raise ValueError("Staff initials are required.")

    rec = OverrideRecord(
        recommendation_id=recommendation_id,
        target_date=target_date,
        meal_slot=meal_slot,
        item_id=item_id,
        original_recommended_qty=int(original_recommended_qty),
        manager_selected_qty=int(manager_selected_qty),
        delta_qty=int(manager_selected_qty) - int(original_recommended_qty),
        override_reason=override_reason.strip(),
        staff_initials=staff_initials.strip().upper(),
        staff_role=staff_role.strip() or "Canteen Manager",
    )
    db.add(rec)
    db.flush()
    return rec


def get_overrides_df(db: Session) -> pd.DataFrame:
    rows = db.query(OverrideRecord).order_by(OverrideRecord.overridden_at.desc()).all()
    if not rows:
        return pd.DataFrame(
            columns=[
                "id",
                "target_date",
                "meal_slot",
                "item_id",
                "original_recommended_qty",
                "manager_selected_qty",
                "delta_qty",
                "override_reason",
                "staff_initials",
                "staff_role",
                "overridden_at",
            ]
        )
    return pd.DataFrame(
        [
            {
                "id": r.id,
                "target_date": r.target_date,
                "meal_slot": r.meal_slot,
                "item_id": r.item_id,
                "original_recommended_qty": r.original_recommended_qty,
                "manager_selected_qty": r.manager_selected_qty,
                "delta_qty": r.delta_qty,
                "override_reason": r.override_reason,
                "staff_initials": r.staff_initials,
                "staff_role": r.staff_role,
                "overridden_at": r.overridden_at,
            }
            for r in rows
        ]
    )


def get_menu_lookup(db: Session) -> dict[str, dict]:
    items = db.query(MenuItem).filter(MenuItem.is_active == True).all()
    return {
        m.item_id: {
            "id": m.id,
            "item_id": m.item_id,
            "item_name": m.item_name,
            "category": m.category,
            "meal_slot": m.meal_slot,
            "price_band": m.price_band,
            "unit_cost": m.unit_cost,
            "selling_price": m.selling_price,
            "shortage_penalty": m.shortage_penalty,
            "disposal_cost": m.disposal_cost,
            "salvage_value": m.salvage_value,
            "shelf_life_hours": m.shelf_life_hours,
            "max_batch_size": m.max_batch_size,
            "is_perishable": m.is_perishable,
        }
        for m in items
    }


def save_scenario(db: Session, data: dict) -> ScenarioRecord:
    rec = ScenarioRecord(**data)
    db.add(rec)
    db.flush()
    return rec


def add_surprise_day(
    db: Session,
    surprise_date: date,
    meal_slot: str,
    item_id: str,
    expected_demand: float,
    actual_observed_demand: float,
    root_cause: str,
    lesson_learned: str,
    documented_by: str = "Project Team",
) -> SurpriseDayRecord:
    rec = SurpriseDayRecord(
        surprise_date=surprise_date,
        meal_slot=meal_slot,
        item_id=item_id,
        expected_demand=float(expected_demand),
        actual_observed_demand=float(actual_observed_demand),
        root_cause=root_cause.strip(),
        lesson_learned=lesson_learned.strip(),
        documented_by=documented_by.strip() or "Project Team",
    )
    db.add(rec)
    db.flush()
    return rec
