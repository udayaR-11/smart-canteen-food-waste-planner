"""Dataset generation, real open-dataset adaptation, column mapping, and dataset comparison service."""
from __future__ import annotations
import json
from datetime import date, timedelta
from pathlib import Path
import numpy as np
import pandas as pd

from config import (
    DATASETS_DIR,
    DEFAULT_MENU_CATALOG,
    RAW_DATASETS_DIR,
    REQUIRED_COLUMNS,
)


DATASET_REGISTRY = [
    {
        "dataset_id": "canteen_3months_synthetic",
        "dataset_name": "Campus Canteen (3 Months — Synthetic)",
        "file_path": str(DATASETS_DIR / "canteen_3months_synthetic.csv"),
        "source": "Transparent Synthetic Campus Canteen Generator (ML-05)",
        "source_url": "Local synthetic generator (services/dataset_service.py)",
        "license_info": "MIT / Educational Use (Synthetic)",
        "is_synthetic": True,
        "supports_waste_metrics": True,
        "duration_label": "3 Months (90 days)",
    },
    {
        "dataset_id": "canteen_6months_synthetic",
        "dataset_name": "Campus Canteen (6 Months / 26 Weeks — Synthetic)",
        "file_path": str(DATASETS_DIR / "canteen_6months_synthetic.csv"),
        "source": "Transparent Synthetic Campus Canteen Generator (ML-05 Core 16+ Weeks)",
        "source_url": "Local synthetic generator (services/dataset_service.py)",
        "license_info": "MIT / Educational Use (Synthetic)",
        "is_synthetic": True,
        "supports_waste_metrics": True,
        "duration_label": "6 Months (180 days)",
    },
    {
        "dataset_id": "canteen_12months_synthetic",
        "dataset_name": "Campus Canteen (12 Months Full Academic Year — Synthetic)",
        "file_path": str(DATASETS_DIR / "canteen_12months_synthetic.csv"),
        "source": "Transparent Synthetic Campus Canteen Generator (ML-05 Annual)",
        "source_url": "Local synthetic generator (services/dataset_service.py)",
        "license_info": "MIT / Educational Use (Synthetic)",
        "is_synthetic": True,
        "supports_waste_metrics": True,
        "duration_label": "12 Months (365 days)",
    },
    {
        "dataset_id": "bakery_pos_real_6months",
        "dataset_name": "Edinburgh Bakery POS Transactions (~5.5 Months — Real Public Data)",
        "file_path": str(DATASETS_DIR / "bakery_pos_real_6months.csv"),
        "source": "The Bread Basket (BreadBasket_DMS.csv) via prasertcbs/basic-dataset",
        "source_url": "https://github.com/prasertcbs/basic-dataset/blob/master/BreadBasket_DMS.csv",
        "license_info": "CC0: Public Domain",
        "is_synthetic": False,
        "supports_waste_metrics": False,
        "duration_label": "~5.5 Months (Oct 2016 – Apr 2017)",
    },
    {
        "dataset_id": "restaurant_pos_real_30months",
        "dataset_name": "Brooklyn Restaurant POS + Weather (30 Months — Real Public Data)",
        "file_path": str(DATASETS_DIR / "restaurant_pos_real_30months.csv"),
        "source": "maks-p/restaurant_sales_forecasting (rest_1_sales_weather_merged)",
        "source_url": "https://github.com/maks-p/restaurant_sales_forecasting",
        "license_info": "MIT License",
        "is_synthetic": False,
        "supports_waste_metrics": False,
        "duration_label": "~30 Months (Jan 2017 – Jul 2019)",
    },
]


