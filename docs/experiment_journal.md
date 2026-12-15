# Experiment Journal — Smart Canteen Food Waste Planner (ML-05)

## Experiment 01 — Core 6-Month Synthetic Campus Canteen Benchmark
- **Dataset:** `Campus Canteen (6 Months / 26 Weeks — Synthetic)` (`1,440` service records, 180 days, 8 menu items).
- **Split Strategy:** Chronological 70% Train / 15% Validation / 15% Test by `service_date` (zero future leakage).
- **Features:** Strictly shifted `lag_1`, `lag_7`, `rolling_mean_7`, `rolling_mean_14`, `matching_weekday_4_mean`, plus `item_id`, `meal_slot`, `day_type`, `price_band`, `event_type`, `weather`, `day_of_week`, `month`, `is_weekend`, `event_flag`.
- **Target:** `estimated_demand` (equals `units_sold` on uncensored days; comparable-day P80 approximation on early sell-out days).
- **Findings:** See live Model Leaderboard in **Page 7: Demand Prediction** and generated `MODEL_EVALUATION_REPORT.pdf` for exact Validation/Test MAE and RMSE across Baseline, Ridge, Random Forest, and HistGradientBoosting.

## Experiment 02 — Real Public POS Validation
- **Datasets Tested:** `BreadBasket_DMS.csv` (CC0 Public Domain, 2,784 aggregated item-slot rows) and `maks-p/restaurant_sales_forecasting` (MIT License, 905 service days with weather).
- **Key Observation:** Both real public POS datasets lack `units_prepared` and `leftover_units`, confirming why `waste_pct` must be reported as `N/A (POS sales-only)` while demand forecasting & column mapping work seamlessly.

## Experiment 03 — Surprise Day Documentation (Section 08)
- **Date:** `2026-10-14` | **Slot:** `Lunch` | **Item:** `ITEM_BIRYANI`
- **Expected:** `~128` units | **Prepared:** `140` units | **Observed Demand:** `208` units (early sell-out).
- **Root Cause:** Unannounced inter-college sports visitors combined with sudden heavy rain kept students inside the campus canteen.
- **Action:** Logged in `surprise_days` SQLite table; added external visitor & rain-advisory notes to campus event tracking.
