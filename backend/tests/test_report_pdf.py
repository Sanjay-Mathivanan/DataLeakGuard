import re

import pytest

from app.services.workflow_service import report_pdf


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
    assert b"dataset.row_count: 17" in pdf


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