def generate_synthetic_canteen_dataset(
    num_days: int,
    end_date: date = date(2026, 12, 14),
    seed: int = 42,
) -> pd.DataFrame:
    """Generate transparent, realistic synthetic campus canteen service logs."""
    rng = np.random.default_rng(seed + num_days)
    start_date = end_date - timedelta(days=num_days - 1)
    rows = []

    base_demands = {
        "ITEM_DOSA": 125,
        "ITEM_IDLI": 135,
        "ITEM_THALI": 175,
        "ITEM_BIRYANI": 115,
        "ITEM_CURDRICE": 85,
        "ITEM_SAMOSA": 165,
        "ITEM_SANDWICH": 95,
        "ITEM_CHAPATI": 110,
    }
    weather_choices = ["Clear", "Cloudy", "Rainy", "Humid"]
    weather_probs = [0.55, 0.22, 0.13, 0.10]

    for day_offset in range(num_days):
        cur_date = start_date + timedelta(days=day_offset)
        dow = cur_date.weekday()  # 0=Mon ... 6=Sun
        month = cur_date.month

        # Campus calendar realism
        is_sunday = dow == 6
        is_saturday = dow == 5
        if is_sunday:
            day_type = "Weekend"
            day_mult = 0.42
        elif is_saturday:
            day_type = "Weekend"
            day_mult = 0.68
        elif (month in (5, 11) and 10 <= cur_date.day <= 24) or (month == 12 and cur_date.day <= 8):
            day_type = "Exam"
            day_mult = 0.86
        elif month in (6, 7) and cur_date.day <= 20:
            day_type = "Vacation"
            day_mult = 0.48
        else:
            day_type = "Weekday"
            day_mult = 1.0 + (0.06 if dow in (1, 2, 3) else -0.04)

        # Planned campus events (~8% of non-vacation weekdays/saturdays)
        event_flag = 0
        event_type = "None"
        event_mult = 1.0
        if day_type in ("Weekday", "Weekend") and not is_sunday and (day_offset % 19 == 5):
            event_flag = 1
            event_type = ["Tech Fest", "Cultural Evening", "Placement Drive", "Seminar"][day_offset % 4]
            event_mult = 1.32

        weather = str(rng.choice(weather_choices, p=weather_probs))
        weather_mult = 1.06 if weather == "Rainy" else (0.97 if weather == "Humid" else 1.0)

        # Gentle seasonal trend across semester
        trend_mult = 1.0 + 0.05 * np.sin(2.0 * np.pi * day_offset / 120.0)

        for item in DEFAULT_MENU_CATALOG:
            item_id = item["item_id"]
            base = base_demands[item_id]

            # Specific weather/slot affinities
            slot_w_mult = weather_mult
            if item_id in ("ITEM_SAMOSA", "ITEM_DOSA") and weather == "Rainy":
                slot_w_mult = 1.15
            elif item_id == "ITEM_CURDRICE" and weather == "Rainy":
                slot_w_mult = 0.85

            mean_demand = base * day_mult * event_mult * slot_w_mult * trend_mult

            # Inject documented Surprise Day (2026-10-14 Lunch Biryani surge)
            if cur_date == date(2026, 10, 14) and item_id == "ITEM_BIRYANI":
                true_demand = 208
            else:
                noise = rng.normal(0.0, max(5.0, mean_demand * 0.11))
                true_demand = max(12, int(round(mean_demand + noise)))

            # Manager prep heuristic (realistic canteen buffer: slight over-prep on normal days, occasional under-prep on events)
            if event_flag == 1:
                prep_bias = rng.uniform(0.90, 1.04)
            else:
                prep_bias = rng.uniform(1.01, 1.16)
            prepared = max(15, int(round(mean_demand * prep_bias)))

            # Intentional occasional stock-outs (~12%) so censoring logic is genuinely exercised
            if cur_date == date(2026, 10, 14) and item_id == "ITEM_BIRYANI":
                prepared = 140  # Best-seller sold out early!
            elif (day_offset + sum(ord(c) for c in item_id)) % 11 == 0:
                prepared = min(prepared, max(10, int(round(true_demand * 0.88))))

            sold = min(prepared, true_demand)
            remaining = max(0, prepared - sold)

            # Split remaining into leftover and occasional documented disposal (spoilage/prep error)
            disposal_units = 0
            disposal_reason = ""
            if remaining >= 8 and (day_offset % 17 == 3) and item_id in ("ITEM_THALI", "ITEM_SANDWICH"):
                disposal_units = min(remaining, max(2, int(remaining * 0.25)))
                disposal_reason = "Quality hold / prep batch spoilage"
            leftover = remaining - disposal_units

            stockout_flag = 1 if (leftover == 0 and sold >= prepared and disposal_units == 0) else 0

            rows.append(
                {
                    "service_date": cur_date.isoformat(),
                    "meal_slot": item["meal_slot"],
                    "item_id": item_id,
                    "units_prepared": prepared,
                    "units_sold": sold,
                    "leftover_units": leftover,
                    "disposal_units": disposal_units,
                    "disposal_reason": disposal_reason,
                    "price_band": item["price_band"],
                    "event_flag": event_flag,
                    "event_type": event_type,
                    "day_type": day_type,
                    "stockout_flag": stockout_flag,
                    "unit_cost": item["unit_cost"],
                    "selling_price": item["selling_price"],
                    "shelf_life": item["shelf_life_hours"],
                    "salvage_value": item["salvage_value"],
                    "weather": weather,
                    "is_synthetic": True,
                    "data_source": f"Synthetic Canteen ({num_days}d)",
                }
            )

    return pd.DataFrame(rows)


