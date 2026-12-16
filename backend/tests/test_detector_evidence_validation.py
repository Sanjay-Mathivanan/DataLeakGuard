from types import SimpleNamespace

import pytest

from app.schemas.evidence_schemas import validate_evidence
from app.services.evidence_service import create_evidence_response


VALID_EVIDENCE = [
    (
        "exact_duplicate",
        {
            "hash": "a" * 64,
            "duplicate_count": 2,
            "row_indices": [0, 3],
            "hash_excluded_columns": ["record_ref"],
        },
    ),
    (
        "entity_overlap",
        {
            "entity_column": "cohort_ref",
            "split_column": "fold_marker",
            "entity_value": "group-7",
            "splits": ["development", "holdout"],
            "row_indices": {"development": [0], "holdout": [4]},
        },
    ),
    (
        "entity_overlap",
        {
            "entity_columns": ["site_ref", "member_ref"],
            "entity_values": {"site_ref": "west", "member_ref": "group-7"},
            "split_column": "fold_marker",
            "splits": ["development", "holdout"],
            "row_indices": {"development": [0], "holdout": [4]},
            "classification": "composite_entity_group_crosses_partitions",
            "evidence_strength": "direct_partition_membership",
        },
    ),
    (
        "target_leakage",
        {
            "target_column": "outcome",
            "feature_column": "encoded_outcome",
            "detection": "exact_target_duplicate",
            "matching_rows": 2,
            "total_valid_rows": 2,
        },
    ),
    (
        "temporal_leakage",
        {
            "time_column": "observed_at",
            "split_column": "fold_marker",
            "detection": "temporal_overlap",
            "splits": {
                "train": {
                    "min_time": "2025-01-01T00:00:00",
                    "max_time": "2025-01-03T00:00:00",
                    "valid_rows": 2,
                },
                "test": {
                    "min_time": "2025-01-02T00:00:00",
                    "max_time": "2025-01-04T00:00:00",
                    "valid_rows": 2,
                },
            },
            "invalid_timestamp_rows": 0,
            "missing_split_rows": 0,
        },
    ),
    (
        "train_test_contamination",
        {
            "split_column": "fold_marker",
            "detection": "exact_row_hash_overlap",
            "row_hash": "legacy-hash",
            "splits": ["train", "test"],
            "row_indices": {"train": [0], "test": [4]},
            "column_count": 3,
        },
    ),
]


@pytest.mark.parametrize(("finding_type", "evidence"), VALID_EVIDENCE)
def test_detector_evidence_schemas_accept_current_and_legacy_payloads(
    finding_type, evidence
):
    assert validate_evidence(finding_type, evidence) == (True, [])

    finding = SimpleNamespace(
        id="finding-fixture",
        dataset_id="dataset-fixture",
        finding_type=finding_type,
        severity="high",
        status="open",
        evidence=evidence,
    )
    dataset = SimpleNamespace(
        storage_filename="source.csv",
        file_sha256="0" * 64,
    )
    response = create_evidence_response(finding, dataset)
    assert response.evidence_validation == {
        "status": "valid",
        "schema_version": 1,
        "errors": [],
    }
    assert response.detector_evidence == evidence


def test_malformed_detector_evidence_is_reported_without_echoing_values():
    evidence = {
        "hash": "sensitive-dataset-value",
        "duplicate_count": 4,
    }
    is_valid, errors = validate_evidence("exact_duplicate", evidence)

    assert is_valid is False
    assert errors
    assert all("sensitive-dataset-value" not in error for error in errors)

    finding = SimpleNamespace(
        id="finding-invalid",
        dataset_id="dataset-fixture",
        finding_type="exact_duplicate",
        severity="medium",
        status="open",
        evidence=evidence,
    )
    response = create_evidence_response(finding, SimpleNamespace())
    assert response.evidence_validation["status"] == "invalid"
    assert response.evidence_validation["errors"] == errors


def test_unknown_historical_finding_type_is_not_mislabeled_valid():
    finding = SimpleNamespace(
        id="finding-legacy",
        dataset_id="dataset-fixture",
        finding_type="legacy_detector",
        severity="low",
        status="open",
        evidence={"opaque": "preserved"},
    )
    response = create_evidence_response(finding, SimpleNamespace())

    assert response.evidence_validation["status"] == "not_applicable"
    assert response.detector_evidence == {"opaque": "preserved"}


def test_five_detector_api_evidence_is_validated_without_mutating_findings(
    client, test_db
):
    csv_content = (
        "record_ref,group_ref,outcome,outcome_copy,observed_at,value,partition_tag\n"
        "same,g1,0,0,2025-01-01,a,train\n"
        "same,g1,0,0,2025-01-01,a,test\n"
        "r3,g2,1,1,2025-01-03,b,train\n"
        "r4,g3,1,1,2025-01-04,c,test\n"
    )
    upload = client.post(
        "/api/v1/datasets",
        data={
            "name": "five detector evidence fixture",
            "type": "tabular",
            "format": "CSV",
            "description": "Disposable detector evidence integration fixture",
        },
        files={"file": ("detectors.csv", csv_content.encode(), "text/csv")},
    )
    assert upload.status_code == 201, upload.text
    dataset_id = upload.json()["id"]
    analysis = client.post(
        f"/api/v1/datasets/{dataset_id}/analyze/leakage",
        params={
            "target_column": "outcome",
            "entity_column": "group_ref",
            "time_column": "observed_at",
            "split_column": "partition_tag",
            "split_strategy": "existing",
            "temporal_objective": "future_prediction",
        },
    )
    assert analysis.status_code == 200, analysis.text
    finding_by_type = {}
    for finding in analysis.json()["findings"]:
        finding_by_type.setdefault(finding["finding_type"], finding)
    assert set(finding_by_type) == {
        "exact_duplicate",
        "entity_overlap",
        "target_leakage",
        "temporal_leakage",
        "train_test_contamination",
    }

    for finding in finding_by_type.values():
        response = client.get(
            f"/api/v1/findings/{finding['id']}/evidence"
        )
        assert response.status_code == 200, response.text
        evidence = response.json()
        assert evidence["detector_evidence"] == finding["evidence"]
        assert evidence["evidence_validation"] == {
            "status": "valid",
            "schema_version": 1,
            "errors": [],
        }
