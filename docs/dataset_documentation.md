# Dataset Documentation & Provenance Manifest (ML-05)

All datasets are stored locally in `datasets/` so the application runs offline without requiring downloads at demo time.

## 1. Transparently Labelled Synthetic Campus Canteen Datasets
Generated deterministically via `services/dataset_service.py` with explicit `is_synthetic = True`:
1. `canteen_3months_synthetic.csv` — 90 days (720 rows across 8 menu items).
2. `canteen_6months_synthetic.csv` — 180 days / ~26 weeks (1,440 rows across 8 menu items; exceeds the 16+ week core requirement).
3. `canteen_12months_synthetic.csv` — 365 days full academic year (2,920 rows across 8 menu items, covering weekdays, weekends, exam periods, vacation dips, planned events, rainy days, stock-out censoring, and the documented 2026-10-14 Lunch Biryani surprise day).
4. `canteen_template_blank.csv` — Blank template with standard ML-05 columns for recording actual campus observations.

## 2. Verified Real Public Datasets
Stored untouched in `datasets/raw/` and mapped into the standard schema in `datasets/` with `is_synthetic = False`:
1. **The Bread Basket (`BreadBasket_DMS.csv` -> `bakery_pos_real_6months.csv`)**
   - **Verified Source URL:** `https://github.com/prasertcbs/basic-dataset/blob/master/BreadBasket_DMS.csv` (originally Edinburgh Bakery transaction dataset on Kaggle)
   - **License:** CC0: Public Domain
   - **Coverage:** 2016-10-30 to 2017-04-09 (~5.5 months; aggregated across top 8 bakery items by date and meal slot = 2,784 rows).
   - **Limitation:** POS transaction log contains observed sales only (`units_prepared` and `leftover_units` are not recorded in the source). Therefore `Food Waste %` is explicitly reported as `N/A (POS sales-only)` and no waste observations are fabricated.
2. **Brooklyn Restaurant Sales & Weather (`rest_1_sales_weather_merged_through_2019-07-08.csv` -> `restaurant_pos_real_30months.csv`)**
   - **Verified Source URL:** `https://github.com/maks-p/restaurant_sales_forecasting`
   - **License:** MIT License
   - **Coverage:** Jan 2017 – Jul 2019 (~30 months; 905 active service days with guest covers and pre-service weather features).
   - **Limitation:** POS sales-only source without leftover tracking (`Food Waste % = N/A (POS sales-only)`).

## 3. Custom CSV Uploads
Users may upload any CSV via **Page 4: Dataset Upload** and align arbitrary column names using the interactive Column Mapper.