def build_real_public_datasets() -> None:
    """Convert downloaded raw real public datasets into standard canteen schema without fabricating waste/leftovers."""
    bread_raw = RAW_DATASETS_DIR / "BreadBasket_DMS.csv"
    bread_out = DATASETS_DIR / "bakery_pos_real_6months.csv"
    if bread_raw.exists():
        df = pd.read_csv(bread_raw)
        df = df[df["Item"].notna() & (df["Item"].astype(str).str.upper() != "NONE")].copy()
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
        df = df.dropna(subset=["Date"])
        hours = pd.to_datetime(df["Time"], format="%H:%M:%S", errors="coerce").dt.hour.fillna(12)
        df["meal_slot"] = np.where(hours < 11, "Breakfast", np.where(hours < 15, "Lunch", "Snacks"))

        # Keep top 8 real bakery items so models have dense multi-month histories
        top_items = df["Item"].value_counts().head(8).index.tolist()
        df = df[df["Item"].isin(top_items)].copy()
        agg = (
            df.groupby([df["Date"].dt.date, "meal_slot", "Item"], as_index=False)
            .size()
            .rename(columns={"Date": "service_date", "Item": "item_id", "size": "units_sold"})
        )
        agg["service_date"] = pd.to_datetime(agg["service_date"])
        agg["day_type"] = np.where(agg["service_date"].dt.weekday >= 5, "Weekend", "Weekday")
        agg["service_date"] = agg["service_date"].dt.strftime("%Y-%m-%d")
        # POS sales-only source: units_prepared equals observed units_sold, leftover=0, explicitly flagged non-waste
        agg["units_prepared"] = agg["units_sold"]
        agg["leftover_units"] = 0
        agg["disposal_units"] = 0
        agg["disposal_reason"] = "N/A (POS sales-only dataset)"
        agg["price_band"] = "Standard"
        agg["event_flag"] = 0
        agg["event_type"] = "None"
        agg["stockout_flag"] = 0
        agg["unit_cost"] = 18.0
        agg["selling_price"] = 45.0
        agg["shelf_life"] = 6
        agg["salvage_value"] = 0.0
        agg["weather"] = "Unknown"
        agg["is_synthetic"] = False
        agg["data_source"] = "BreadBasket_DMS.csv (CC0 Public Domain)"
        agg.to_csv(bread_out, index=False)

    rest_raw = RAW_DATASETS_DIR / "rest_1_sales_weather_merged_through_2019-07-08.csv"
    rest_out = DATASETS_DIR / "restaurant_pos_real_30months.csv"
    if rest_raw.exists():
        df = pd.read_csv(rest_raw)
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date"]).copy()
        # Use real guest covers ('covers') as daily meal unit count; fallback to rounded sales/25 if missing
        units = pd.to_numeric(df.get("covers"), errors="coerce")
        sales_num = pd.to_numeric(df.get("sales"), errors="coerce").fillna(0.0)
        units = units.fillna((sales_num / 25.0).round()).clip(lower=0).round().astype(int)
        precip = pd.to_numeric(df.get("precip_prob"), errors="coerce").fillna(0.0)
        weather = np.where(precip >= 0.4, "Rainy", np.where(precip >= 0.15, "Cloudy", "Clear"))

        out = pd.DataFrame(
            {
                "service_date": df["date"].dt.strftime("%Y-%m-%d"),
                "meal_slot": "Dinner",
                "item_id": "REST_DAILY_COVERS",
                "units_prepared": units,
                "units_sold": units,
                "leftover_units": 0,
                "disposal_units": 0,
                "disposal_reason": "N/A (POS sales-only dataset)",
                "price_band": "Standard",
                "event_flag": 0,
                "event_type": "None",
                "day_type": np.where(df["date"].dt.weekday >= 5, "Weekend", "Weekday"),
                "stockout_flag": 0,
                "unit_cost": 45.0,
                "selling_price": 120.0,
                "shelf_life": 4,
                "salvage_value": 0.0,
                "weather": weather,
                "is_synthetic": False,
                "data_source": "maks-p/restaurant_sales_forecasting (MIT)",
            }
        )
        out = out[out["units_sold"] > 0].copy()
        out.to_csv(rest_out, index=False)


