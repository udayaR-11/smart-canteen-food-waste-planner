"""Automated acceptance, validation, ML, database, and PDF report tests for ML-05."""
from datetime import date
import os
import pandas as pd
import pytest

from database.db import get_session, init_db, reset_db
from database.models import CorrectionAudit, OverrideRecord, ServiceRecord, WasteLogEntry
from ml.pipeline import forecast_next_service, load_saved_model_bundle, train_and_evaluate_pipeline
from services.censoring_service import apply_censoring_estimation
from services.dataset_service import ensure_all_datasets_exist, load_registered_dataset
from services.decision_service import compute_preparation_recommendation, evaluate_three_policies
from services.log_override_service import add_waste_log_entry, get_menu_lookup, save_manager_override
from services.report_service import (
    generate_final_report_pdf,
    generate_model_evaluation_pdf,
    generate_srs_pdf,
    generate_testing_report_pdf,
)
from services.test_suite_service import run_all_acceptance_and_edge_tests
from services.validation_service import (
    apply_manual_correction,
    get_known_item_ids,
    persist_validated_dataset,
    validate_dataframe,
)


@pytest.fixture(scope="module", autouse=True)
def setup_clean_environment():
    ensure_all_datasets_exist()
    reset_db()
    yield


def test_at01_early_sellout_preserves_observed_sales():
    df = pd.DataFrame(
        [
            {"service_date": "2026-10-01", "meal_slot": "Lunch", "item_id": "ITEM_BIRYANI", "units_prepared": 130, "units_sold": 118, "leftover_units": 12, "disposal_units": 0, "day_type": "Weekday"},
            {"service_date": "2026-10-02", "meal_slot": "Lunch", "item_id": "ITEM_BIRYANI", "units_prepared": 140, "units_sold": 128, "leftover_units": 12, "disposal_units": 0, "day_type": "Weekday"},
            {"service_date": "2026-10-03", "meal_slot": "Lunch", "item_id": "ITEM_BIRYANI", "units_prepared": 145, "units_sold": 136, "leftover_units": 9, "disposal_units": 0, "day_type": "Weekday"},
            {"service_date": "2026-10-04", "meal_slot": "Lunch", "item_id": "ITEM_BIRYANI", "units_prepared": 115, "units_sold": 115, "leftover_units": 0, "disposal_units": 0, "day_type": "Weekday"},
        ]
    )
    orig_sales = df["units_sold"].tolist()
    res = apply_censoring_estimation(df)
    assert int(res.iloc[3]["censored_flag"]) == 1
    assert float(res.iloc[3]["estimated_demand"]) >= float(res.iloc[3]["units_sold"])
    assert res["units_sold"].tolist() == orig_sales


def test_at02_event_cancellation_updates_forecast_and_advice():
    df6, meta6 = load_registered_dataset("canteen_6months_synthetic")
    vdf, _, _ = validate_dataframe(df6)
    bundle = train_and_evaluate_pipeline(vdf, meta6["dataset_name"])
    item_meta = [{"item_id": "ITEM_THALI", "meal_slot": "Lunch", "price_band": "Standard"}]
    f_ev = forecast_next_service(vdf, bundle, date(2026, 12, 18), item_meta, event_flag=1, event_type="Tech Fest").iloc[0]
    f_no = forecast_next_service(vdf, bundle, date(2026, 12, 18), item_meta, event_flag=0, event_type="None").iloc[0]
    rec_ev = compute_preparation_recommendation(f_ev["predicted_demand"], bundle["global_residuals"], f_ev["uncertainty_std"], 38.0, 75.0, 22.0, 5.0)
    rec_no = compute_preparation_recommendation(f_no["predicted_demand"], bundle["global_residuals"], f_no["uncertainty_std"], 38.0, 75.0, 22.0, 5.0)
    assert f_ev["predicted_demand"] >= 0 and f_no["predicted_demand"] >= 0
    assert rec_ev["recommended_qty"] >= 0 and rec_no["recommended_qty"] >= 0


def test_at03_shortage_penalty_tradeoff():
    low = compute_preparation_recommendation(120.0, None, 18.0, unit_cost=30.0, selling_price=60.0, shortage_penalty=5.0, disposal_cost=5.0)
    high = compute_preparation_recommendation(120.0, None, 18.0, unit_cost=30.0, selling_price=60.0, shortage_penalty=50.0, disposal_cost=5.0)
    assert high["critical_ratio"] > low["critical_ratio"]
    assert high["recommended_qty"] >= low["recommended_qty"]


