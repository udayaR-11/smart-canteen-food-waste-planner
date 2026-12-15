"""Censored demand detection and approximation service (AT-01, FR-03)."""
from __future__ import annotations
import numpy as np
import pandas as pd


def detect_stockout_censoring(row: dict | pd.Series) -> tuple[int, str]:
    """Detect whether observed sales are likely right-censored by early stock-out.

    Rule: If leftover_units == 0 and units_sold >= units_prepared (> 0),
    flag possible censoring unless documented disposal explains the gap.
    Never modifies original units_sold.
    """
    prepared = float(row.get("units_prepared", 0) or 0)
    sold = float(row.get("units_sold", 0) or 0)
    leftover = float(row.get("leftover_units", 0) or 0)
    disposal = float(row.get("disposal_units", 0) or 0)
    explicit_stockout = int(row.get("stockout_flag", 0) or 0)

    if prepared <= 0:
        return 0, "No preparation recorded (zero prepared)."

    if leftover == 0 and sold >= prepared and disposal == 0:
        return 1, "Detected early sell-out (leftover=0, sold>=prepared, no disposal explanation)."

    if explicit_stockout == 1 and leftover == 0:
        return 1, "Marked stockout_flag=1 with zero leftover."

    return 0, "Uncensored service (leftover > 0 or documented disposal)."


def apply_censoring_estimation(df: pd.DataFrame) -> pd.DataFrame:
    """Flag censored rows and approximate unconstrained demand without mutating units_sold.

    Comparable historical uncensored observations for the same (item_id, meal_slot, day_type)
    and (item_id, meal_slot) are used to estimate true demand >= units_sold.
    """
    out = df.copy()
    if out.empty:
        return out

    for col in ("units_prepared", "units_sold", "leftover_units"):
        out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0.0)
    if "disposal_units" not in out.columns:
        out["disposal_units"] = 0.0
    else:
        out["disposal_units"] = pd.to_numeric(out["disposal_units"], errors="coerce").fillna(0.0)
    if "stockout_flag" not in out.columns:
        out["stockout_flag"] = 0
    else:
        out["stockout_flag"] = pd.to_numeric(out["stockout_flag"], errors="coerce").fillna(0).astype(int)

    censored_flags = []
    reasons = []
    for _, r in out.iterrows():
        c_flag, reason = detect_stockout_censoring(r)
        censored_flags.append(c_flag)
        reasons.append(reason)

    out["censored_flag"] = censored_flags
    out["stockout_flag"] = np.maximum(out["stockout_flag"], out["censored_flag"])

    uncensored = out[out["censored_flag"] == 0]

    # Precompute comparable uncensored statistics (mean, p80, std)
    grp_full = (
        uncensored.groupby(["item_id", "meal_slot", "day_type"])["units_sold"]
        .agg(p80=lambda s: float(np.quantile(s, 0.80)), mean="mean", std="std", count="count")
        .to_dict("index")
        if not uncensored.empty
        else {}
    )
    grp_slot = (
        uncensored.groupby(["item_id", "meal_slot"])["units_sold"]
        .agg(p80=lambda s: float(np.quantile(s, 0.80)), mean="mean", std="std", count="count")
        .to_dict("index")
        if not uncensored.empty
        else {}
    )
    grp_item = (
        uncensored.groupby(["item_id"])["units_sold"]
        .agg(p80=lambda s: float(np.quantile(s, 0.80)), mean="mean", std="std", count="count")
        .to_dict("index")
        if not uncensored.empty
        else {}
    )

    est_demands = []
    est_methods = []
    est_stds = []

    for idx, r in out.iterrows():
        sold = float(r["units_sold"])
        c_flag = int(r["censored_flag"])
        if c_flag == 0:
            est_demands.append(sold)
            est_methods.append("Observed uncensored sales (exact)")
            est_stds.append(0.0)
            continue

        key_full = (r["item_id"], r["meal_slot"], r.get("day_type", "Weekday"))
        key_slot = (r["item_id"], r["meal_slot"])
        key_item = r["item_id"]

        ref = grp_full.get(key_full)
        scope = "item+slot+day_type"
        if not ref or ref["count"] < 3:
            ref = grp_slot.get(key_slot)
            scope = "item+slot"
        if not ref or ref["count"] < 2:
            ref = grp_item.get(key_item)
            scope = "item-level"

        if ref and np.isfinite(ref["p80"]):
            # Approximation: comparable uncensored P80 or +12% uplift above sold, whichever is larger
            candidate = max(sold * 1.12, ref["p80"])
            sigma = float(ref["std"]) if pd.notna(ref["std"]) and ref["std"] > 0 else max(3.0, sold * 0.10)
            est_val = round(max(sold, candidate), 1)
            est_demands.append(est_val)
            est_stds.append(round(sigma, 2))
            est_methods.append(
                f"Approx. (Censored): max(1.12x sold, P80 of {int(ref['count'])} uncensored {scope} services)"
            )
        else:
            est_val = round(sold * 1.15, 1)
            est_demands.append(max(sold, est_val))
            est_stds.append(round(max(4.0, sold * 0.12), 2))
            est_methods.append("Approx. (Censored): fallback +15% uplift (no uncensored peers)")

    out["estimated_demand"] = est_demands
    out["censoring_uncertainty"] = est_stds
    out["censoring_method"] = est_methods
    return out