def ensure_all_datasets_exist() -> None:
    """Create all local synthetic datasets, blank template, adapted real datasets, and manifest."""
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)

    specs = [
        ("canteen_3months_synthetic.csv", 90, 101),
        ("canteen_6months_synthetic.csv", 180, 202),
        ("canteen_12months_synthetic.csv", 365, 303),
    ]
    for fname, days, seed in specs:
        fpath = DATASETS_DIR / fname
        if not fpath.exists():
            df = generate_synthetic_canteen_dataset(num_days=days, seed=seed)
            df.to_csv(fpath, index=False)

    template_path = DATASETS_DIR / "canteen_template_blank.csv"
    if not template_path.exists():
        cols = REQUIRED_COLUMNS + [
            "stockout_flag",
            "unit_cost",
            "selling_price",
            "shelf_life",
            "disposal_units",
            "disposal_reason",
            "weather",
            "event_type",
        ]
        pd.DataFrame(columns=cols).to_csv(template_path, index=False)

    build_real_public_datasets()

    manifest_path = DATASETS_DIR / "dataset_manifest.json"
    manifest_data = [
        {k: v for k, v in item.items()}
        for item in DATASET_REGISTRY
        if Path(item["file_path"]).exists()
    ]
    manifest_path.write_text(json.dumps(manifest_data, indent=2), encoding="utf-8")


def load_registered_dataset(dataset_id: str) -> tuple[pd.DataFrame, dict]:
    """Load a registered local dataset by its dataset_id."""
    ensure_all_datasets_exist()
    for meta in DATASET_REGISTRY:
        if meta["dataset_id"] == dataset_id:
            fpath = Path(meta["file_path"])
            if not fpath.exists():
                raise FileNotFoundError(f"Dataset file missing: {fpath}")
            return pd.read_csv(fpath), meta
    raise KeyError(f"Unknown dataset_id: {dataset_id}")


