"""SQLAlchemy ORM models for all 14 tables required by Smart Canteen Food Waste Planner (ML-05)."""
from datetime import datetime, date
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from database.db import Base


class MenuItem(Base):
    __tablename__ = "menu_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    item_id = Column(String(64), unique=True, nullable=False, index=True)
    item_name = Column(String(128), nullable=False)
    category = Column(String(64), nullable=False, default="Main Course")
    meal_slot = Column(String(32), nullable=False, default="Lunch")
    price_band = Column(String(32), nullable=False, default="Standard")
    unit_cost = Column(Float, nullable=False, default=20.0)
    selling_price = Column(Float, nullable=False, default=50.0)
    shortage_penalty = Column(Float, nullable=False, default=15.0)
    disposal_cost = Column(Float, nullable=False, default=4.0)
    salvage_value = Column(Float, nullable=False, default=0.0)
    shelf_life_hours = Column(Integer, nullable=False, default=4)
    max_batch_size = Column(Integer, nullable=False, default=250)
    is_perishable = Column(Boolean, nullable=False, default=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class UploadRecord(Base):
    __tablename__ = "uploads"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_name = Column(String(128), nullable=False)
    source_type = Column(String(64), nullable=False, default="upload")
    source_url = Column(String(512), nullable=True)
    license_info = Column(String(256), nullable=True)
    is_synthetic = Column(Boolean, nullable=False, default=False)
    file_path = Column(String(512), nullable=True)
    row_count = Column(Integer, nullable=False, default=0)
    valid_row_count = Column(Integer, nullable=False, default=0)
    issue_count = Column(Integer, nullable=False, default=0)
    column_mapping_json = Column(Text, nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    issues = relationship("ValidationIssue", back_populates="upload", cascade="all, delete-orphan")


class ServiceRecord(Base):
    __tablename__ = "service_records"
    __table_args__ = (
        UniqueConstraint("dataset_name", "service_date", "meal_slot", "item_id", name="uq_service_slot_item"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    upload_id = Column(Integer, ForeignKey("uploads.id"), nullable=True)
    dataset_name = Column(String(128), nullable=False, index=True)
    service_date = Column(Date, nullable=False, index=True)
    meal_slot = Column(String(32), nullable=False)
    item_id = Column(String(64), nullable=False, index=True)
    units_prepared = Column(Float, nullable=False)
    units_sold = Column(Float, nullable=False)
    leftover_units = Column(Float, nullable=False)
    disposal_units = Column(Float, nullable=False, default=0.0)
    disposal_reason = Column(String(128), nullable=True)
    price_band = Column(String(32), nullable=False, default="Standard")
    event_flag = Column(Integer, nullable=False, default=0)
    event_type = Column(String(64), nullable=True)
    day_type = Column(String(32), nullable=False, default="Weekday")
    stockout_flag = Column(Integer, nullable=False, default=0)
    censored_flag = Column(Integer, nullable=False, default=0)
    estimated_demand = Column(Float, nullable=True)
    censoring_method = Column(String(128), nullable=True)
    unit_cost = Column(Float, nullable=True)
    selling_price = Column(Float, nullable=True)
    shelf_life = Column(Integer, nullable=True)
    salvage_value = Column(Float, nullable=True)
    weather = Column(String(64), nullable=True)
    reconciliation_ok = Column(Boolean, nullable=False, default=True)
    reconciliation_diff = Column(Float, nullable=False, default=0.0)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    is_closure_day = Column(Boolean, nullable=False, default=False)
    raw_json = Column(Text, nullable=True)


class ValidationIssue(Base):
    __tablename__ = "validation_issues"

    id = Column(Integer, primary_key=True, autoincrement=True)
    upload_id = Column(Integer, ForeignKey("uploads.id"), nullable=True)
    dataset_name = Column(String(128), nullable=False, index=True)
    row_index = Column(Integer, nullable=True)
    issue_type = Column(String(64), nullable=False)
    severity = Column(String(16), nullable=False, default="WARNING")
    field_name = Column(String(64), nullable=True)
    observed_value = Column(String(256), nullable=True)
    message = Column(Text, nullable=False)
    resolved = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    upload = relationship("UploadRecord", back_populates="issues")


class CampusEvent(Base):
    __tablename__ = "events"
    __table_args__ = (
        UniqueConstraint("event_date", "meal_slot", "event_name", name="uq_event_date_slot_name"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_date = Column(Date, nullable=False, index=True)
    meal_slot = Column(String(32), nullable=False, default="All")
    event_name = Column(String(128), nullable=False)
    event_type = Column(String(64), nullable=False, default="Campus Fest")
    expected_multiplier = Column(Float, nullable=False, default=1.25)
    is_cancelled = Column(Boolean, nullable=False, default=False)
    approved_by = Column(String(64), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class CorrectionAudit(Base):
    __tablename__ = "corrections"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_name = Column(String(128), nullable=False)
    service_record_id = Column(Integer, ForeignKey("service_records.id"), nullable=True)
    service_date = Column(Date, nullable=False)
    item_id = Column(String(64), nullable=False)
    meal_slot = Column(String(32), nullable=False)
    field_changed = Column(String(64), nullable=False)
    old_value = Column(String(128), nullable=True)
    new_value = Column(String(128), nullable=True)
    reason = Column(Text, nullable=False)
    corrected_by = Column(String(64), nullable=False, default="Canteen Manager")
    corrected_at = Column(DateTime, default=datetime.utcnow)


class ModelRun(Base):
    __tablename__ = "model_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_name = Column(String(128), nullable=False, index=True)
    dataset_version = Column(String(64), nullable=False)
    selected_model = Column(String(64), nullable=False)
    baseline_model = Column(String(64), nullable=False)
    ml_outperformed_baseline = Column(Boolean, nullable=False, default=False)
    train_rows = Column(Integer, nullable=False, default=0)
    val_rows = Column(Integer, nullable=False, default=0)
    test_rows = Column(Integer, nullable=False, default=0)
    val_mae = Column(Float, nullable=False)
    val_rmse = Column(Float, nullable=False)
    test_mae = Column(Float, nullable=False)
    test_rmse = Column(Float, nullable=False)
    baseline_test_mae = Column(Float, nullable=False)
    baseline_test_rmse = Column(Float, nullable=False)
    features_json = Column(Text, nullable=False)
    hyperparams_json = Column(Text, nullable=False)
    metrics_json = Column(Text, nullable=False)
    model_artifact_path = Column(String(512), nullable=False)
    trained_at = Column(DateTime, default=datetime.utcnow)


class ForecastRecord(Base):
    __tablename__ = "forecasts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    model_run_id = Column(Integer, ForeignKey("model_runs.id"), nullable=True)
    dataset_name = Column(String(128), nullable=False)
    target_date = Column(Date, nullable=False)
    meal_slot = Column(String(32), nullable=False)
    item_id = Column(String(64), nullable=False)
    event_flag = Column(Integer, nullable=False, default=0)
    day_type = Column(String(32), nullable=False, default="Weekday")
    predicted_demand = Column(Float, nullable=False)
    lower_p10 = Column(Float, nullable=False)
    upper_p90 = Column(Float, nullable=False)
    uncertainty_std = Column(Float, nullable=False, default=0.0)
    baseline_demand = Column(Float, nullable=False, default=0.0)
    model_used = Column(String(64), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class RecommendationRecord(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    forecast_id = Column(Integer, ForeignKey("forecasts.id"), nullable=True)
    target_date = Column(Date, nullable=False)
    meal_slot = Column(String(32), nullable=False)
    item_id = Column(String(64), nullable=False)
    predicted_demand = Column(Float, nullable=False)
    recommended_qty = Column(Integer, nullable=False)
    critical_ratio = Column(Float, nullable=False)
    overage_cost = Column(Float, nullable=False)
    underage_cost = Column(Float, nullable=False)
    expected_leftover = Column(Float, nullable=False)
    expected_shortage = Column(Float, nullable=False)
    expected_waste_cost = Column(Float, nullable=False)
    expected_lost_sales_cost = Column(Float, nullable=False)
    expected_total_cost = Column(Float, nullable=False)
    explanation = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class OverrideRecord(Base):
    __tablename__ = "overrides"

    id = Column(Integer, primary_key=True, autoincrement=True)
    recommendation_id = Column(Integer, ForeignKey("recommendations.id"), nullable=True)
    target_date = Column(Date, nullable=False)
    meal_slot = Column(String(32), nullable=False)
    item_id = Column(String(64), nullable=False)
    original_recommended_qty = Column(Integer, nullable=False)
    manager_selected_qty = Column(Integer, nullable=False)
    delta_qty = Column(Integer, nullable=False)
    override_reason = Column(Text, nullable=False)
    staff_initials = Column(String(32), nullable=False)
    staff_role = Column(String(64), nullable=False, default="Canteen Manager")
    overridden_at = Column(DateTime, default=datetime.utcnow)


class WasteLogEntry(Base):
    __tablename__ = "waste_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    log_date = Column(Date, nullable=False, default=date.today, index=True)
    meal_slot = Column(String(32), nullable=False)
    item_id = Column(String(64), nullable=False)
    units_prepared = Column(Float, nullable=False)
    units_sold = Column(Float, nullable=False)
    leftover_units = Column(Float, nullable=False)
    disposal_units = Column(Float, nullable=False, default=0.0)
    disposal_reason = Column(String(128), nullable=False, default="Overproduction")
    unit_cost = Column(Float, nullable=False, default=20.0)
    estimated_loss_cost = Column(Float, nullable=False, default=0.0)
    corrective_note = Column(Text, nullable=True)
    recorded_by = Column(String(64), nullable=False, default="Kitchen Supervisor")
    reviewed_by = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ScenarioRecord(Base):
    __tablename__ = "scenarios"

    id = Column(Integer, primary_key=True, autoincrement=True)
    scenario_name = Column(String(128), nullable=False)
    item_id = Column(String(64), nullable=False)
    event_flag = Column(Integer, nullable=False, default=0)
    demand_multiplier = Column(Float, nullable=False, default=1.0)
    shortage_penalty = Column(Float, nullable=False)
    unit_cost = Column(Float, nullable=False)
    selling_price = Column(Float, nullable=False)
    disposal_cost = Column(Float, nullable=False)
    max_batch_size = Column(Integer, nullable=False)
    baseline_qty = Column(Integer, nullable=False)
    new_recommended_qty = Column(Integer, nullable=False)
    expected_total_cost = Column(Float, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class TestResultRecord(Base):
    __tablename__ = "test_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    test_code = Column(String(32), nullable=False)
    test_name = Column(String(128), nullable=False)
    status = Column(String(16), nullable=False)
    observed_evidence = Column(Text, nullable=False)
    executed_at = Column(DateTime, default=datetime.utcnow)


class SurpriseDayRecord(Base):
    __tablename__ = "surprise_days"

    id = Column(Integer, primary_key=True, autoincrement=True)
    surprise_date = Column(Date, nullable=False)
    meal_slot = Column(String(32), nullable=False)
    item_id = Column(String(64), nullable=False)
    expected_demand = Column(Float, nullable=False)
    actual_observed_demand = Column(Float, nullable=False)
    root_cause = Column(Text, nullable=False)
    lesson_learned = Column(Text, nullable=False)
    documented_by = Column(String(64), nullable=False, default="Project Team")
    created_at = Column(DateTime, default=datetime.utcnow)
