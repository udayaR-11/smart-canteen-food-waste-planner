"""ReportLab PDF report generators driven strictly by live database, dataset, and model outputs."""
from __future__ import annotations
from datetime import datetime
from pathlib import Path
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from config import PROJECT_CODE, PROJECT_NAME, REPORTS_DIR
from database.models import ModelRun, OverrideRecord, SurpriseDayRecord, TestResultRecord, WasteLogEntry
from services.dataset_service import compute_dataset_comparison_table


def _styles():
    base = getSampleStyleSheet()
    title = ParagraphStyle(
        "CanteenTitle",
        parent=base["Title"],
        textColor=colors.HexColor("#0F3D32"),
        fontSize=20,
        leading=24,
        spaceAfter=8,
    )
    h1 = ParagraphStyle(
        "CanteenH1",
        parent=base["Heading1"],
        textColor=colors.HexColor("#432F2E"),
        fontSize=13,
        leading=16,
        spaceBefore=10,
        spaceAfter=4,
    )
    body = ParagraphStyle(
        "CanteenBody",
        parent=base["BodyText"],
        textColor=colors.HexColor("#2C2423"),
        fontSize=9.5,
        leading=13,
        spaceAfter=5,
    )
    badge = ParagraphStyle(
        "DraftBadge",
        parent=base["Normal"],
        textColor=colors.HexColor("#C8463D"),
        fontSize=9,
        leading=11,
        spaceAfter=8,
    )
    return title, h1, body, badge


def _styled_table(data: list[list[str]], col_widths=None) -> Table:
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F3D32")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#FBF6E9"), colors.white]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C4DAE8")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return tbl


def generate_srs_pdf() -> Path:
    """Generate SRS.pdf reflecting the official ML-05 specification and implemented schema."""
    out_path = REPORTS_DIR / "SRS.pdf"
    doc = SimpleDocTemplate(str(out_path), pagesize=A4, leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40)
    title, h1, body, badge = _styles()
    story = [
        Paragraph(f"{PROJECT_CODE} — {PROJECT_NAME}", title),
        Paragraph("SOFTWARE REQUIREMENTS SPECIFICATION (DRAFT — Pending Mentor Verification)", badge),
        Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Team/Student ID: ________________ | Mentor: ________________", body),
        Spacer(1, 6),
        Paragraph("1. Problem Statement & Scope", h1),
        Paragraph(
            "How much of each menu item should a campus canteen prepare to reduce food waste without causing frequent stock-outs? "
            "Scope covers demand forecasting for upcoming canteen services and cost-aware preparation quantity recommendations under unit cost, "
            "shelf-life, and shortage penalty assumptions. Automated food-safety judgments are explicitly excluded.",
            body,
        ),
        Paragraph("2. Functional & Non-Functional Requirements", h1),
        _styled_table(
            [
                ["ID", "Requirement", "Implementation Module"],
                ["FR-01", "Check prepared = sold + leftover when no other disposal is documented.", "services/validation_service.py"],
                ["FR-02", "Build seasonal/rolling baseline and candidate ML demand models.", "ml/baselines.py & ml/pipeline.py"],
                ["FR-03", "Estimate safe quantity rules and document stock-out censoring.", "services/censoring_service.py"],
                ["FR-04", "Simulate waste cost and lost-sales cost under three policies.", "services/decision_service.py"],
                ["FR-05", "Present per-item uncertainty (P10–P90) and manager override.", "ui/pages/p08_recommendations.py & p12_override.py"],
                ["NFR-01", "Never optimize costs by ignoring food-safety or shelf-life limits.", "Single-service cap & max_batch_size"],
                ["NFR-02", "Declare costs, assumptions, and horizon on every savings estimate.", "Decision Analytics & Scenario Simulator"],
                ["NFR-03", "Allow manual correction of unusual closure days with audit trail.", "corrections table & validation page"],
            ],
            col_widths=[55, 290, 170],
        ),
        Paragraph("3. Acceptance Test Specification", h1),
        _styled_table(
            [
                ["Case", "Condition", "Expected Evidence"],
                ["AT-01", "A best-selling item sells out early", "Observed sales preserved; censored_flag=1; estimated_demand >= units_sold."],
                ["AT-02", "One planned event is cancelled", "Forecast and prep recommendation respond to changed event_flag."],
                ["AT-03", "Mentor increases shortage penalty", "Critical ratio and recommended quantity shift with expected cost trade-off."],
            ],
            col_widths=[55, 190, 270],
        ),
    ]
    doc.build(story)
    return out_path


