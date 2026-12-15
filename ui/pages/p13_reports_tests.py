"""Page 13: Acceptance Testing (AT-01, AT-02, AT-03, Edge Cases) & PDF Report Generation."""
from __future__ import annotations
from pathlib import Path
import pandas as pd
import streamlit as st
from config import PALETTE, REPORTS_DIR
from database.db import get_session
from database.models import TestResultRecord
from services.report_service import (
    generate_final_report_pdf,
    generate_model_evaluation_pdf,
    generate_srs_pdf,
    generate_testing_report_pdf,
)
from services.test_suite_service import run_all_acceptance_and_edge_tests
from ui.styles import render_callout, render_kpi_card, render_page_header


def render(ctx: dict) -> None:
    render_page_header(
        "Acceptance Testing & Evidence-Based PDF Reports",
        "Execute AT-01 (Early Sell-Out), AT-02 (Event Cancellation), AT-03 (Shortage Penalty), edge-case checks, and generate ReportLab PDFs from live outputs.",
        badge="Task T5 • Mandatory Artifacts",
    )

    st.markdown("### 1. Mandatory Acceptance & Edge-Case Test Runner")
    if st.button("Run All Acceptance & Edge-Case Tests (AT-01 to AT-03 + EDGE-01 to EDGE-06)"):
        with st.spinner("Executing real automated acceptance & edge-case tests..."):
            with get_session() as db:
                run_results = run_all_acceptance_and_edge_tests(db)
        passed = sum(1 for r in run_results if r["status"] == "PASS")
        st.success(f"Executed {len(run_results)} tests: {passed}/{len(run_results)} PASSED and saved to SQLite (`test_results`).")

    with get_session() as db:
        rows = db.query(TestResultRecord).order_by(TestResultRecord.id.asc()).all()
        test_df = pd.DataFrame(
            [
                {
                    "Code": r.test_code,
                    "Test Name": r.test_name,
                    "Status": r.status,
                    "Observed Evidence": r.observed_evidence,
                    "Executed At": r.executed_at,
                }
                for r in rows
            ]
        )

    if not test_df.empty:
        pass_cnt = int((test_df["Status"] == "PASS").sum())
        k1, k2, k3 = st.columns(3)
        with k1:
            render_kpi_card("Tests Executed", f"{len(test_df)}", "Persisted in SQLite", PALETTE["forest_green"])
        with k2:
            render_kpi_card("Passed", f"{pass_cnt}", f"{pass_cnt}/{len(test_df)} passing", PALETTE["leaf_green"])
        with k3:
            fail_cnt = len(test_df) - pass_cnt
            render_kpi_card("Failed", f"{fail_cnt}", "Zero fabricated results", PALETTE["tomato_red"] if fail_cnt > 0 else PALETTE["powder_blue"])
        st.dataframe(test_df, use_container_width=True, hide_index=True)
    else:
        st.info("Click the button above to execute and record all acceptance tests.")

    st.divider()
    st.markdown("### 2. Evidence-Based PDF Report Generation (ReportLab)")
    render_callout(
        "Honest DRAFT Attribution",
        "All PDF reports are generated dynamically from live SQLite metrics, dataset manifests, and test logs. Unverified fields (Team ID, Mentor Name, Checkpoint Sign-Off) are marked DRAFT / blank until mentor verification.",
        bg=PALETTE["butter_yellow"],
        border=PALETTE["subtle_gold"],
    )

    if st.button("Generate All 4 Official PDF Reports Now"):
        with get_session() as db:
            p_srs = generate_srs_pdf()
            p_test = generate_testing_report_pdf(db)
            p_eval = generate_model_evaluation_pdf(db)
            p_final = generate_final_report_pdf(db)
        st.success(f"Generated PDFs in `{REPORTS_DIR}`: {p_srs.name}, {p_final.name}, {p_test.name}, {p_eval.name}")

    pdf_specs = [
        ("SRS.pdf", "Software Requirements Specification (PDF)"),
        ("Final_Report.pdf", "8-Section Final Project Report (PDF)"),
        ("TESTING_REPORT.pdf", "Acceptance & Edge-Case Testing Report (PDF)"),
        ("MODEL_EVALUATION_REPORT.pdf", "Chronological Model Evaluation Report (PDF)"),
    ]
    cols = st.columns(4)
    for col, (fname, label) in zip(cols, pdf_specs):
        fpath = REPORTS_DIR / fname
        with col:
            if fpath.exists():
                st.download_button(
                    f"Download {fname}",
                    data=fpath.read_bytes(),
                    file_name=fname,
                    mime="application/pdf",
                    use_container_width=True,
                )
                st.caption(f"{label} ({fpath.stat().st_size // 1024} KB)")
            else:
                st.caption(f"{fname} not generated yet.")
