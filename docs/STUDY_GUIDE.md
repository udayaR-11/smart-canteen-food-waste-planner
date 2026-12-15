# Viva & Presentation Study Guide (ML-05)

## Top Questions a Mentor / Examiner May Ask

1. **Why not just prepare the ML point forecast (`Policy B`)?**
   - Point forecasts minimize squared/absolute error around the *mean/median*, treating over-preparation and under-preparation equally. In a canteen, losing a ₹75 Thali sale + ₹22 goodwill penalty (`Cu = ₹59`) costs much more than wasting a ₹38 Thali + ₹5 disposal (`Co = ₹43`), so `CR = 59/(59+43) ≈ 57.8%`. The Newsvendor quantile balances both costs asymmetrically.

2. **What is demand censoring and how do you handle it (`AT-01`)?**
   - If `leftover = 0` and `sold = prepared` (with no disposal), we do not know how many extra students walked away empty-handed. Training directly on `units_sold` would learn a downward-biased cap! We preserve `units_sold` untouched and estimate `estimated_demand >= units_sold` from comparable uncensored services.

3. **How do you prevent data leakage in time-series forecasting?**
   - We split strictly chronologically (70% Train / 15% Validation / 15% Test by `service_date`) and compute all lag/rolling features using `.shift(1)` within `(item_id, meal_slot)` groups. Weather is only used as a pre-service forecast feature.

4. **What if your ML model performs worse than the simple rolling baseline?**
   - Our pipeline compares validation MAE/RMSE against the Rolling + Matching Weekday Baseline and **honestly falls back to the baseline** if ML does not improve validation performance.

5. **Does the system make food-safety decisions (`NFR-01`)?**
   - No. It enforces single-service `shelf_life_hours` and `max_batch_size` caps and never recommends reusing expired food.
