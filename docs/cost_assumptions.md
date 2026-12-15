# Cost Assumptions & Newsvendor Economics (ML-05 / NFR-02)

Every savings estimate and preparation recommendation explicitly declares its cost matrix and time horizon.

## Formulas
- **Overage Cost (`Co`)** = `Unit Cost - Salvage Value + Disposal Cost`
  - *Rule:* `Salvage Value` is `0.0` unless explicitly recorded for a valid non-expired secondary use.
- **Underage Cost (`Cu`)** = `(Selling Price - Unit Cost) + Shortage Penalty`
  - Captures lost gross margin plus student goodwill/dissatisfaction penalty.
- **Critical Ratio (`CR`)** = `Cu / (Cu + Co)` (bounded safely to `[0.05, 0.98]`).
- **Recommended Preparation Quantity (`Q*`)**: The `CR`-th quantile of the predicted demand distribution `predicted_demand + validation_residuals`, capped at `max_batch_size` and single-service shelf-life constraints.

## Default Menu Cost Matrix (INR ₹)
| Item ID | Name | Slot | Unit Cost | Selling Price | Shortage Penalty | Disposal Cost | Max Batch | Shelf Life |
|---|---|---|---|---|---|---|---|---|
| `ITEM_DOSA` | Masala Dosa | Breakfast | ₹18 | ₹40 | ₹15 | ₹3.0 | 240 | 4h |
| `ITEM_IDLI` | Idli Sambar (3 pcs) | Breakfast | ₹12 | ₹30 | ₹12 | ₹2.5 | 260 | 4h |
| `ITEM_THALI` | Campus Veg Thali | Lunch | ₹38 | ₹75 | ₹22 | ₹5.0 | 300 | 4h |
| `ITEM_BIRYANI` | Paneer Veg Biryani | Lunch | ₹52 | ₹110 | ₹28 | ₹6.0 | 220 | 5h |
| `ITEM_CURDRICE` | Curd Rice Bowl | Lunch | ₹16 | ₹35 | ₹10 | ₹3.0 | 180 | 4h |
| `ITEM_SAMOSA` | Crispy Samosa (2 pcs) | Snacks | ₹10 | ₹25 | ₹10 | ₹2.0 | 320 | 5h |
| `ITEM_SANDWICH` | Grilled Veg Sandwich | Snacks | ₹24 | ₹55 | ₹16 | ₹4.0 | 200 | 4h |
| `ITEM_CHAPATI` | Chapati & Dal Combo | Dinner | ₹28 | ₹60 | ₹18 | ₹4.0 | 220 | 4h |

## Safety & Horizon Rule
- **Time Horizon:** Recommendations cover a single upcoming meal service.
- **Perishability (NFR-01):** Expired or leftover perishable food is never carried forward or recommended for reuse.
