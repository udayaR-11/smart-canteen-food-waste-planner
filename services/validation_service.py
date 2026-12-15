"""Data validation, Pydantic schema checking, inventory reconciliation, and audit corrections (FR-01, NFR-03)."""
from __future__ import annotations
import json
from datetime import date, datetime
from typing import Optional
import pandas as pd
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from config import REQUIRED_COLUMNS
from database.models import (
    CorrectionAudit,
    MenuItem,
    ServiceRecord,
    UploadRecord,
    ValidationIssue,
)
from services.censoring_service import apply_censoring_estimation


class ServiceRowSchema(BaseModel):
    service_date: date
    meal_slot: str = Field(min_length=1, max_length=32)
    item_id: str = Field(min_length=1, max_length=64)
    units_prepared: float = Field(ge=0)
    units_sold: float = Field(ge=0)
    leftover_units: float = Field(ge=0)
    price_band: str = Field(default="Standard", min_length=1, max_length=32)
    event_flag: int = Field(default=0, ge=0, le=1)
    day_type: str = Field(default="Weekday", min_length=1, max_length=32)
    disposal_units: float = Field(default=0.0, ge=0)
    disposal_reason: Optional[str] = None
    stockout_flag: int = Field(default=0, ge=0, le=1)
    unit_cost: Optional[float] = Field(default=None, ge=0)
    selling_price: Optional[float] = Field(default=None, ge=0)
    shelf_life: Optional[int] = Field(default=None, ge=1)
    salvage_value: Optional[float] = Field(default=0.0, ge=0)
    weather: Optional[str] = None
    event_type: Optional[str] = None

    @field_validator("meal_slot", "item_id", "price_band", "day_type")
    @classmethod
    def _strip_non_empty(cls, v: str) -> str:
        cleaned = str(v).strip()
        if not cleaned:
            raise ValueError("Field cannot be blank")
        return cleaned


