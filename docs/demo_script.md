# 3–5 Minute Presentation Demo Script (ML-05)

**Total Duration:** ~4 minutes | **Goal:** Demonstrate end-to-end working ML, censoring, cost optimization, and live mentor variations.

## Minute 0:00 – 0:45 | Problem & Architecture (Page 1 & Page 2)
- Open **1. Welcome / Landing** and introduce the problem: *"How much of each menu item should a campus canteen prepare to reduce food waste without causing frequent stock-outs?"*
- Point out the scope rule (**NFR-01**: no automated food-safety judgments).
- Click **Home Dashboard** to show active KPIs (Service Records, Avg Daily Sales, Observed Waste %, Censored Sell-Outs) and the Prepared vs Sold vs Leftover chart.

## Minute 0:45 – 1:30 | Datasets & Validation (Page 4 & Page 5)
- Open **4. Dataset Upload**: show the multi-dataset comparison table (3-month, 6-month, 12-month clearly labelled **Synthetic**, plus **Real Public** `BreadBasket_DMS` CC0 & `maks-p` MIT datasets, and the CSV Column Mapper + Blank Template).
- Open **5. Data Validation**: demonstrate **CP-1 / FR-01** inventory reconciliation (`Prepared = Sold + Leftover + Disposal`), **AT-01 Censored Demand Comparison** (showing `units_sold` untouched alongside `Approx. (Censored)` estimated demand), and the **Corrections Audit Trail**.

## Minute 1:30 – 2:30 | Chronological ML & Preparation Advice (Page 7 & Page 8)
- Open **7. Demand Prediction**: show the chronological Train/Val/Test leaderboard comparing **Rolling + Matching Weekday Baseline** against **Ridge, Random Forest, and HistGradientBoosting**, plus segmented errors by item/slot/day type and P10–P90 forecasts.
- Open **8. Preparation Recommendations**: explain **Critical Ratio = Cu / (Cu + Co)**, single-service shelf-life caps, and expected waste vs lost-sales costs.

## Minute 2:30 – 3:30 | Three-Policy Analytics & Live Mentor Simulation (Page 9 & Page 10)
- Open **9. Decision Analytics**: compare **Policy A (Rolling Baseline)**, **Policy B (ML Point)**, and **Policy C (Cost-Aware Quantile)** over the same test window.
- Open **10. Scenario Simulator**: perform live **AT-02 (Event Cancellation)** and **AT-03 / CP-5 (Shortage Penalty Change)** showing Before-vs-After quantity and expected cost changes.

## Minute 3:30 – 4:15 | Operations, Testing & Reports (Page 11, 12, 13, 14)
- Briefly show **11. Daily Food Waste Log**, **12. Manager Override** audit trail, and **13. Reports & Testing** (run live AT-01/AT-02/AT-03 suite and download generated `Final_Report.pdf`).
- Conclude on **14. Documentation** showing the documented **Surprise Day (2026-10-14 Biryani surge)** and Checkpoints CP-1 to CP-5.
