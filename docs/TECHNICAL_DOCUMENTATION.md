# Technical Documentation — Smart Canteen Food Waste Planner (ML-05)

## 1. Architecture
- **Frontend:** Streamlit 14-page multipage router (`app.py`, `ui/pages/p01..p14`) with custom Cream/Forest/Butter Yellow/Chocolate Brown CSS and Plotly charts (`ui/styles.py`).
- **Database:** SQLite via SQLAlchemy 2.0 ORM (`database/models.py`, `database/db.py`) implementing all 14 tables:
  `menu_items`, `service_records`, `uploads`, `validation_issues`, `events`, `corrections`, `model_runs`, `forecasts`, `recommendations`, `overrides`, `waste_log`, `scenarios`, `test_results`, `surprise_days`.
- **Services:**
  - `dataset_service.py`: Deterministic synthetic generators (3m, 6m, 12m), real public dataset adapters, column mapper, and profiling comparison.
  - `validation_service.py`: Pydantic row validation, missing/duplicate/negative/date/unknown-item/reconciliation checks, raw JSON preservation, and audited corrections.
  - `censoring_service.py`: Detects stock-out censoring (`leftover=0` & `sold >= prepared` & `disposal=0`) and estimates unconstrained demand via comparable uncensored service P80 without overwriting `units_sold`.
  - `decision_service.py`: Newsvendor Critical Ratio calculation, empirical validation residual quantile selection, shelf-life & max-batch caps, and 3-policy backtest.
  - `report_service.py`: ReportLab PDF generators driven strictly by live database and model results.
- **ML Pipeline (`ml/`):**
  - Strictly causal shifted features (`lag_1`, `lag_7`, `rolling_mean_7`, `rolling_mean_14`, `matching_weekday_4_mean`) + categorical context (`item_id`, `meal_slot`, `day_type`, `price_band`, `event_type`, `weather`).
  - Chronological 70% Train / 15% Validation / 15% Test split by `service_date`.
  - Evaluates Rolling+Weekday Baseline vs Ridge Regression vs Random Forest vs HistGradientBoosting; selects on Validation MAE/RMSE and honestly falls back to Baseline if ML does not outperform it.
  - Persists model bundles via `joblib.dump` into `models_saved/`.
