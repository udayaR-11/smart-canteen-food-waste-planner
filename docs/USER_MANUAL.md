# User Manual — Smart Canteen Food Waste Planner (ML-05)

## Navigating the 14 Pages
1. **Welcome / Landing:** Project overview, FR-01–FR-05 summary, and quick launch buttons.
2. **Home Dashboard:** Real-time KPIs, Prepared vs Sold vs Leftover trends, and per-item waste snapshot.
3. **Menu Management:** Add or update menu items, unit costs, selling prices, shortage penalties, disposal costs, shelf-life hours, and max batch capacities.
4. **Dataset Upload:** Compare all 5 local datasets (3m/6m/12m synthetic + 2 real public POS datasets), switch active datasets, download the blank observation CSV template, or upload a custom CSV via the Column Mapper.
5. **Data Validation:** Inspect schema checks, duplicate keys, unknown items, inventory reconciliation (`Prepared = Sold + Leftover + Disposal`), censored sell-out estimations (AT-01), and apply audited corrections (NFR-03).
6. **Exploratory Data Analysis:** Filter by meal slot and menu item; inspect sales boxplots, day-type/event bar charts, weekly cyclicality, waste rates, and missingness statistics.
7. **Demand Prediction:** Train the chronological ML pipeline (Rolling+Weekday Baseline, Ridge, Random Forest, HistGradientBoosting), inspect honest validation/test comparisons, segmented errors, and generate next-service forecasts with P10–P90 intervals.
8. **Preparation Recommendations:** View Newsvendor Critical Ratio quantities (`Cu / (Cu + Co)`), shelf-life caps, expected waste/shortage costs, and download the kitchen prep CSV.
9. **Decision Analytics:** Compare Policy A (Rolling Baseline), Policy B (ML Point), and Policy C (Cost-Aware Quantile) over the exact same holdout test window.
10. **Scenario Simulator:** Interactively test event cancellations, demand multipliers, shortage penalties, unit costs, and batch caps with Before-vs-After charts.
11. **Daily Food Waste Log:** Record actual service prepared/sold/leftover/disposal quantities, reasons, and notes directly into SQLite, and view daily summaries.
12. **Manager Override:** Adjust recommended preparation quantities with mandatory reason and staff initials for full accountability.
13. **Reports & Testing:** Run AT-01, AT-02, AT-03, and edge-case tests in-app, and generate/download `SRS.pdf`, `Final_Report.pdf`, `TESTING_REPORT.pdf`, and `MODEL_EVALUATION_REPORT.pdf`.
14. **Documentation:** Manage the Campus Event Calendar, log Surprise Days, review Checkpoints CP-1–CP-5, and read the demo script.
