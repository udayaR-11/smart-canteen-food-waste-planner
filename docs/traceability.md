# Requirement-to-Test & Implementation Traceability Matrix (ML-05)

| Requirement | Description | Module / Page | Verification Test |
|---|---|---|---|
| **FR-01** | Check `prepared = sold + leftover` when no disposal is documented | `services/validation_service.py`, Page 5 | `test_validation_edge_cases_and_reconciliation` |
| **FR-02** | Rolling/weekday baseline & candidate ML models (chronological split) | `ml/baselines.py`, `ml/pipeline.py`, Page 7 | `test_at02_event_cancellation_updates_forecast_and_advice` |
| **FR-03** | Estimate safe quantity rules & document stock-out censoring | `services/censoring_service.py`, `services/decision_service.py`, Page 5 & 8 | `test_at01_early_sellout_preserves_observed_sales` |
| **FR-04** | Simulate waste cost & lost-sales cost under three policies | `services/decision_service.py`, Page 9 | `test_three_policy_evaluation_and_sqlite_persistence_and_pdfs` |
| **FR-05** | Per-item P10–P90 uncertainty & manager override audit trail | `ui/pages/p08_recommendations.py`, `p12_override.py` | `test_three_policy_evaluation_and_sqlite_persistence_and_pdfs` |
| **NFR-01** | Never ignore food-safety or shelf-life constraints | `services/decision_service.py` (single-service cap) | Code inspection & Page 8 callout |
| **NFR-02** | Declare costs, assumptions, and horizon on every savings estimate | Page 8, Page 9, `docs/cost_assumptions.md` | UI verification |
| **NFR-03** | Allow manual correction of unusual closure days with audit trail | `services/validation_service.py`, Page 5 (`corrections` table) | `test_three_policy_evaluation_and_sqlite_persistence_and_pdfs` |
| **AT-01** | Early sell-out detection without mutating `units_sold` | `services/censoring_service.py`, Page 13 | `test_at01_early_sellout_preserves_observed_sales` |
| **AT-02** | Event cancellation recalculation | `ml/pipeline.py`, Page 10 & Page 13 | `test_at02_event_cancellation_updates_forecast_and_advice` |
| **AT-03** | Shortage penalty increase trade-off | `services/decision_service.py`, Page 10 & Page 13 | `test_at03_shortage_penalty_tradeoff` |

## Mentor Checkpoints (Status: Pending Verification)
- **CP-1:** `[ ]` Inventory reconciliation & censored days (Page 5)
- **CP-2:** `[ ]` Event calendar approval & zero fabricated observed sales (Page 14 & Page 4)
- **CP-3:** `[ ]` Baseline, P10–P90 intervals & by-item errors (Page 7)
- **CP-4:** `[ ]` Waste-vs-stock-out penalty choices (Page 8 & Page 9)
- **CP-5:** `[ ]` Live perishability / penalty variation (Page 10 & Page 13)
