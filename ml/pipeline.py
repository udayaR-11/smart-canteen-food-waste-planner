"""Chronological ML training, evaluation, honest baseline comparison, and Joblib persistence (FR-02)."""
from __future__ import annotations
import json
from datetime import date, datetime
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from config import MODELS_DIR
from ml.baselines import predict_baseline_series
from ml.features import (
    ALL_MODEL_FEATURES,
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    build_chronological_features,
)


def _make_preprocessor(dense: bool = False) -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=not dense),
                CATEGORICAL_FEATURES,
            ),
            ("num", StandardScaler(), NUMERIC_FEATURES),
        ],
        remainder="drop",
    )


def _compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.maximum(0.0, np.asarray(y_pred, dtype=float))
    return {
        "mae": round(float(mean_absolute_error(y_true, y_pred)), 3),
        "rmse": round(float(root_mean_squared_error(y_true, y_pred)), 3),
    }


def _segmented_errors(df: pd.DataFrame, target_col: str, pred_col: str) -> dict:
    """Compute MAE/RMSE breakdowns by item, meal_slot, day_type, and event_flag."""
    out = {}
    for seg in ("item_id", "meal_slot", "day_type", "event_flag"):
        rows = []
        for val, grp in df.groupby(seg):
            m = _compute_metrics(grp[target_col].values, grp[pred_col].values)
            rows.append(
                {
                    seg: str(val),
                    "count": int(len(grp)),
                    "mae": m["mae"],
                    "rmse": m["rmse"],
                    "mean_actual": round(float(grp[target_col].mean()), 2),
                    "mean_pred": round(float(grp[pred_col].mean()), 2),
                }
            )
        out[seg] = rows
    return out