def validate_dataframe(
    df: pd.DataFrame,
    known_item_ids: set[str] | None = None,
) -> tuple[pd.DataFrame, list[dict], dict]:
    """Validate uploaded/selected DataFrame without mutating original user values.

    Returns (annotated_df, issues_list, summary_stats).
    """
    if df is None or df.empty:
        return (
            pd.DataFrame(),
            [
                {
                    "row_index": None,
                    "issue_type": "EMPTY_DATASET",
                    "severity": "ERROR",
                    "field_name": "dataset",
                    "observed_value": "0 rows",
                    "message": "Dataset is empty (0 rows).",
                }
            ],
            {
                "total_rows": 0,
                "valid_rows": 0,
                "error_count": 1,
                "warning_count": 0,
                "missing_columns": REQUIRED_COLUMNS,
                "duplicate_count": 0,
                "reconciliation_mismatches": 0,
                "unknown_items": [],
                "censored_rows": 0,
            },
        )

    work = df.copy()
    issues: list[dict] = []

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in work.columns]
    if missing_cols:
        issues.append(
            {
                "row_index": None,
                "issue_type": "MISSING_COLUMNS",
                "severity": "ERROR",
                "field_name": ",".join(missing_cols),
                "observed_value": ",".join(list(work.columns)),
                "message": f"Missing required columns: {', '.join(missing_cols)}. Use the Column Mapper to align columns.",
            }
        )
        return (
            work,
            issues,
            {
                "total_rows": len(work),
                "valid_rows": 0,
                "error_count": 1,
                "warning_count": 0,
                "missing_columns": missing_cols,
                "duplicate_count": 0,
                "reconciliation_mismatches": 0,
                "unknown_items": [],
                "censored_rows": 0,
            },
        )

    # Check missing values on required fields
    for col in REQUIRED_COLUMNS:
        null_mask = work[col].isna() | (work[col].astype(str).str.strip() == "")
        for idx in work.index[null_mask]:
            issues.append(
                {
                    "row_index": int(idx),
                    "issue_type": "MISSING_VALUE",
                    "severity": "ERROR",
                    "field_name": col,
                    "observed_value": str(work.at[idx, col]),
                    "message": f"Row {idx}: missing required value in '{col}'.",
                }
            )

    # Parse dates cleanly into a helper column without destroying raw column
    parsed_dates = pd.to_datetime(work["service_date"], errors="coerce")
    bad_date_mask = parsed_dates.isna()
    for idx in work.index[bad_date_mask]:
        issues.append(
            {
                "row_index": int(idx),
                "issue_type": "INVALID_DATE",
                "severity": "ERROR",
                "field_name": "service_date",
                "observed_value": str(work.at[idx, "service_date"]),
                "message": f"Row {idx}: invalid service_date '{work.at[idx, 'service_date']}'.",
            }
        )

    # Check numeric types and negative quantities
    num_cols = ["units_prepared", "units_sold", "leftover_units"]
    if "disposal_units" in work.columns:
        num_cols.append("disposal_units")
    for col in num_cols:
        coerced = pd.to_numeric(work[col], errors="coerce")
        non_num_mask = coerced.isna() & work[col].notna()
        for idx in work.index[non_num_mask]:
            issues.append(
                {
                    "row_index": int(idx),
                    "issue_type": "INVALID_TYPE",
                    "severity": "ERROR",
                    "field_name": col,
                    "observed_value": str(work.at[idx, col]),
                    "message": f"Row {idx}: '{col}' must be numeric, found '{work.at[idx, col]}'.",
                }
            )
        neg_mask = coerced < 0
        for idx in work.index[neg_mask]:
            issues.append(
                {
                    "row_index": int(idx),
                    "issue_type": "NEGATIVE_QUANTITY",
                    "severity": "ERROR",
                    "field_name": col,
                    "observed_value": str(work.at[idx, col]),
                    "message": f"Row {idx}: negative quantity in '{col}' ({work.at[idx, col]}).",
                }
            )

    # Duplicate checks on (service_date, meal_slot, item_id)
    dup_key = (
        work["service_date"].astype(str).str.strip()
        + "|"
        + work["meal_slot"].astype(str).str.strip()
        + "|"
        + work["item_id"].astype(str).str.strip()
    )
    dup_mask = dup_key.duplicated(keep="first")
    dup_count = int(dup_mask.sum())
    for idx in work.index[dup_mask]:
        issues.append(
            {
                "row_index": int(idx),
                "issue_type": "DUPLICATE_RECORD",
                "severity": "WARNING",
                "field_name": "service_date,meal_slot,item_id",
                "observed_value": str(dup_key.at[idx]),
                "message": f"Row {idx}: duplicate service record ({dup_key.at[idx]}).",
            }
        )

    # Unknown item detection
    unknown_items = set()
    if known_item_ids is not None:
        item_series = work["item_id"].astype(str).str.strip()
        unk_mask = ~item_series.isin(known_item_ids)
        for idx in work.index[unk_mask]:
            item_val = str(item_series.at[idx])
            unknown_items.add(item_val)
            issues.append(
                {
                    "row_index": int(idx),
                    "issue_type": "UNKNOWN_ITEM",
                    "severity": "WARNING",
                    "field_name": "item_id",
                    "observed_value": item_val,
                    "message": f"Row {idx}: unknown item_id '{item_val}' not in Menu Catalog.",
                }
            )

    # Inventory reconciliation check: Prepared == Sold + Leftover + Documented Disposal
    prep = pd.to_numeric(work["units_prepared"], errors="coerce").fillna(0.0)
    sold = pd.to_numeric(work["units_sold"], errors="coerce").fillna(0.0)
    left = pd.to_numeric(work["leftover_units"], errors="coerce").fillna(0.0)
    disp = (
        pd.to_numeric(work["disposal_units"], errors="coerce").fillna(0.0)
        if "disposal_units" in work.columns
        else pd.Series(0.0, index=work.index)
    )
    recon_diff = (prep - (sold + left + disp)).round(2)
    recon_ok = recon_diff.abs() <= 0.01

    mismatch_count = int((~recon_ok).sum())
    for idx in work.index[~recon_ok]:
        issues.append(
            {
                "row_index": int(idx),
                "issue_type": "RECONCILIATION_MISMATCH",
                "severity": "WARNING",
                "field_name": "units_prepared",
                "observed_value": f"prep={prep.at[idx]}, sold+left+disp={sold.at[idx] + left.at[idx] + disp.at[idx]}",
                "message": (
                    f"Row {idx}: Prepared ({prep.at[idx]}) != Sold ({sold.at[idx]}) + "
                    f"Leftover ({left.at[idx]}) + Disposal ({disp.at[idx]}). Diff={recon_diff.at[idx]:+.1f}."
                ),
            }
        )

    work["reconciliation_ok"] = recon_ok.values
    work["reconciliation_diff"] = recon_diff.values
    work["_parsed_date"] = parsed_dates

    # Mark row-level errors
    error_indices = {i["row_index"] for i in issues if i["severity"] == "ERROR" and i["row_index"] is not None}
    work["_row_valid"] = ~work.index.isin(error_indices)

    # Apply censoring estimation safely (never modifies units_sold)
    valid_slice = work[work["_row_valid"]].copy()
    if not valid_slice.empty:
        valid_slice = apply_censoring_estimation(valid_slice)
        work.loc[valid_slice.index, "censored_flag"] = valid_slice["censored_flag"]
        work.loc[valid_slice.index, "stockout_flag"] = valid_slice["stockout_flag"]
        work.loc[valid_slice.index, "estimated_demand"] = valid_slice["estimated_demand"]
        work.loc[valid_slice.index, "censoring_method"] = valid_slice["censoring_method"]
    else:
        work["censored_flag"] = 0
        work["estimated_demand"] = pd.to_numeric(work["units_sold"], errors="coerce")
        work["censoring_method"] = "Not evaluated (invalid rows)"

    error_count = sum(1 for i in issues if i["severity"] == "ERROR")
    warning_count = sum(1 for i in issues if i["severity"] == "WARNING")

    summary = {
        "total_rows": len(work),
        "valid_rows": int(work["_row_valid"].sum()),
        "error_count": error_count,
        "warning_count": warning_count,
        "missing_columns": [],
        "duplicate_count": dup_count,
        "reconciliation_mismatches": mismatch_count,
        "unknown_items": sorted(unknown_items),
        "censored_rows": int(work.get("censored_flag", pd.Series(0)).fillna(0).sum()),
    }
    return work, issues, summary


