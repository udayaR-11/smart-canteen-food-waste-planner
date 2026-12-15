"""Central configuration and design system tokens for Smart Canteen Food Waste Planner (ML-05)."""
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent
DATASETS_DIR = BASE_DIR / "datasets"
RAW_DATASETS_DIR = DATASETS_DIR / "raw"
MODELS_DIR = BASE_DIR / "models_saved"
REPORTS_DIR = BASE_DIR / "reports"
DOCS_DIR = BASE_DIR / "docs"

for _d in (DATASETS_DIR, RAW_DATASETS_DIR, MODELS_DIR, REPORTS_DIR, DOCS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

DB_PATH = BASE_DIR / "canteen_planner.db"
DB_URL = os.getenv("CANTEEN_DB_URL", f"sqlite:///{DB_PATH.as_posix()}")

CURRENCY_SYMBOL = "₹"
PROJECT_CODE = "ML-05"
PROJECT_NAME = "Smart Canteen Food Waste Planner"

PALETTE = {
    "powder_blue": "#C4DAE8",
    "butter_yellow": "#FEEFB8",
    "chocolate_brown": "#432F2E",
    "forest_green": "#0F3D32",
    "leaf_green": "#2F7D4F",
    "cream": "#FBF6E9",
    "warm_yellow": "#F4C95D",
    "subtle_gold": "#C89B3C",
    "tomato_red": "#C8463D",
    "white": "#FFFFFF",
}

REQUIRED_COLUMNS = [
    "service_date",
    "meal_slot",
    "item_id",
    "units_prepared",
    "units_sold",
    "leftover_units",
    "price_band",
    "event_flag",
    "day_type",
]

OPTIONAL_COLUMNS = [
    "stockout_flag",
    "unit_cost",
    "selling_price",
    "shelf_life",
    "disposal_units",
    "disposal_reason",
    "weather",
    "event_type",
    "salvage_value",
    "is_synthetic",
    "data_source",
]

DEFAULT_COST_ASSUMPTIONS = {
    "shortage_penalty": float(os.getenv("CANTEEN_DEFAULT_SHORTAGE_PENALTY", "15.0")),
    "disposal_cost": float(os.getenv("CANTEEN_DEFAULT_DISPOSAL_COST", "4.0")),
    "salvage_value": 0.0,
}

DEFAULT_MENU_CATALOG = [
    {
        "item_id": "ITEM_DOSA",
        "item_name": "Masala Dosa",
        "category": "South Indian",
        "meal_slot": "Breakfast",
        "price_band": "Budget",
        "unit_cost": 18.0,
        "selling_price": 40.0,
        "shortage_penalty": 15.0,
        "disposal_cost": 3.0,
        "salvage_value": 0.0,
        "shelf_life_hours": 4,
        "max_batch_size": 240,
        "is_perishable": True,
    },
    {
        "item_id": "ITEM_IDLI",
        "item_name": "Idli Sambar (3 pcs)",
        "category": "South Indian",
        "meal_slot": "Breakfast",
        "price_band": "Budget",
        "unit_cost": 12.0,
        "selling_price": 30.0,
        "shortage_penalty": 12.0,
        "disposal_cost": 2.5,
        "salvage_value": 0.0,
        "shelf_life_hours": 4,
        "max_batch_size": 260,
        "is_perishable": True,
    },
    {
        "item_id": "ITEM_THALI",
        "item_name": "Campus Veg Thali",
        "category": "Main Course",
        "meal_slot": "Lunch",
        "price_band": "Standard",
        "unit_cost": 38.0,
        "selling_price": 75.0,
        "shortage_penalty": 22.0,
        "disposal_cost": 5.0,
        "salvage_value": 0.0,
        "shelf_life_hours": 4,
        "max_batch_size": 300,
        "is_perishable": True,
    },
    {
        "item_id": "ITEM_BIRYANI",
        "item_name": "Paneer Veg Biryani",
        "category": "Main Course",
        "meal_slot": "Lunch",
        "price_band": "Premium",
        "unit_cost": 52.0,
        "selling_price": 110.0,
        "shortage_penalty": 28.0,
        "disposal_cost": 6.0,
        "salvage_value": 0.0,
        "shelf_life_hours": 5,
        "max_batch_size": 220,
        "is_perishable": True,
    },
    {
        "item_id": "ITEM_CURDRICE",
        "item_name": "Curd Rice Bowl",
        "category": "Comfort Bowl",
        "meal_slot": "Lunch",
        "price_band": "Budget",
        "unit_cost": 16.0,
        "selling_price": 35.0,
        "shortage_penalty": 10.0,
        "disposal_cost": 3.0,
        "salvage_value": 0.0,
        "shelf_life_hours": 4,
        "max_batch_size": 180,
        "is_perishable": True,
    },
    {
        "item_id": "ITEM_SAMOSA",
        "item_name": "Crispy Samosa (2 pcs)",
        "category": "Snacks",
        "meal_slot": "Snacks",
        "price_band": "Budget",
        "unit_cost": 10.0,
        "selling_price": 25.0,
        "shortage_penalty": 10.0,
        "disposal_cost": 2.0,
        "salvage_value": 0.0,
        "shelf_life_hours": 5,
        "max_batch_size": 320,
        "is_perishable": True,
    },
    {
        "item_id": "ITEM_SANDWICH",
        "item_name": "Grilled Veg Sandwich",
        "category": "Snacks",
        "meal_slot": "Snacks",
        "price_band": "Standard",
        "unit_cost": 24.0,
        "selling_price": 55.0,
        "shortage_penalty": 16.0,
        "disposal_cost": 4.0,
        "salvage_value": 0.0,
        "shelf_life_hours": 4,
        "max_batch_size": 200,
        "is_perishable": True,
    },
    {
        "item_id": "ITEM_CHAPATI",
        "item_name": "Chapati & Dal Combo",
        "category": "Main Course",
        "meal_slot": "Dinner",
        "price_band": "Standard",
        "unit_cost": 28.0,
        "selling_price": 60.0,
        "shortage_penalty": 18.0,
        "disposal_cost": 4.0,
        "salvage_value": 0.0,
        "shelf_life_hours": 4,
        "max_batch_size": 220,
        "is_perishable": True,
    },
]
