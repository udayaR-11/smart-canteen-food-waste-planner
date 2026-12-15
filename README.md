# Smart Canteen Food Waste Planner (ML-05)

**AI-powered campus canteen demand forecasting and cost-aware preparation decision analytics system.**

- **Project Code:** ML-05
- **Domain:** Machine Learning — Demand Forecasting & Decision Analytics
- **Status:** Working Prototype (`DRAFT` pending mentor checkpoint approvals CP-1 to CP-5)

## Problem Statement
> How much of each menu item should a campus canteen prepare to reduce food waste without causing frequent stock-outs?

## Key Capabilities
- **14 Functional Streamlit Pages:** Welcome Landing, Home Dashboard, Menu Management, Dataset Upload & Comparison, Data Validation & Reconciliation, EDA, Demand Prediction, Preparation Recommendations, Decision Analytics, Scenario Simulator, Daily Food Waste Log, Manager Override, Reports & Testing, and Documentation.
- **Data Integrity & Censoring (FR-01, FR-03, AT-01):** Enforces `Prepared = Sold + Leftover + Documented Disposal`, preserves raw rows in SQLite, logs corrections in an audit trail, and detects early sell-out censoring without modifying observed sales.
- **Chronological ML Pipeline (FR-02):** Compares a causal Rolling + Matching-Weekday Baseline against Ridge Regression, Random Forest, and HistGradientBoosting using strictly shifted features and a 70/15/15 chronological split. Saves `.joblib` bundles and honestly falls back to the baseline if ML does not outperform it on validation.
- **Cost-Aware Newsvendor Optimization (FR-04, FR-05, AT-03):** Uses empirical validation residuals and Critical Ratio `Cu / (Cu + Co)` under declared unit costs, disposal costs, shortage penalties, batch caps, and single-service shelf-life constraints.
- **SQLite Persistence (14 Tables):** Persistent local storage via SQLAlchemy (`canteen_planner.db`).

## Quick Local Run Instructions
```bash
cd smart-canteen-food-waste-planner
pip install -r requirements.txt
python -m streamlit run app.py
```
*(If on Windows with Anaconda/Smart App Control, run using your Anaconda Python interpreter: `python -m streamlit run app.py` and `python -m pytest -v`.)*

## Project Structure
- `app.py` — Streamlit 14-page application entrypoint
- `config.py` — Palette, schema, paths, and default menu cost matrix
- `database/` — SQLAlchemy 14-table ORM & session management
- `services/` — Dataset manager, validation/reconciliation, censoring, decision analytics, waste log, overrides, tests, ReportLab PDFs
- `ml/` — Chronological features, baseline rules, ML training/evaluation/forecasting pipeline
- `ui/` — Custom CSS/SVG styling & 14 modular page views
- `datasets/` — Local 3-month, 6-month, 12-month synthetic datasets, blank template, and 2 verified real public POS datasets
- `reports/` — Generated `SRS.pdf`, `Final_Report.pdf`, `TESTING_REPORT.pdf`, `MODEL_EVALUATION_REPORT.pdf`
- `docs/` — User manual, technical docs, traceability, demo script, study guide, cost assumptions, and experiment journal
- `tests/` — Pytest acceptance & edge-case test suite