def train_and_evaluate_pipeline(
    df: pd.DataFrame,
    dataset_name: str,
    dataset_version: str = "v1.0",
    target_col: str = "estimated_demand",
) -> dict:
    """Train Baseline + Ridge + RandomForest + HistGradientBoosting using chronological 70/15/15 split.

    Honesty rule: If no candidate ML model beats the rolling/weekday baseline on validation RMSE/MAE,
    we transparently report that and select the baseline for inference!
    """
    if df is None or len(df) < 30:
        raise ValueError(
            f"Insufficient training data: found {0 if df is None else len(df)} rows, need at least 30 chronological service records."
        )

    feat_df = build_chronological_features(df, target_col=target_col)
    feat_df = feat_df.sort_values("service_date").reset_index(drop=True)
    feat_df["baseline_pred"] = predict_baseline_series(feat_df)

    # Chronological date-based splits (70% train, 15% validation, 15% test) without leakage
    unique_dates = np.sort(feat_df["service_date"].unique())
    if len(unique_dates) < 10:
        raise ValueError("Dataset must span at least 10 distinct service dates for chronological Train/Val/Test splitting.")

    n_dates = len(unique_dates)
    train_end_idx = max(4, int(n_dates * 0.70))
    val_end_idx = max(train_end_idx + 2, int(n_dates * 0.85))
    if val_end_idx >= n_dates:
        val_end_idx = n_dates - 1
        train_end_idx = max(3, val_end_idx - 2)

    train_cutoff = unique_dates[train_end_idx - 1]
    val_cutoff = unique_dates[val_end_idx - 1]

    train_df = feat_df[feat_df["service_date"] <= train_cutoff].copy()
    val_df = feat_df[(feat_df["service_date"] > train_cutoff) & (feat_df["service_date"] <= val_cutoff)].copy()
    test_df = feat_df[feat_df["service_date"] > val_cutoff].copy()

    if train_df.empty or val_df.empty or test_df.empty:
        raise ValueError("Chronological split produced an empty partition; add more service dates.")

    X_train, y_train = train_df[ALL_MODEL_FEATURES], train_df[target_col].values
    X_val, y_val = val_df[ALL_MODEL_FEATURES], val_df[target_col].values
    X_test, y_test = test_df[ALL_MODEL_FEATURES], test_df[target_col].values

    candidates = {
        "Ridge Regression": (
            Pipeline([("prep", _make_preprocessor(dense=False)), ("model", Ridge(alpha=2.0, random_state=42))]),
            {"alpha": 2.0},
        ),
        "Random Forest": (
            Pipeline(
                [
                    ("prep", _make_preprocessor(dense=True)),
                    ("model", RandomForestRegressor(n_estimators=120, max_depth=10, min_samples_leaf=2, random_state=42, n_jobs=1)),
                ]
            ),
            {"n_estimators": 120, "max_depth": 10, "min_samples_leaf": 2},
        ),
        "HistGradientBoosting": (
            Pipeline(
                [
                    ("prep", _make_preprocessor(dense=True)),
                    ("model", HistGradientBoostingRegressor(max_iter=150, max_depth=6, learning_rate=0.06, random_state=42)),
                ]
            ),
            {"max_iter": 150, "max_depth": 6, "learning_rate": 0.06},
        ),
    }

    baseline_val_m = _compute_metrics(y_val, val_df["baseline_pred"].values)
    baseline_test_m = _compute_metrics(y_test, test_df["baseline_pred"].values)

    leaderboard = [
        {
            "Model": "Rolling + Matching Weekday Baseline",
            "Val MAE": baseline_val_m["mae"],
            "Val RMSE": baseline_val_m["rmse"],
            "Test MAE": baseline_test_m["mae"],
            "Test RMSE": baseline_test_m["rmse"],
            "Is Baseline": True,
        }
    ]

    trained_models = {}
    val_predictions = {"Rolling + Matching Weekday Baseline": val_df["baseline_pred"].values}
    test_predictions = {"Rolling + Matching Weekday Baseline": test_df["baseline_pred"].values}

    for name, (pipe, params) in candidates.items():
        pipe.fit(X_train, y_train)
        v_pred = np.maximum(0.0, pipe.predict(X_val))
        t_pred = np.maximum(0.0, pipe.predict(X_test))
        v_m = _compute_metrics(y_val, v_pred)
        t_m = _compute_metrics(y_test, t_pred)
        trained_models[name] = (pipe, params, v_m, t_m)
        val_predictions[name] = v_pred
        test_predictions[name] = t_pred
        leaderboard.append(
            {
                "Model": name,
                "Val MAE": v_m["mae"],
                "Val RMSE": v_m["rmse"],
                "Test MAE": t_m["mae"],
                "Test RMSE": t_m["rmse"],
                "Is Baseline": False,
            }
        )

    # Select best candidate by Validation MAE (tie-break by Validation RMSE)
    best_ml_name = min(
        trained_models.keys(),
        key=lambda k: (trained_models[k][2]["mae"], trained_models[k][2]["rmse"]),
    )
    best_ml_pipe, best_ml_params, best_ml_val_m, best_ml_test_m = trained_models[best_ml_name]

    ml_outperformed = (best_ml_val_m["mae"] < baseline_val_m["mae"]) or (
        best_ml_val_m["mae"] == baseline_val_m["mae"] and best_ml_val_m["rmse"] < baseline_val_m["rmse"]
    )

    if ml_outperformed:
        selected_model_name = best_ml_name
        selected_val_pred = val_predictions[best_ml_name]
        selected_test_pred = test_predictions[best_ml_name]
        selected_val_m = best_ml_val_m
        selected_test_m = best_ml_test_m
        selected_params = best_ml_params
        selected_pipe = best_ml_pipe
    else:
        selected_model_name = "Rolling + Matching Weekday Baseline"
        selected_val_pred = val_predictions["Rolling + Matching Weekday Baseline"]
        selected_test_pred = test_predictions["Rolling + Matching Weekday Baseline"]
        selected_val_m = baseline_val_m
        selected_test_m = baseline_test_m
        selected_params = {"weights": "0.60 * matching_weekday_4 + 0.40 * rolling_7"}
        selected_pipe = None

    # Compute validation residuals for empirical P10-P90 & Newsvendor quantiles
    val_df = val_df.copy()
    val_df["selected_pred"] = selected_val_pred
    val_df["residual"] = val_df[target_col].values - selected_val_pred

    global_residuals = val_df["residual"].tolist()
    residual_map = {
        str(k): grp["residual"].tolist()
        for k, grp in val_df.groupby("item_id")
        if len(grp) >= 5
    }

    test_df = test_df.copy()
    test_df["ml_pred"] = selected_test_pred
    test_df["abs_error"] = np.abs(test_df[target_col].values - selected_test_pred)

    segmented = _segmented_errors(test_df, target_col=target_col, pred_col="ml_pred")

    # Extract 3 concrete error examples from test partition
    top_errors = (
        test_df.sort_values("abs_error", ascending=False)
        .head(3)[["service_date", "meal_slot", "item_id", target_col, "ml_pred", "baseline_pred", "abs_error", "event_flag", "day_type"]]
        .copy()
    )
    top_errors["service_date"] = top_errors["service_date"].dt.strftime("%Y-%m-%d")

    safe_name = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in dataset_name).strip("_")
    artifact_path = MODELS_DIR / f"model_bundle_{safe_name}.joblib"

    bundle = {
        "dataset_name": dataset_name,
        "dataset_version": dataset_version,
        "trained_at": datetime.utcnow().isoformat(),
        "selected_model_name": selected_model_name,
        "best_ml_candidate": best_ml_name,
        "baseline_model_name": "Rolling + Matching Weekday Baseline",
        "ml_outperformed_baseline": ml_outperformed,
        "pipeline": selected_pipe,
        "all_ml_pipelines": {k: v[0] for k, v in trained_models.items()},
        "features": ALL_MODEL_FEATURES,
        "hyperparams": selected_params,
        "leaderboard": leaderboard,
        "val_metrics": selected_val_m,
        "test_metrics": selected_test_m,
        "baseline_val_metrics": baseline_val_m,
        "baseline_test_metrics": baseline_test_m,
        "global_residuals": global_residuals,
        "residual_map": residual_map,
        "segmented_errors": segmented,
        "error_examples": top_errors.to_dict("records"),
        "split_info": {
            "train_rows": int(len(train_df)),
            "val_rows": int(len(val_df)),
            "test_rows": int(len(test_df)),
            "train_range": f"{train_df['service_date'].min().date()} to {train_df['service_date'].max().date()}",
            "val_range": f"{val_df['service_date'].min().date()} to {val_df['service_date'].max().date()}",
            "test_range": f"{test_df['service_date'].min().date()} to {test_df['service_date'].max().date()}",
        },
        "test_predictions_df": test_df[
            [
                "service_date",
                "meal_slot",
                "item_id",
                "day_type",
                "event_flag",
                "units_prepared",
                "units_sold",
                "leftover_units",
                "censored_flag" if "censored_flag" in test_df.columns else "event_flag",
                target_col,
                "baseline_pred",
                "ml_pred",
            ]
        ].copy(),
    }
    joblib.dump(bundle, artifact_path)

    # Also save JSON metadata sidecar
    meta_path = MODELS_DIR / f"model_meta_{safe_name}.json"
    meta_copy = {k: v for k, v in bundle.items() if k not in ("pipeline", "all_ml_pipelines", "test_predictions_df", "global_residuals", "residual_map")}
    meta_copy["artifact_path"] = str(artifact_path)
    meta_path.write_text(json.dumps(meta_copy, indent=2, default=str), encoding="utf-8")

    bundle["artifact_path"] = str(artifact_path)
    return bundle