def persist_validated_dataset(
    db: Session,
    dataset_name: str,
    validated_df: pd.DataFrame,
    issues: list[dict],
    source_type: str = "builtin",
    source_url: str = "",
    license_info: str = "",
    is_synthetic: bool = True,
    file_path: str = "",
    column_mapping: dict | None = None,
) -> UploadRecord:
    """Save upload metadata, validation issues, and valid service records into SQLite."""
    valid_df = validated_df[validated_df.get("_row_valid", True) == True].copy() if not validated_df.empty else validated_df

    upload = UploadRecord(
        dataset_name=dataset_name,
        source_type=source_type,
        source_url=source_url,
        license_info=license_info,
        is_synthetic=is_synthetic,
        file_path=file_path,
        row_count=int(len(validated_df)),
        valid_row_count=int(len(valid_df)),
        issue_count=int(len(issues)),
        column_mapping_json=json.dumps(column_mapping or {}),
    )
    db.add(upload)
    db.flush()

    for iss in issues[:500]:
        db.add(
            ValidationIssue(
                upload_id=upload.id,
                dataset_name=dataset_name,
                row_index=iss.get("row_index"),
                issue_type=iss.get("issue_type", "CHECK"),
                severity=iss.get("severity", "WARNING"),
                field_name=iss.get("field_name"),
                observed_value=str(iss.get("observed_value", ""))[:250],
                message=str(iss.get("message", "")),
            )
        )

    # Replace existing service records for this dataset_name cleanly to keep dataset state deterministic
    db.query(ServiceRecord).filter(ServiceRecord.dataset_name == dataset_name).delete()

    if not valid_df.empty:
        # Deduplicate keeping first occurrence to satisfy unique constraint while keeping warning log
        valid_df = valid_df.drop_duplicates(subset=["service_date", "meal_slot", "item_id"], keep="first")

        for _, r in valid_df.iterrows():
            s_date = pd.to_datetime(r["service_date"]).date()
            raw_dict = {
                k: (str(v) if not isinstance(v, (int, float, bool)) else v)
                for k, v in r.to_dict().items()
                if not str(k).startswith("_")
            }
            db.add(
                ServiceRecord(
                    upload_id=upload.id,
                    dataset_name=dataset_name,
                    service_date=s_date,
                    meal_slot=str(r["meal_slot"]).strip(),
                    item_id=str(r["item_id"]).strip(),
                    units_prepared=float(r["units_prepared"]),
                    units_sold=float(r["units_sold"]),
                    leftover_units=float(r["leftover_units"]),
                    disposal_units=float(r.get("disposal_units", 0.0) or 0.0),
                    disposal_reason=str(r.get("disposal_reason")) if pd.notna(r.get("disposal_reason")) else None,
                    price_band=str(r.get("price_band", "Standard")).strip(),
                    event_flag=int(float(r.get("event_flag", 0) or 0)),
                    event_type=str(r.get("event_type")) if pd.notna(r.get("event_type")) else None,
                    day_type=str(r.get("day_type", "Weekday")).strip(),
                    stockout_flag=int(float(r.get("stockout_flag", 0) or 0)),
                    censored_flag=int(float(r.get("censored_flag", 0) or 0)),
                    estimated_demand=float(r["estimated_demand"]) if pd.notna(r.get("estimated_demand")) else float(r["units_sold"]),
                    censoring_method=str(r.get("censoring_method", "")),
                    unit_cost=float(r["unit_cost"]) if pd.notna(r.get("unit_cost")) else None,
                    selling_price=float(r["selling_price"]) if pd.notna(r.get("selling_price")) else None,
                    shelf_life=int(float(r["shelf_life"])) if pd.notna(r.get("shelf_life")) else None,
                    salvage_value=float(r["salvage_value"]) if pd.notna(r.get("salvage_value")) else 0.0,
                    weather=str(r.get("weather")) if pd.notna(r.get("weather")) else None,
                    reconciliation_ok=bool(r.get("reconciliation_ok", True)),
                    reconciliation_diff=float(r.get("reconciliation_diff", 0.0) or 0.0),
                    is_synthetic=bool(is_synthetic),
                    raw_json=json.dumps(raw_dict),
                )
            )

    db.flush()
    return upload


