"""Baseline demand forecasting rules (rolling average + last-4 matching weekday/service + fallback)."""
from __future__ import annotations
import numpy as np
import pandas as pd


def predict_baseline_series(df_features: pd.DataFrame) -> pd.Series:
    """Compute causal baseline forecast per row:
    60% weight on last-4 matching weekday/slot average (when available) + 40% rolling 7-day average,
    falling back to rolling 14-day / recent service average.
    """
    m_wd = pd.to_numeric(df_features["matching_weekday_4_mean"], errors="coerce")
    r7 = pd.to_numeric(df_features["rolling_mean_7"], errors="coerce")
    r14 = pd.to_numeric(df_features["rolling_mean_14"], errors="coerce")
    lag1 = pd.to_numeric(df_features["lag_1"], errors="coerce")

    pred = np.where(
        m_wd.notna() & r7.notna(),
        0.60 * m_wd + 0.40 * r7,
        np.where(r7.notna(), r7, np.where(r14.notna(), r14, lag1)),
    )
    return pd.Series(np.maximum(0.0, pred), index=df_features.index, name="baseline_pred")