def apply_column_mapping(df: pd.DataFrame, mapping: dict[str, str], defaults: dict | None = None) -> pd.DataFrame:
    """Map user CSV columns onto standard schema columns without mutating source DataFrame."""
    out = pd.DataFrame(index=df.index)
    defaults = defaults or {}
    for target_col, source_col in mapping.items():
        if source_col and source_col != "-- Use Default / None --" and source_col in df.columns:
            out[target_col] = df[source_col]
        elif target_col in defaults:
            out[target_col] = defaults[target_col]

    # Auto-derive leftover_units if prepared & sold mapped and leftover omitted
    if "leftover_units" not in out.columns and "units_prepared" in out.columns and "units_sold" in out.columns:
        prep = pd.to_numeric(out["units_prepared"], errors="coerce").fillna(0)
        sold = pd.to_numeric(out["units_sold"], errors="coerce").fillna(0)
        out["leftover_units"] = (prep - sold).clip(lower=0)

    # Preserve extra optional columns if present directly
    for col in df.columns:
        if col not in out.columns and col in (
            "disposal_units",
            "disposal_reason",
            "stockout_flag",
            "unit_cost",
            "selling_price",
            "shelf_life",
            "weather",
            "event_type",
            "salvage_value",
        ):
            out[col] = df[col]

    return out


def compute_dataset_comparison_table() -> pd.DataFrame:
    """Compute real profiling statistics across all available local datasets."""
    ensure_all_datasets_exist()
    records = []
    for meta in DATASET_REGISTRY:
        fpath = Path(meta["file_path"])
        if not fpath.exists():
            continue
        df = pd.read_csv(fpath)
        if df.empty:
            continue

        dates = pd.to_datetime(df["service_date"], errors="coerce").dropna()
        d_min = dates.min().date() if not dates.empty else None
        d_max = dates.max().date() if not dates.empty else None
        span_days = int((d_max - d_min).days + 1) if (d_min and d_max) else 0

        sold = pd.to_numeric(df["units_sold"], errors="coerce").fillna(0)
        prep = pd.to_numeric(df["units_prepared"], errors="coerce").fillna(0)
        left = pd.to_numeric(df["leftover_units"], errors="coerce").fillna(0)
        disp = pd.to_numeric(df.get("disposal_units", 0), errors="coerce").fillna(0)

        daily_sales = df.assign(_d=dates).groupby("_d")["units_sold"].sum()
        avg_daily_sales = float(daily_sales.mean()) if not daily_sales.empty else 0.0

        # Demand trend via linear slope on daily sales
        trend_label = "Stable"
        if len(daily_sales) >= 10:
            x = np.arange(len(daily_sales), dtype=float)
            slope = float(np.polyfit(x, daily_sales.values.astype(float), 1)[0])
            rel = slope / max(1.0, avg_daily_sales)
            if rel > 0.002:
                trend_label = f"Rising (+{slope:.1f}/day)"
            elif rel < -0.002:
                trend_label = f"Declining ({slope:.1f}/day)"
            else:
                trend_label = f"Seasonal / Stable ({slope:+.2f}/day)"

        if meta["supports_waste_metrics"] and prep.sum() > 0:
            waste_pct = f"{((left.sum() + disp.sum()) / prep.sum() * 100.0):.2f}%"
        else:
            waste_pct = "N/A (POS sales-only)"

        missing_cells = int(df[REQUIRED_COLUMNS].isna().sum().sum()) if all(c in df.columns for c in REQUIRED_COLUMNS) else int(df.isna().sum().sum())
        quality_score = max(50.0, round(100.0 - (missing_cells / max(1, len(df))) * 100.0, 1))

        records.append(
            {
                "dataset_id": meta["dataset_id"],
                "Dataset Name": meta["dataset_name"],
                "Type": "Synthetic" if meta["is_synthetic"] else "Real Public",
                "Source": meta["source"],
                "License": meta["license_info"],
                "Date Range": f"{d_min} to {d_max}",
                "Duration (Days)": span_days,
                "Total Records": int(len(df)),
                "Food Items": int(df["item_id"].nunique()),
                "Avg Daily Sales": round(avg_daily_sales, 1),
                "Food Waste %": waste_pct,
                "Missing Values": missing_cells,
                "Demand Trend": trend_label,
                "Quality Score": f"{quality_score}%",
            }
        )

    return pd.DataFrame(records)
