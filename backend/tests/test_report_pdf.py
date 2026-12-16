import re

import pytest

from app.services.workflow_service import (
    _render_report_html_value,
    report_csv,
    report_html,
    report_pdf,
    report_presentation_model,
)


def test_report_exports_escape_unsafe_labels_and_preserve_numeric_values():
    payload = {
        "dataset_reports": [{
            "partition_analysis": {
                "features": {
                    "<script>alert(1)</script>": {
                        "categories": ["=CMD()", "line\nbreak", "β"],
                        "numeric_delta": -0.3,
                    }
                }
            }
        }]
    }

    html = _render_report_html_value("<script>alert('synthetic')</script>", "label")
    csv = report_csv(payload).decode("utf-8")

    assert "<script>" not in html
    assert "&lt;script&gt;alert(&#x27;synthetic&#x27;)&lt;/script&gt;" in html
    assert "'=CMD()" in csv
    assert "-0.3" in csv


def _assert_pdf_xref_and_objects(pdf: bytes) -> None:
    assert pdf.startswith(b"%PDF-1.4\n")
    assert pdf.endswith(b"%%EOF\n")
    assert b"/Type /Catalog" in pdf
    assert b"/Type /Pages" in pdf
    assert re.search(rb"/Type /Page\b", pdf)

    startxref_match = re.search(rb"startxref\n(\d+)\n%%EOF", pdf)
    assert startxref_match is not None
    xref_offset = int(startxref_match.group(1))
    assert pdf[xref_offset:].startswith(b"xref\n")

    xref_match = re.search(
        rb"xref\n0 (\d+)\n(.*?)trailer\n",
        pdf[xref_offset:],
        flags=re.DOTALL,
    )
    assert xref_match is not None
    object_count = int(xref_match.group(1))
    entries = xref_match.group(2).splitlines()
    assert len(entries) == object_count
    for object_number, entry in enumerate(entries[1:], start=1):
        assert entry.endswith(b" n ")
        object_offset = int(entry[:10])
        assert pdf[object_offset:].startswith(
            f"{object_number} 0 obj\n".encode("ascii")
        )


def test_report_pdf_contains_persisted_content_and_valid_cross_references():
    pdf = report_pdf(
        "Audit report (verified)",
        {
            "generated_at": "2026-12-01T10:00:00Z",
            "dataset": {"row_count": 17, "name": "fixture"},
        },
    )

    _assert_pdf_xref_and_objects(pdf)
    assert b"Audit report \\(verified\\)" in pdf
    assert b"Dataset row count" in pdf
    assert b"(17) Tj" in pdf


@pytest.mark.parametrize(
    ("title", "payload"),
    [
        ("Empty report", {}),
        ("Missing report payload", None),
        (None, []),
    ],
)
def test_report_pdf_handles_missing_or_incomplete_persisted_content(title, payload):
    pdf = report_pdf(title, payload)

    _assert_pdf_xref_and_objects(pdf)
    assert b"No persisted report content is available." in pdf
    assert b"Generated: Unavailable" in pdf


def test_report_pdf_is_sectioned_paginated_and_privacy_safe():
    from app.services.workflow_service import privacy_safe_report_copy

    payload = {
        "report_id": "report-synthetic",
        "generated_at": "2026-12-08T00:00:00+00:00",
        "report_status": "generated",
        "evidence_status": "partial",
        "scope": {"dataset_id": "dataset-synthetic", "repair_operation_id": "repair-synthetic"},
        "assurance_conclusion": {"status": "not_assessed", "reason": "Evidence snapshot only."},
        "dataset_reports": [{
            "dataset": {"id": "dataset-synthetic", "name": "Cohort Δ"},
            "phase7_evidence": {
                "impact_analysis": {
                    "rows": {"retention_rate": {"value": 0.952381, "status": "measured"}},
                    "findings": {"verified_resolved": {"value": 0, "status": "measured"}},
                },
            },
            "leakage": {"findings": [{"description": "PDF_PRIVACY_CANARY"}]},
            "distribution_analysis": {
                "status": "available",
                "features": {
                    "segment": {
                        "categories": [
                            {
                                "category": "DIST_SHIFT_CATEGORY_PRIVACY_CANARY",
                                "reference_count": 1,
                                "comparison_count": 0,
                            }
                        ],
                        "unseen_in_reference": ["DIST_SHIFT_UNSEEN_PRIVACY_CANARY"],
                    }
                },
            },
        }],
        "evaluation_comparison": {
            "compatibility": {"status": "DESCRIPTIVE_ONLY", "reasons": ["Population differs."]},
        },
    }
    safe_payload = privacy_safe_report_copy(payload)
    assert "DIST_SHIFT_CATEGORY_PRIVACY_CANARY" not in str(safe_payload)
    assert "DIST_SHIFT_UNSEEN_PRIVACY_CANARY" not in str(safe_payload)
    pdf = report_pdf("Synthetic assurance report", safe_payload)
    _assert_pdf_xref_and_objects(pdf)
    assert b"PDF_PRIVACY_CANARY" not in pdf
    assert b"DIST_SHIFT_CATEGORY_PRIVACY_CANARY" not in pdf
    assert b"DIST_SHIFT_UNSEEN_PRIVACY_CANARY" not in pdf
    assert b"Executive summary" in pdf
    assert b"Dataset quality" in pdf or b"Remediation and dataset quality" in pdf
    assert b"Scientific comparison qualification" in pdf
    assert b"95.2%" in pdf
    assert b"Cohort [U+0394]" in pdf
    assert b"Page 1 of " in pdf