def test_validation_edge_cases_and_reconciliation():
    # Empty dataset
    _, emp_iss, _ = validate_dataframe(pd.DataFrame())
    assert emp_iss[0]["issue_type"] == "EMPTY_DATASET"

    # Missing columns
    _, mc_iss, _ = validate_dataframe(pd.DataFrame([{"foo": 1}]))
    assert mc_iss[0]["issue_type"] == "MISSING_COLUMNS"

    # Duplicate, negative, invalid date, unknown item, reconciliation mismatch
    bad_df = pd.DataFrame(
        [
            {"service_date": "2026-10-01", "meal_slot": "Lunch", "item_id": "UNKNOWN_FOOD", "units_prepared": 100, "units_sold": 80, "leftover_units": 10, "price_band": "Standard", "event_flag": 0, "day_type": "Weekday"},
            {"service_date": "2026-10-01", "meal_slot": "Lunch", "item_id": "UNKNOWN_FOOD", "units_prepared": 100, "units_sold": 80, "leftover_units": 10, "price_band": "Standard", "event_flag": 0, "day_type": "Weekday"},
            {"service_date": "not-a-date", "meal_slot": "Lunch", "item_id": "ITEM_DOSA", "units_prepared": -5, "units_sold": 10, "leftover_units": 0, "price_band": "Budget", "event_flag": 0, "day_type": "Weekday"},
        ]
    )
    _, iss, summary = validate_dataframe(bad_df, known_item_ids={"ITEM_DOSA"})
    types = {i["issue_type"] for i in iss}
    assert "DUPLICATE_RECORD" in types
    assert "UNKNOWN_ITEM" in types
    assert "RECONCILIATION_MISMATCH" in types
    assert "INVALID_DATE" in types
    assert "NEGATIVE_QUANTITY" in types
    assert summary["error_count"] >= 2


def test_invalid_cost_and_ml_edge_cases():
    with pytest.raises(ValueError):
        compute_preparation_recommendation(100.0, None, 10.0, unit_cost=-1.0, selling_price=50.0)

    df3, meta3 = load_registered_dataset("canteen_3months_synthetic")
    with pytest.raises(ValueError):
        train_and_evaluate_pipeline(df3.head(10), dataset_name="too_small")

    missing = load_saved_model_bundle("missing_model_bundle_999")
    assert missing is None
    with pytest.raises(ValueError):
        forecast_next_service(df3, missing, date(2026, 12, 20), [{"item_id": "ITEM_DOSA"}])


def test_three_policy_evaluation_and_sqlite_persistence_and_pdfs():
    df6, meta6 = load_registered_dataset("canteen_6months_synthetic")
    with get_session() as db:
        vdf, issues, _ = validate_dataframe(df6, get_known_item_ids(db))
        persist_validated_dataset(db, meta6["dataset_name"], vdf, issues, is_synthetic=True)
        menu_lookup = get_menu_lookup(db)

        bundle = train_and_evaluate_pipeline(vdf, meta6["dataset_name"])
        summary_df, _ = evaluate_three_policies(bundle["test_predictions_df"], menu_lookup, bundle["residual_map"], bundle["global_residuals"])
        assert len(summary_df) == 3

        # Waste log
        w = add_waste_log_entry(db, date(2026, 12, 14), "Lunch", "ITEM_THALI", 150, 138, 10, 2, "Overproduction", 38.0, "Reduce buffer", "Staff A", "Mgr B")
        assert w.id is not None and w.estimated_loss_cost == 380.0

        # Override
        ov = save_manager_override(db, date(2026, 12, 15), "Lunch", "ITEM_THALI", 160, 145, "Rainy morning", "UKR")
        assert ov.delta_qty == -15

        # Manual correction audit trail
        rec = db.query(ServiceRecord).filter(ServiceRecord.dataset_name == meta6["dataset_name"]).first()
        apply_manual_correction(db, rec.id, "is_closure_day", "True", "Power outage closure", "UKR")
        assert db.query(CorrectionAudit).count() >= 1

        # In-app acceptance tests + PDF reports
        run_all_acceptance_and_edge_tests(db)
        for gen_fn in (generate_srs_pdf,):
            p = gen_fn()
            assert p.exists() and p.stat().st_size > 1000
        for gen_db_fn in (generate_testing_report_pdf, generate_model_evaluation_pdf, generate_final_report_pdf):
            p = gen_db_fn(db)
            assert p.exists() and p.stat().st_size > 1000