def apply_manual_correction(
    db: Session,
    record_id: int,
    field_name: str,
    new_value: str,
    reason: str,
    corrected_by: str = "Canteen Manager",
) -> ServiceRecord:
    """Explicitly update a service record field and log the change in corrections audit table."""
    rec = db.query(ServiceRecord).filter(ServiceRecord.id == record_id).first()
    if not rec:
        raise ValueError(f"ServiceRecord id={record_id} not found.")
    if not reason or not reason.strip():
        raise ValueError("Correction reason is required for audit trail.")

    old_val = getattr(rec, field_name, None)
    if field_name in ("units_prepared", "units_sold", "leftover_units", "disposal_units"):
        val = float(new_value)
        if val < 0:
            raise ValueError("Quantity cannot be negative.")
        setattr(rec, field_name, val)
        rec.reconciliation_diff = round(
            rec.units_prepared - (rec.units_sold + rec.leftover_units + rec.disposal_units), 2
        )
        rec.reconciliation_ok = abs(rec.reconciliation_diff) <= 0.01
    elif field_name == "is_closure_day":
        setattr(rec, field_name, str(new_value).lower() in ("true", "1", "yes"))
    else:
        setattr(rec, field_name, new_value)

    db.add(
        CorrectionAudit(
            dataset_name=rec.dataset_name,
            service_record_id=rec.id,
            service_date=rec.service_date,
            item_id=rec.item_id,
            meal_slot=rec.meal_slot,
            field_changed=field_name,
            old_value=str(old_val),
            new_value=str(new_value),
            reason=reason.strip(),
            corrected_by=corrected_by.strip() or "Canteen Manager",
        )
    )
    db.flush()
    return rec


def get_known_item_ids(db: Session) -> set[str]:
    """Return active item_ids from MenuItem table."""
    return {r[0] for r in db.query(MenuItem.item_id).all()}