def generate_testing_report_pdf(db: Session) -> Path:
    """Generate TESTING_REPORT.pdf from actual recorded test_results rows in SQLite."""
    out_path = REPORTS_DIR / "TESTING_REPORT.pdf"
    doc = SimpleDocTemplate(str(out_path), pagesize=A4, leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40)
    title, h1, body, badge = _styles()
    rows = db.query(TestResultRecord).order_by(TestResultRecord.id.asc()).all()

    story = [
        Paragraph(f"{PROJECT_CODE} — Acceptance & Edge-Case Testing Report", title),
        Paragraph("STATUS: DRAFT — Evidence Captured From Automated Test Suite", badge),
        Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Total Recorded Tests: {len(rows)}", body),
        Paragraph("Executed Test Results", h1),
    ]
    if rows:
        tbl_data = [["Code", "Test Name", "Status", "Observed Evidence"]]
        for r in rows:
            tbl_data.append([r.test_code, r.test_name, r.status, Paragraph(r.observed_evidence, body)])
        story.append(_styled_table(tbl_data, col_widths=[55, 125, 45, 290]))
    else:
        story.append(Paragraph("No test results recorded yet. Run the acceptance test suite from Reports & Testing.", body))
    doc.build(story)
    return out_path


def generate_model_evaluation_pdf(db: Session) -> Path:
    """Generate MODEL_EVALUATION_REPORT.pdf from actual model_runs in SQLite."""
    out_path = REPORTS_DIR / "MODEL_EVALUATION_REPORT.pdf"
    doc = SimpleDocTemplate(str(out_path), pagesize=A4, leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40)
    title, h1, body, badge = _styles()
    runs = db.query(ModelRun).order_by(ModelRun.trained_at.desc()).all()

    story = [
        Paragraph(f"{PROJECT_CODE} — Model Evaluation Report", title),
        Paragraph("STATUS: DRAFT — Actual Chronological Validation & Test Metrics", badge),
        Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", body),
        Paragraph("Trained Model Runs (Chronological 70/15/15 Split)", h1),
    ]
    if runs:
        tbl = [["Dataset", "Selected Model", "Val MAE", "Test MAE", "Base MAE", "ML Won?"]]
        for r in runs[:10]:
            tbl.append([
                r.dataset_name[:28],
                r.selected_model[:22],
                f"{r.val_mae:.2f}",
                f"{r.test_mae:.2f}",
                f"{r.baseline_test_mae:.2f}",
                "Yes" if r.ml_outperformed_baseline else "No (Baseline)",
            ])
        story.append(_styled_table(tbl, col_widths=[125, 115, 55, 55, 60, 75]))
    else:
        story.append(Paragraph("No model runs recorded yet. Train a model on the Demand Prediction page.", body))
    doc.build(story)
    return out_path