def test_report_pdf_summarizes_large_evaluation_history_with_explicit_omission_note():
    payload = {
        "report_id": "report-bounded-history",
        "model_evaluation_evidence": [{
            "dataset_id": "dataset-synthetic",
            "evaluations": [
                {
                    "evaluation_id": f"evaluation-{index}",
                    "evaluation_origin": "locally_executed",
                    "evaluated_samples": 12,
                    "metrics": {"accuracy": 0.75},
                }
                for index in range(50)
            ],
        }],
    }
    pdf = report_pdf("Bounded evidence report", payload)

    _assert_pdf_xref_and_objects(pdf)
    assert b"45 evaluation summaries" in pdf
    assert len(re.findall(rb"/Type /Page\b", pdf)) <= 3


def test_report_pdf_compacts_metric_status_and_repeats_section_heading_on_continuation():
    metrics = {
        f"quality_metric_{index}": {
            "value": index,
            "status": "verified",
            "reason": "Aggregate fixture evidence",
        }
        for index in range(55)
    }
    metrics["retention_rate"] = {
        "value": 0.952381,
        "status": "verified",
        "reason": "Matched artifact lineage",
    }
    pdf = report_pdf(
        "Compact metric report",
        {
            "report_id": "report-compact",
            "dataset_reports": [{
                "dataset": {"id": "dataset-compact"},
                "phase7_evidence": {
                    "impact_analysis": {"rows": metrics},
                },
            }],
        },
    )

    _assert_pdf_xref_and_objects(pdf)
    assert b"(Remediation rows retention rate) Tj" in pdf
    assert b"(95.2% [Verified]; Reason: Matched artifact lineage) Tj" in pdf
    assert b"retention rate value" not in pdf
    assert b"retention rate status" not in pdf
    assert b"(Remediation and dataset quality \\(continued\\)) Tj" in pdf


def test_html_report_uses_shared_semantic_presentation_and_escapes_untrusted_values():
    payload = {
        "report_id": "report-html-fixture",
        "generated_at": "2026-12-09T00:00:00+00:00",
        "report_status": "generated",
        "evidence_status": "partial",
        "scope": {"dataset_id": "dataset-fixture", "comparison_mode": "verified_matched_record"},
        "assurance_conclusion": {
            "status": "not_assessed",
            "reason": "Observed differences do not establish causality.",
        },
        "datasets": [{"id": "dataset-fixture", "name": "<script>alert(1)</script>"}],
        "dataset_reports": [{
            "dataset": {"id": "dataset-fixture", "name": "Synthetic cohort"},
            "phase7_evidence": {
                "impact_analysis": {
                    "rows": {"retention_rate": {"value": 0.952381, "status": "measured"}},
                    "findings": {"verified_resolved": {"value": 0, "status": "measured"}},
                    "partition_impact": {"status": "unavailable", "reason": "No partition configured."},
                },
                "leakage_verification": {
                    "execution_status": "completed",
                    "detectors": {"exact_duplicate": {"repaired_scan_count": {
                        "value": 0, "status": "measured",
                    }}},
                },
            },
        }],
        "evaluation_comparison": {
            "compatibility": {"status": "MATCHED_COMPARISON_UNAVAILABLE"},
            "comparison": {"comparison_mode": "verified_matched_record"},
        },
    }
    model = report_presentation_model("Synthetic report", payload)
    assert model["summary"]["compatibility_status"] == "MATCHED_COMPARISON_UNAVAILABLE"
    assert any(section["id"] == "leakage-1" for section in model["sections"])
    assert any(section.get("technical") for section in model["sections"])

    rendered = report_html("Synthetic report", payload)
    assert "<!doctype html>" in rendered
    assert "<nav aria-label='Report sections'>" in rendered
    assert "<h1>Synthetic report</h1>" in rendered
    assert "95.2%" in rendered
    assert "MATCHED_COMPARISON_UNAVAILABLE" in rendered
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in rendered
    assert "<script>alert(1)</script>" not in rendered
    assert "<details id='technical-appendix'>" in rendered