def load_saved_model_bundle(dataset_name: str | None = None) -> dict | None:
    """Load saved Joblib model bundle for a dataset or the latest saved bundle."""
    if dataset_name:
        safe_name = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in dataset_name).strip("_")
        p = MODELS_DIR / f"model_bundle_{safe_name}.joblib"
        if p.exists():
            return joblib.load(p)
        return None
    bundles = sorted(MODELS_DIR.glob("model_bundle_*.joblib"), key=lambda x: x.stat().st_mtime, reverse=True)
    if not bundles:
        return None
    return joblib.load(bundles[0])


def forecast_next_service(
    history_df: pd.DataFrame,
    bundle: dict,
    target_date: date,
    items_meta: list[dict],
    event_flag: int = 0,
    event_type: str = "None",
    weather: str = "Clear",
    day_type_override: str | None = None,
) -> pd.DataFrame:
    """Forecast demand + P10/P90 uncertainty for each menu item on target_date using saved bundle."""
    if bundle is None:
        raise ValueError("No trained model bundle found. Train a model first on the Demand Prediction page.")
    if history_df is None or history_df.empty:
        raise ValueError("Historical dataset is empty.")

    hist = history_df.copy()
    hist["service_date"] = pd.to_datetime(hist["service_date"])
    t_dt = pd.to_datetime(target_date)
    dow = t_dt.weekday()
    inferred_day_type = day_type_override or ("Weekend" if dow >= 5 else "Weekday")

    # Append synthetic future rows strictly to compute causal historical lags without target leakage
    future_rows = []
    for meta in items_meta:
        item_id = meta["item_id"]
        sub = hist[hist["item_id"] == item_id]
        meal_slot = meta.get("meal_slot") or (sub["meal_slot"].mode().iloc[0] if not sub.empty else "Lunch")
        price_band = meta.get("price_band") or (sub["price_band"].mode().iloc[0] if not sub.empty else "Standard")
        future_rows.append(
            {
                "service_date": t_dt,
                "meal_slot": meal_slot,
                "item_id": item_id,
                "units_prepared": 0.0,
                "units_sold": np.nan,
                "estimated_demand": np.nan,
                "leftover_units": 0.0,
                "price_band": price_band,
                "event_flag": int(event_flag),
                "event_type": str(event_type or "None"),
                "day_type": inferred_day_type,
                "weather": str(weather or "Clear"),
                "_is_future": True,
            }
        )

    hist["_is_future"] = False
    combined = pd.concat([hist, pd.DataFrame(future_rows)], ignore_index=True)
    feat_df = build_chronological_features(combined, target_col="estimated_demand")
    fut_feat = feat_df[feat_df["_is_future"] == True].copy()
    fut_feat["baseline_pred"] = predict_baseline_series(fut_feat)

    pipe = bundle.get("pipeline")
    if bundle.get("ml_outperformed_baseline") and pipe is not None:
        preds = np.maximum(0.0, pipe.predict(fut_feat[ALL_MODEL_FEATURES]))
        model_used = bundle["selected_model_name"]
    else:
        preds = fut_feat["baseline_pred"].values
        model_used = bundle["baseline_model_name"]

    global_res = np.asarray(bundle.get("global_residuals") or [0.0], dtype=float)
    res_map = bundle.get("residual_map") or {}

    results = []
    for i, (_, r) in enumerate(fut_feat.iterrows()):
        item_id = r["item_id"]
        pred_val = float(preds[i])
        res = np.asarray(res_map.get(item_id) or global_res, dtype=float)
        res = res[np.isfinite(res)]
        if len(res) >= 8:
            p10 = max(0.0, pred_val + float(np.quantile(res, 0.10)))
            p90 = max(p10, pred_val + float(np.quantile(res, 0.90)))
            std_val = max(2.0, float(np.std(res)))
        else:
            std_val = max(3.0, pred_val * 0.12)
            p10 = max(0.0, pred_val - 1.28 * std_val)
            p90 = pred_val + 1.28 * std_val

        results.append(
            {
                "target_date": target_date,
                "item_id": item_id,
                "meal_slot": r["meal_slot"],
                "day_type": inferred_day_type,
                "event_flag": int(event_flag),
                "event_type": event_type,
                "weather": weather,
                "baseline_demand": round(float(r["baseline_pred"]), 1),
                "predicted_demand": round(pred_val, 1),
                "lower_p10": round(p10, 1),
                "upper_p90": round(p90, 1),
                "uncertainty_std": round(std_val, 2),
                "model_used": model_used,
            }
        )

    return pd.DataFrame(results)