def generate_final_report_pdf(db: Session) -> Path:
    """Generate 8-section Final_Report.pdf following the official ML-05 PDF specification."""
    out_path = REPORTS_DIR / "Final_Report.pdf"
    doc = SimpleDocTemplate(str(out_path), pagesize=A4, leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40)
    title, h1, body, badge = _styles()

    runs = db.query(ModelRun).order_by(ModelRun.trained_at.desc()).all()
    latest_run = runs[0] if runs else None
    tests = db.query(TestResultRecord).all()
    surprises = db.query(SurpriseDayRecord).all()
    overrides_cnt = db.query(OverrideRecord).count()
    waste_cnt = db.query(WasteLogEntry).count()
    comp_df = compute_dataset_comparison_table()

    story = [
        Paragraph(f"{PROJECT_CODE} — {PROJECT_NAME}: Final Report", title),
        Paragraph("STATUS: DRAFT — Pending Mentor Checkpoint Approvals (CP-1 to CP-5)", badge),
        Paragraph(
            "Student / Team ID: ________________ | Mentor: ________________ | Date: ________________",
            body,
        ),
        Paragraph("1. Cover & Abstract", h1),
        Paragraph(
            "Campus canteens face daily demand volatility across weekdays, weekends, academic exams, weather shifts, and student events. "
            "Over-preparation directly produces perishable food waste and disposal costs, whereas under-preparation causes early stock-outs and student dissatisfaction. "
            "The Smart Canteen Food Waste Planner (ML-05) addresses this using an end-to-end Streamlit, SQLite, Scikit-learn, and Newsvendor decision analytics pipeline. "
            "The system enforces inventory reconciliation (Prepared = Sold + Leftover + Documented Disposal), detects and estimates right-censored demand on early sell-out days without altering raw sales, "
            "trains chronological demand models (Ridge, Random Forest, HistGradientBoosting) benchmarked against rolling and matching-weekday baselines, and computes cost-aware preparation quantities using validation residual quantiles. "
            "All predictions, uncertainty intervals, three-policy simulations, daily waste logs, and manager overrides are stored persistently for review.",
            body,
        ),
        Paragraph("2. Problem & Objectives", h1),
        Paragraph(
            "Primary Question: How much of each menu item should a campus canteen prepare to reduce food waste without causing frequent stock-outs? "
            "Objectives FR-01 through FR-05 cover reconciliation checks, baseline vs ML forecasting, censored demand estimation, three-policy cost simulation, per-item uncertainty, and manager override auditing. "
            "Exclusions: No automated food-safety judgments or expired-food reuse recommendations.",
            body,
        ),
        Paragraph("3. Literature & Sources", h1),
        Paragraph(
            "1. Arrow, K. J., Harris, T., & Marschak, J. (1951). Optimal Inventory Policy (Newsvendor Critical Ratio framework). Econometrica.<br/>"
            "2. BreadBasket_DMS Bakery POS Transaction Dataset (CC0: Public Domain) — https://github.com/prasertcbs/basic-dataset/blob/master/BreadBasket_DMS.csv.<br/>"
            "3. Brooklyn Restaurant Sales & Weather Dataset (MIT License) — https://github.com/maks-p/restaurant_sales_forecasting.<br/>"
            "4. Synthetic Campus Canteen Datasets (3, 6, and 12 months) — transparently generated locally with explicit synthetic labels.",
            body,
        ),
        Paragraph("4. Data & Exploratory Data Analysis", h1),
    ]

    if not comp_df.empty:
        ds_tbl = [["Dataset", "Type", "Duration", "Records", "Items", "Waste %"]]
        for _, r in comp_df.iterrows():
            ds_tbl.append([
                str(r["Dataset Name"])[:34],
                str(r["Type"]),
                f"{r['Duration (Days)']}d",
                str(r["Total Records"]),
                str(r["Food Items"]),
                str(r["Food Waste %"]),
            ])
        story.append(_styled_table(ds_tbl, col_widths=[175, 65, 50, 55, 45, 110]))
    story.append(Spacer(1, 6))

    story.append(Paragraph("5. Design & Methods", h1))
    story.append(
        Paragraph(
            "Architecture: Modular Streamlit multipage frontend (14 pages) -> Backend services (Validation, Censoring, Decision Analytics, Audit Logs) -> "
            "Chronological ML Pipeline (70% train / 15% validation / 15% test with strictly shifted lag/rolling features) -> SQLite (14 tables via SQLAlchemy) + Joblib artifacts.",
            body,
        )
    )

    story.append(Paragraph("6. Results & Experiments", h1))
    if latest_run:
        story.append(
            Paragraph(
                f"Latest Run ({latest_run.dataset_name}): Selected={latest_run.selected_model} | "
                f"Val MAE={latest_run.val_mae:.2f}, Test MAE={latest_run.test_mae:.2f}, Test RMSE={latest_run.test_rmse:.2f} | "
                f"Baseline Test MAE={latest_run.baseline_test_mae:.2f} | ML Outperformed Baseline={latest_run.ml_outperformed_baseline}.",
                body,
            )
        )
    else:
        story.append(Paragraph("No trained model run recorded in database at report generation time.", body))

    if tests:
        t_tbl = [["Test Code", "Name", "Status", "Evidence"]]
        for t in tests[:9]:
            t_tbl.append([t.test_code, t.test_name[:28], t.status, Paragraph(t.observed_evidence[:160], body)])
        story.append(_styled_table(t_tbl, col_widths=[55, 125, 45, 290]))

    story.append(Paragraph("7. Safety, Limitations & Surprise Day", h1))
    if surprises:
        s = surprises[0]
        story.append(
            Paragraph(
                f"Documented Surprise Day ({s.surprise_date}, {s.item_id} {s.meal_slot}): Expected {s.expected_demand:.0f} vs Actual {s.actual_observed_demand:.0f}. "
                f"Root Cause: {s.root_cause} Lesson: {s.lesson_learned}",
                body,
            )
        )
    story.append(
        Paragraph(
            "Limitations: Real public POS datasets lack prepared/leftover columns so waste percentages are marked N/A for POS sources. "
            "Perishable shelf-life constraints prevent multi-day carryover. All cost savings depend on declared unit cost, disposal cost, and shortage penalty assumptions.",
            body,
        )
    )

    story.append(Paragraph("8. Conclusion & Appendix", h1))
    story.append(
        Paragraph(
            f"Current Database Activity: {waste_cnt} manual waste log entries, {overrides_cnt} manager overrides, {len(runs)} model runs, {len(tests)} test records. "
            "Checkpoints CP-1 [ ], CP-2 [ ], CP-3 [ ], CP-4 [ ], CP-5 [ ] pending mentor sign-off.",
            body,
        )
    )

    doc.build(story)
    return out_path
