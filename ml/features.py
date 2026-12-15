"""Leak-free chronological feature engineering for canteen demand forecasting."""
from __future__ import annotations
import numpy as np
import pandas as pd

CATEGORICAL_FEATURES = ["item_id", "meal_slot", "day_type", "price_band", "event_type", "weather"]
NUMERIC_FEATURES = [
    "day_of_week",
    "month",
    "is_weekend",
    "event_flag",
    "lag_1",
    "lag_7",
    "rolling_mean_7",
    "rolling_mean_14",
    "matching_weekday_4_mean",
]
ALL_MODEL_FEATURES = CATEGORICAL_FEATURES + NUMERIC_FEATURES


def build_chronological_features(df: pd.DataFrame, target_col: str = "estimated_demand") -> pd.DataFrame:
    """Create strictly causal lag & rolling demand features per (item_id, meal_slot).

    All lag/rolling values use .shift(1) so target values from the service being predicted
    are never leaked into features.
    """
    work = df.copy()
    work["service_date"] = pd.to_datetime(work["service_date"])
    work = work.sort_values(["item_id", "meal_slot", "service_date"]).reset_index(drop=True)

    if target_col not in work.columns:
        work[target_col] = pd.to_numeric(work["units_sold"], errors="coerce").fillna(0.0)
    else:
        work[target_col] = pd.to_numeric(work[target_col], errors="coerce").fillna(
            pd.to_numeric(work["units_sold"], errors="coerce").fillna(0.0)
        )

    work["day_of_week"] = work["service_date"].dt.dayofweek
    work["month"] = work["service_date"].dt.month
    work["is_weekend"] = (work["day_of_week"] >= 5).astype(int)
    work["event_flag"] = pd.to_numeric(work.get("event_flag", 0), errors="coerce").fillna(0).astype(int)

    for col, default in (("event_type", "None"), ("weather", "Clear"), ("price_band", "Standard"), ("day_type", "Weekday")):
        if col not in work.columns:
            work[col] = default
        work[col] = work[col].fillna(default).astype(str).replace({"": default, "nan": default})

    grp = work.groupby(["item_id", "meal_slot"], sort=False)[target_col]
    work["lag_1"] = grp.shift(1)
    work["lag_7"] = grp.shift(7)
    work["rolling_mean_7"] = grp.transform(lambda s: s.shift(1).rolling(7, min_periods=1).mean())
    work["rolling_mean_14"] = grp.transform(lambda s: s.shift(1).rolling(14, min_periods=1).mean())

    # Last 4 matching weekday/service observations (strictly causal)
    grp_wd = work.groupby(["item_id", "meal_slot", "day_of_week"], sort=False)[target_col]
    work["matching_weekday_4_mean"] = grp_wd.transform(lambda s: s.shift(1).rolling(4, min_periods=1).mean())

    # Recent service average fallback for initial cold-start rows
    item_expanding = grp.transform(lambda s: s.shift(1).expanding(min_periods=1).mean())
    global_mean = float(work[target_col].iloc[: max(1, len(work) // 4)].mean()) if len(work) > 0 else 50.0

    for col in ("lag_1", "lag_7", "rolling_mean_7", "rolling_mean_14", "matching_weekday_4_mean"):
        work[col] = work[col].fillna(work["rolling_mean_7"]).fillna(item_expanding).fillna(global_mean)

    return work
