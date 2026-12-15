# AI Usage Disclosure — Smart Canteen Food Waste Planner (ML-05)

Per Section 14 of the official ML-05 Software Requirements Specification:
> *"AI tools may assist learning, but the student must be able to reproduce all code, explain design choices, and complete a fair mentor-supplied live variation."*

## How AI Assistance Was Used
- **Architecture & Boilerplate Acceleration:** AI coding assistance was used to scaffold the modular Streamlit multipage layout, SQLAlchemy ORM definitions, ReportLab PDF builders, and pytest test scaffolding.
- **Verification & Ownership:** Every formula (reconciliation, censoring P80 approximation, shifted lag features, Newsvendor Critical Ratio `Cu / (Cu + Co)`, and 3-policy evaluation) was verified locally via `pytest` and live Streamlit execution.
- **No Fabricated Data or Results:** Real public datasets (`BreadBasket_DMS.csv`, `maks-p/restaurant_sales_forecasting`) are attributed with exact URLs and licenses; synthetic datasets are explicitly marked `is_synthetic=True`; and report documents remain marked `DRAFT` until verified by the project mentor.
