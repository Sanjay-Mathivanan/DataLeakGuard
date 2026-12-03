import hashlib
import io

import pandas as pd
import pytest
from fastapi import status

from app.db import models
import app.db.session
from app.utils.file_storage import ORIGINAL_DIR, PROCESSED_DIR


SPLIT_CSV = (
    "id,patient_id,value,target,event_time,partition\n"
    "1,p1,same,A,2020-01-01,train\n"
    "2,p1,same,A,2020-01-01,test\n"
    "3,p2,blue,B,2020-01-02,train\n"
    "4,p3,green,B,2021-01-02,test\n"
)


def upload_dataset(client, csv_content: str = SPLIT_CSV) -> dict:
    response = client.post(
        "/api/v1/datasets",
        data={
            "name": "split strategy fixture",
            "type": "tabular",
            "format": "CSV",
            "description": "isolated split-strategy test input",
        },
        files={"file": ("split.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == status.HTTP_201_CREATED, response.text
    return response.json()


def test_existing_split_analysis_validates_and_reports_contamination(client, test_db):
    dataset = upload_dataset(client)
    source_path = ORIGINAL_DIR / dataset["storage_filename"]
    source_before = source_path.read_bytes()
    response = client.post(
        f"/api/v1/datasets/{dataset['id']}/analyze/leakage",
        params={
            "split_strategy": "existing",
            "split_column": "partition",
            "entity_column": "patient_id",
            "target_column": "target",
            "time_column": "event_time",
            "contamination_key_columns": [
                "patient_id",
                "value",
                "target",
                "event_time",
            ],
        },
    )
    assert response.status_code == status.HTTP_200_OK, response.text
    result = response.json()
    assert result["split_strategy"] == "existing"
    assert result["split_configuration"]["source"] == "user_confirmed_dataset_column"
    assert result["split_configuration"]["split_row_counts"] == {
        "train": 2,
        "test": 2,
    }
    assert result["skipped_detectors"] == []
    assert source_path.read_bytes() == source_before
    assert "train_test_contamination" in {
        finding["finding_type"] for finding in result["findings"]
    }

    db = app.db.session.TestingSessionLocal()
    try:
        saved_dataset = db.query(models.Dataset).filter_by(id=dataset["id"]).one()
        assert saved_dataset.profile["split_strategy"]["strategy"] == "existing"
        event = (
            db.query(models.AuditEvent)
            .filter_by(dataset_id=dataset["id"], event_type="analysis")
            .order_by(models.AuditEvent.created_at.desc())
            .first()
        )
        assert event.details["split_strategy"]["split_column"] == "partition"
    finally:
        db.close()


def test_existing_split_rejects_missing_or_incomplete_split(client, test_db):
    dataset = upload_dataset(
        client,
        "id,value,partition\n1,a,train\n2,b,\n3,c,test\n",
    )
    missing = client.post(
        f"/api/v1/datasets/{dataset['id']}/analyze/leakage",
        params={"split_strategy": "existing", "split_column": "absent"},
    )
    assert missing.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert "does not exist" in missing.json()["detail"]

    incomplete = client.post(
        f"/api/v1/datasets/{dataset['id']}/analyze/leakage",
        params={"split_strategy": "existing", "split_column": "partition"},
    )
    assert incomplete.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert "missing or blank rows" in incomplete.json()["detail"]

    case_only = upload_dataset(
        client,
        "id,value,partition\n1,a,train\n2,b,TRAIN\n",
    )
    normalized = client.post(
        f"/api/v1/datasets/{case_only['id']}/analyze/leakage",
        params={"split_strategy": "existing", "split_column": "partition"},
    )
    assert normalized.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert "at least two non-empty split groups" in normalized.json()["detail"]


def test_generate_split_is_deterministic_separate_and_audited(client, test_db):
    dataset = upload_dataset(client)
    source_path = ORIGINAL_DIR / dataset["storage_filename"]
    source_before = source_path.read_bytes()
    source_digest = hashlib.sha256(source_before).hexdigest()
    body = {"test_ratio": 0.25, "random_seed": 817}

    first = client.post(
        f"/api/v1/datasets/{dataset['id']}/split-strategies/generate",
        json=body,
    )
    assert first.status_code == status.HTTP_201_CREATED, first.text
    first_result = first.json()
    assert first_result["status"] == "completed"
    assert first_result["algorithm"] == "sha256_seeded_row_order_v1"
    assert first_result["input_file_sha256"] == source_digest
    assert first_result["split_row_counts"] == {"train": 3, "test": 1}
    output_path = PROCESSED_DIR / first_result["output_filename"]
    output_bytes = output_path.read_bytes()
    assert first_result["output_file_sha256"] == hashlib.sha256(output_bytes).hexdigest()
    assert first_result["output_file_sha256"] != source_digest
    split_frame = pd.read_csv(io.BytesIO(output_bytes), dtype=str)
    assert len(split_frame) == 4
    assert first_result["split_column"] in split_frame.columns
    assert source_path.read_bytes() == source_before

    second = client.post(
        f"/api/v1/datasets/{dataset['id']}/split-strategies/generate",
        json=body,
    )
    assert second.status_code == status.HTTP_201_CREATED, second.text
    second_result = second.json()
    assert second_result["id"] == first_result["id"]
    assert second_result["output_file_sha256"] == first_result["output_file_sha256"]
    assert second_result["reused"] is True
    assert len(list(PROCESSED_DIR.iterdir())) == 1

    history = client.get(f"/api/v1/datasets/{dataset['id']}/history")
    assert history.status_code == status.HTTP_200_OK
    assert any(
        row["event_type"] == "split_generation"
        and row["operation_id"] == first_result["id"]
        for row in history.json()
    )


def test_group_aware_split_preserves_composite_groups_and_original_source(client, test_db):
    csv_content = (
        "zone marker,cohort reference,measurement\n"
        "north,cluster:1,1\n"
        "north,cluster:1,2\n"
        "north,cluster:1,3\n"
        "north,cluster:1,4\n"
        "north|east,cluster:2,5\n"
        "north|east,cluster:2,6\n"
        "north|east,cluster:2,7\n"
        "north, east|cluster:2,8\n"
        "north, east|cluster:2,9\n"
        "south,cluster:4,10\n"
    )
    dataset = upload_dataset(client, csv_content)
    source_path = ORIGINAL_DIR / dataset["storage_filename"]
    source_before = source_path.read_bytes()
    request_body = {
        "test_ratio": 0.3,
        "random_seed": 211,
        "group_columns": ["zone marker", "cohort reference"],
    }

    first = client.post(
        f"/api/v1/datasets/{dataset['id']}/split-strategies/generate",
        json=request_body,
    )
    assert first.status_code == status.HTTP_201_CREATED, first.text
    result = first.json()
    assert result["group_aware"] is True
    assert result["group_columns"] == request_body["group_columns"]
    assert result["group_count"] == 4
    assert 1 <= result["test_group_count"] < result["group_count"]
    assert result["algorithm"] == "sha256_seeded_group_order_v1"
    assert source_path.read_bytes() == source_before

    output_path = PROCESSED_DIR / result["output_filename"]
    output = pd.read_csv(output_path, dtype=str)
    group_partitions = output.groupby(
        request_body["group_columns"], dropna=False
    )[result["split_column"]].nunique()
    assert group_partitions.max() == 1
    assert result["split_row_counts"] == {
        "train": int((output[result["split_column"]] == "train").sum()),
        "test": int((output[result["split_column"]] == "test").sum()),
    }

    repeated = client.post(
        f"/api/v1/datasets/{dataset['id']}/split-strategies/generate",
        json=request_body,
    )
    assert repeated.status_code == status.HTTP_201_CREATED, repeated.text
    assert repeated.json()["id"] == result["id"]
    assert repeated.json()["reused"] is True

    analyzed = client.post(
        f"/api/v1/datasets/{dataset['id']}/analyze/leakage",
        json={
            "split_strategy": "generated",
            "split_operation_id": result["id"],
            "entity_columns": request_body["group_columns"],
        },
    )
    assert analyzed.status_code == status.HTTP_200_OK, analyzed.text
    assert analyzed.json()["split_configuration"]["group_aware"] is True
    assert analyzed.json()["split_configuration"]["group_columns"] == (
        request_body["group_columns"]
    )
    assert source_path.read_bytes() == source_before


@pytest.mark.parametrize(
    ("csv_content", "group_columns", "expected_detail"),
    [
        (
            "cohort key,measure\nalpha,1\n,2\nbeta,3\n",
            ["cohort key"],
            "non-missing",
        ),
        (
            "cohort key,measure\nalpha,1\nbeta,2\n",
            ["not in schema"],
            "do not exist",
        ),
        (
            "row token,measure\nr1,1\nr2,2\nr3,3\n",
            ["row token"],
            "uniquely identifies every row",
        ),
    ],
)
def test_group_aware_split_rejects_unusable_group_keys(
    client, test_db, csv_content, group_columns, expected_detail
):
    dataset = upload_dataset(client, csv_content)
    response = client.post(
        f"/api/v1/datasets/{dataset['id']}/split-strategies/generate",
        json={"group_columns": group_columns},
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert expected_detail in response.json()["detail"]


def test_generated_split_can_be_selected_for_analysis(client, test_db):
    dataset = upload_dataset(client)
    generated = client.post(
        f"/api/v1/datasets/{dataset['id']}/split-strategies/generate",
        json={"test_ratio": 0.5, "random_seed": 19},
    )
    assert generated.status_code == status.HTTP_201_CREATED, generated.text
    operation_id = generated.json()["id"]

    analyzed = client.post(
        f"/api/v1/datasets/{dataset['id']}/analyze/leakage",
        params={
            "split_strategy": "generated",
            "split_operation_id": operation_id,
            "entity_column": "patient_id",
        },
    )
    assert analyzed.status_code == status.HTTP_200_OK, analyzed.text
    result = analyzed.json()
    assert result["split_strategy"] == "generated"
    assert result["split_configuration"]["split_operation_id"] == operation_id
    assert result["split_configuration"]["random_seed"] == 19
    assert result["split_configuration"]["group_aware"] is False
    assert result["skipped_detectors"] == []

    db = app.db.session.TestingSessionLocal()
    try:
        saved_dataset = db.query(models.Dataset).filter_by(id=dataset["id"]).one()
        assert saved_dataset.profile["analysis_columns"]["split_column"] == (
            result["split_configuration"]["split_column"]
        )
        assert saved_dataset.profile["split_strategy"]["strategy"] == "generated"
    finally:
        db.close()


def test_json_analysis_request_resolves_the_selected_generated_split(client, test_db):
    dataset = upload_dataset(client)
    generated = client.post(
        f"/api/v1/datasets/{dataset['id']}/split-strategies/generate",
        json={"test_ratio": 0.5, "random_seed": 29},
    )
    assert generated.status_code == status.HTTP_201_CREATED, generated.text
    operation_id = generated.json()["id"]

    analyzed = client.post(
        f"/api/v1/datasets/{dataset['id']}/analyze/leakage",
        json={
            "split_strategy": "generated",
            "split_operation_id": operation_id,
            "entity_column": "patient_id",
            "configuration_confirmed": True,
        },
    )

    assert analyzed.status_code == status.HTTP_200_OK, analyzed.text
    result = analyzed.json()
    assert result["split_strategy"] == "generated"
    assert result["split_configuration"]["split_operation_id"] == operation_id
    assert result["analysis_configuration"]["entity_column"] == "patient_id"


def test_json_analysis_request_rejects_unknown_split_operation_without_fallback(
    client, test_db
):
    dataset = upload_dataset(client)
    response = client.post(
        f"/api/v1/datasets/{dataset['id']}/analyze/leakage",
        json={
            "split_strategy": "generated",
            "split_operation_id": "unknown-operation",
        },
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "split_strategy" not in response.json()


def test_conflicting_json_and_query_analysis_configuration_is_rejected(client, test_db):
    dataset = upload_dataset(client)
    response = client.post(
        f"/api/v1/datasets/{dataset['id']}/analyze/leakage",
        params={"split_strategy": "none"},
        json={"split_strategy": "generated", "split_operation_id": "unknown"},
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert "Conflicting analysis values" in response.json()["detail"]


def test_generated_split_analysis_rejects_missing_invalid_and_cross_dataset_ids(
    client, test_db
):
    first_dataset = upload_dataset(client)
    second_dataset = upload_dataset(
        client,
        "id,group_ref,value\n"
        "1,a,one\n"
        "2,b,two\n"
        "3,c,three\n",
    )
    generated = client.post(
        f"/api/v1/datasets/{first_dataset['id']}/split-strategies/generate",
        json={"test_ratio": 0.5, "random_seed": 17},
    )
    assert generated.status_code == status.HTTP_201_CREATED, generated.text
    operation_id = generated.json()["id"]

    missing = client.post(
        f"/api/v1/datasets/{first_dataset['id']}/analyze/leakage",
        params={"split_strategy": "generated"},
    )
    assert missing.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert "requires split_operation_id" in missing.json()["detail"]

    invalid = client.post(
        f"/api/v1/datasets/{first_dataset['id']}/analyze/leakage",
        params={
            "split_strategy": "generated",
            "split_operation_id": "not-an-operation",
        },
    )
    assert invalid.status_code == status.HTTP_404_NOT_FOUND

    cross_dataset = client.post(
        f"/api/v1/datasets/{second_dataset['id']}/analyze/leakage",
        params={
            "split_strategy": "generated",
            "split_operation_id": operation_id,
        },
    )
    assert cross_dataset.status_code == status.HTTP_404_NOT_FOUND
    assert "split_strategy" not in cross_dataset.json()


def test_no_split_skips_split_dependent_detectors_explicitly(client, test_db):
    dataset = upload_dataset(
        client,
        (
            "id,patient_id,value,target,event_time\n"
            "1,p1,same,A,2020-01-01\n"
            "2,p2,blue,B,2020-01-02\n"
            "1,p1,same,A,2020-01-01\n"
        ),
    )
    db = app.db.session.TestingSessionLocal()
    try:
        saved_dataset = db.query(models.Dataset).filter_by(id=dataset["id"]).one()
        saved_dataset.profile = {
            "split_column": "stale_partition",
            "split_row_counts": {"train": 99, "test": 1},
        }
        db.commit()
    finally:
        db.close()

    response = client.post(
        f"/api/v1/datasets/{dataset['id']}/analyze/leakage",
        params={
            "split_strategy": "none",
            "entity_column": "patient_id",
            "target_column": "target",
            "time_column": "event_time",
        },
    )
    assert response.status_code == status.HTTP_200_OK, response.text
    result = response.json()
    assert result["split_strategy"] == "none"
    assert set(result["skipped_detectors"]) == {
        "entity_overlap",
        "temporal_leakage",
        "train_test_contamination",
    }
    assert "train_test_contamination" not in {
        finding["finding_type"] for finding in result["findings"]
    }
    finding_types = {finding["finding_type"] for finding in result["findings"]}
    assert "exact_duplicate" in finding_types
    assert "target_leakage" in finding_types
    assert result["duplicate_group_count"] == 1
    assert "were not evaluated" in result["split_explanation"]
    persisted = client.get(f"/api/v1/datasets/{dataset['id']}").json()["profile"]
    assert "split_column" not in persisted
    assert "split_row_counts" not in persisted
    assert persisted["split_strategy"]["strategy"] == "none"
    assert persisted["analysis_columns"]["target_column"] == "target"
    history = client.get(f"/api/v1/datasets/{dataset['id']}/history")
    assert history.status_code == status.HTTP_200_OK
    event = next(
        item for item in history.json()
        if item["event_type"] == "analysis"
    )
    assert event["details"]["split_strategy"]["strategy"] == "none"
    assert set(event["details"]["skipped_detectors"]) == {
        "entity_overlap",
        "temporal_leakage",
        "train_test_contamination",
    }


def test_split_configuration_validation_and_dataset_ownership(client, test_db):
    dataset = upload_dataset(client)
    invalid_ratio = client.post(
        f"/api/v1/datasets/{dataset['id']}/split-strategies/generate",
        json={"test_ratio": 0.01, "random_seed": 3},
    )
    assert invalid_ratio.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    generated_without_id = client.post(
        f"/api/v1/datasets/{dataset['id']}/analyze/leakage",
        params={"split_strategy": "generated"},
    )
    assert generated_without_id.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    db = app.db.session.TestingSessionLocal()
    try:
        other = models.User(
            email="other-split-owner@example.test",
            display_name="Other",
            password_hash="test-only",
        )
        db.add(other)
        db.flush()
        foreign_dataset = models.Dataset(
            id="foreign-split-dataset",
            name="not owned",
            type="tabular",
            format="CSV",
            owner_user_id=other.id,
            storage_filename="not-accessed.csv",
        )
        db.add(foreign_dataset)
        db.commit()
    finally:
        db.close()

    denied = client.post(
        "/api/v1/datasets/foreign-split-dataset/split-strategies/generate",
        json={"test_ratio": 0.2, "random_seed": 42},
    )
    assert denied.status_code == status.HTTP_404_NOT_FOUND
