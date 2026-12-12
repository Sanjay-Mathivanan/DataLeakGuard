import hashlib
import io
import json

import pandas as pd
import pytest

import app.db.session
from app.db import leakage_models, models
from app.utils.file_storage import ORIGINAL_DIR, PROCESSED_DIR
from app.utils.row_hashing import hash_row


def upload_csv(client, name: str, content: str) -> dict:
    response = client.post(
        "/api/v1/datasets",
        data={
            "name": name,
            "type": "tabular",
            "format": "CSV",
            "description": "isolated remediation test dataset",
        },
        files={"file": (f"{name}.csv", content.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def add_finding(
    dataset_id: str,
    finding_id: str,
    finding_type: str,
    evidence: dict,
    *,
    status: str = "open",
) -> None:
    db = app.db.session.TestingSessionLocal()
    try:
        db.add(
            leakage_models.LeakageFinding(
                id=finding_id,
                dataset_id=dataset_id,
                finding_type=finding_type,
                severity="high",
                status=status,
                description=f"Persisted {finding_type} test evidence",
                evidence=evidence,
            )
        )
        db.commit()
    finally:
        db.close()


def set_analysis_configuration(
    dataset_id: str,
    *,
    target_column: str | None,
    entity_column: str | None,
    time_column: str | None,
    split_column: str | None,
    split_strategy: dict,
) -> None:
    db = app.db.session.TestingSessionLocal()
    try:
        dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()
        assert dataset is not None
        profile = dict(dataset.profile or {})
        profile["analysis_columns"] = {
            "target_column": target_column,
            "entity_column": entity_column,
            "time_column": time_column,
            "split_column": split_column,
        }
        profile["split_strategy"] = split_strategy
        dataset.profile = profile
        db.add(dataset)
        db.commit()
    finally:
        db.close()


def preview(
    client, dataset_id: str, actions: list[dict], *, source_operation_id: str | None = None
) -> dict:
    response = client.post(
        f"/api/v1/datasets/{dataset_id}/remediation-plans/preview",
        json={"actions": actions, **({"source_operation_id": source_operation_id} if source_operation_id else {})},
    )
    assert response.status_code == 201, response.text
    return response.json()


def execute(client, dataset_id: str, result: dict, *, confirmed: bool = True):
    return client.post(
        f"/api/v1/datasets/{dataset_id}/remediation-plans/{result['id']}/execute",
        json={
            "preview_token": result["plan"]["preview_token"],
            "confirmed": confirmed,
        },
    )


def _joint_constraint_fixture(client, name: str) -> dict:
    dataset = upload_csv(
        client,
        name,
        "id,entity_id,event_time,label,partition\n"
        "1,A,2020-01-01,a,train\n"
        "2,A,2020-01-02,b,test\n"
        "3,B,2020-01-05,a,train\n"
        "4,B,2020-01-06,b,test\n"
        "5,C,2020-01-02,a,train\n"
        "6,D,2020-01-05,b,test\n",
    )
    set_analysis_configuration(
        dataset["id"],
        target_column="label",
        entity_column="entity_id",
        time_column="event_time",
        split_column="partition",
        split_strategy={"strategy": "existing", "test_ratio": 0.5, "random_seed": 17},
    )
    return dataset


def _original_dataset_digest(dataset: dict) -> str:
    return hashlib.sha256(
        (ORIGINAL_DIR / dataset["storage_filename"]).read_bytes()
    ).hexdigest()


def _add_joint_group_finding(dataset_id: str, finding_id: str) -> None:
    add_finding(
        dataset_id,
        finding_id,
        "entity_overlap",
        {
            "entity_columns": ["entity_id"],
            "entity_values": {"entity_id": "A"},
            "split_column": "partition",
            "splits": ["train", "test"],
            "row_indices": {"train": [0], "test": [1]},
        },
    )


def _add_joint_temporal_finding(dataset_id: str, finding_id: str) -> None:
    add_finding(
        dataset_id,
        finding_id,
        "temporal_leakage",
        {
            "time_column": "event_time",
            "split_column": "partition",
            "detection": "temporal_overlap",
            "splits": {
                "train": {
                    "min_time": "2020-01-01T00:00:00",
                    "max_time": "2020-01-05T00:00:00",
                    "valid_rows": 3,
                },
                "test": {
                    "min_time": "2020-01-02T00:00:00",
                    "max_time": "2020-01-06T00:00:00",
                    "valid_rows": 3,
                },
            },
            "invalid_timestamp_rows": 0,
        },
    )


def _add_temporal_finding_for_artifact(
    dataset_id: str, finding_id: str, frame: pd.DataFrame
) -> None:
    splits = {}
    for label in ("train", "test"):
        times = pd.to_datetime(
            frame.loc[frame["partition"] == label, "event_time"], utc=True
        ).dt.tz_convert(None)
        splits[label] = {
            "min_time": times.min().isoformat(),
            "max_time": times.max().isoformat(),
            "valid_rows": len(times),
        }
    add_finding(
        dataset_id,
        finding_id,
        "temporal_leakage",
        {
            "time_column": "event_time",
            "split_column": "partition",
            "detection": "temporal_overlap",
            "splits": splits,
            "invalid_timestamp_rows": 0,
            "missing_split_rows": 0,
            "earlier_split": "train",
            "later_split": "test",
        },
    )


def _add_group_finding_for_artifact(
    dataset_id: str, finding_id: str, frame: pd.DataFrame
) -> None:
    groups = frame.groupby("entity_id", sort=False)["partition"].agg(list)
    overlapping = next(
        (entity for entity, partitions in groups.items() if len(set(partitions)) > 1),
        None,
    )
    assert overlapping is not None, "Fixture must contain a cross-partition entity"
    positions = [
        index for index, value in enumerate(frame["entity_id"]) if value == overlapping
    ]
    by_partition = {
        label: [index for index in positions if frame["partition"].iloc[index] == label]
        for label in ("train", "test")
    }
    add_finding(
        dataset_id,
        finding_id,
        "entity_overlap",
        {
            "entity_columns": ["entity_id"],
            "entity_values": {"entity_id": str(overlapping)},
            "split_column": "partition",
            "splits": ["train", "test"],
            "row_indices": by_partition,
        },
    )


def _assert_joint_constraints(client, dataset_id: str, result: dict) -> dict:
    completed = execute(client, dataset_id, result)
    assert completed.status_code == 201, completed.text
    output = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/dataset"
    )
    assert output.status_code == 200
    frame = pd.read_csv(io.BytesIO(output.content), dtype=str)
    assert frame.groupby("entity_id")["partition"].nunique().max() == 1
    train_times = pd.to_datetime(frame.loc[frame["partition"] == "train", "event_time"])
    test_times = pd.to_datetime(frame.loc[frame["partition"] == "test", "event_time"])
    assert not train_times.empty and not test_times.empty
    assert train_times.max() < test_times.min()
    checks = completed.json()["plan"]["verification"]["checks"]
    assert checks["entity_groups_separated"] is True
    assert checks["chronological_order_verified"] is True
    return completed.json()


def test_exact_duplicate_plan_preserves_source_and_generates_verified_artifacts(client):
    source_csv = "id,value\n1,a\n2,b\n3,a\n"
    dataset = upload_csv(client, "duplicate remediation", source_csv)
    source_path = ORIGINAL_DIR / dataset["storage_filename"]
    original_bytes = source_path.read_bytes()
    frame = pd.read_csv(io.BytesIO(original_bytes), dtype=str)
    duplicate_hash = hash_row(frame.drop(columns=["id"]).iloc[0])
    add_finding(
        dataset["id"],
        "duplicate-plan-finding",
        "exact_duplicate",
        {
            "hash": duplicate_hash,
            "duplicate_count": 2,
            "row_indices": [0, 2],
            "hash_excluded_columns": ["id"],
        },
    )

    result = preview(
        client,
        dataset["id"],
        [
            {
                "action": "exact_duplicate_keep_first",
                "finding_ids": ["duplicate-plan-finding"],
            }
        ],
    )
    plan = result["plan"]
    assert result["status"] == "previewed"
    assert plan["original_file_sha256"] == hashlib.sha256(original_bytes).hexdigest()
    assert plan["expected_final_row_count"] == 2
    assert plan["affected_source_row_positions_preview"] == [2]
    assert plan["affected_source_row_positions_count"] == 1
    assert plan["user_confirmation"] is False

    missing_confirmation = execute(client, dataset["id"], result, confirmed=False)
    assert missing_confirmation.status_code == 428
    assert source_path.read_bytes() == original_bytes

    completed = execute(client, dataset["id"], result)
    assert completed.status_code == 201, completed.text
    operation = completed.json()
    assert operation["operation_type"] == "consolidated_remediation"
    assert operation["status"] == "completed"
    assert operation["plan"]["final_status"] == "fully_remediated_for_selected_rules"
    assert operation["plan"]["verification"]["all_checks_passed"] is True
    assert source_path.read_bytes() == original_bytes

    output_response = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/dataset"
    )
    assert output_response.status_code == 200
    assert "DataLeakGuard_Final_Cleaned_Dataset.csv" in output_response.headers[
        "content-disposition"
    ]
    cleaned = pd.read_csv(io.BytesIO(output_response.content), dtype=str)
    assert len(cleaned) == 2
    assert list(cleaned.columns) == ["id", "value"]
    assert operation["artifact_hashes"]["dataset"] == hashlib.sha256(
        output_response.content
    ).hexdigest()

    report_response = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/report"
    )
    assert report_response.status_code == 200
    report = pd.read_csv(io.BytesIO(report_response.content), dtype=str)
    assert report.iloc[0]["finding_id"] == "duplicate-plan-finding"
    manifest_response = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/manifest"
    )
    assert manifest_response.status_code == 200
    manifest = manifest_response.json()
    assert manifest["original_file_sha256"] == plan["original_file_sha256"]
    assert manifest["final_file_sha256"] == operation["output_file_sha256"]
    assert manifest["rows_to_remove"] == [2]

    repeated = execute(client, dataset["id"], result)
    assert repeated.status_code == 201
    assert repeated.json()["id"] == operation["id"]


def test_target_leakage_excludes_only_confirmed_feature_and_preserves_target(client):
    dataset = upload_csv(
        client,
        "target remediation",
        "id,target,confirmed_leak,ordinary\n1,yes,yes,a\n2,no,no,b\n",
    )
    evidence = {
        "target_column": "target",
        "feature_column": "confirmed_leak",
        "detection": "exact_target_duplicate",
        "matching_rows": 2,
        "total_valid_rows": 2,
    }
    add_finding(dataset["id"], "target-exclusion-finding", "target_leakage", evidence)
    result = preview(
        client,
        dataset["id"],
        [
            {
                "action": "exclude_target_features",
                "finding_ids": ["target-exclusion-finding"],
                "target_column": "target",
                "feature_columns": ["confirmed_leak"],
            }
        ],
    )
    assert result["plan"]["excluded_feature_columns"] == ["confirmed_leak"]
    assert result["plan"]["feature_exclusion_reasons"]["confirmed_leak"]["finding_ids"] == [
        "target-exclusion-finding"
    ]
    assert result["plan"]["analysis_configuration"]["target_column"] is None
    assert result["plan"]["missing_value_counts_before"] == {}
    assert result["plan"]["missing_value_counts_after"] == {}

    completed = execute(client, dataset["id"], result)
    assert completed.status_code == 201, completed.text
    operation = completed.json()
    response = client.get(
        f"/api/v1/operations/{operation['id']}/remediation-artifacts/dataset"
    )
    cleaned = pd.read_csv(io.BytesIO(response.content), dtype=str)
    assert list(cleaned.columns) == ["id", "target", "ordinary"]
    assert cleaned["target"].tolist() == ["yes", "no"]
    assert operation["plan"]["verification"]["checks"]["selected_target_preserved"]
    assert operation["plan"]["verification"]["checks"]["selected_target_features_excluded"]
    assert operation["plan"]["verified_finding_ids"] == ["target-exclusion-finding"]
    db = app.db.session.TestingSessionLocal()
    try:
        finding = db.query(leakage_models.LeakageFinding).filter_by(
            id="target-exclusion-finding"
        ).one()
        assert finding.status == "resolved"
        assert finding.evidence["remediation_verification"]["status"] == "verified"
    finally:
        db.close()


def test_entity_overlap_rebuild_keeps_each_entity_in_one_seeded_partition(client):
    dataset = upload_csv(
        client,
        "entity group split",
        "id,patient_id,value,partition\n"
        "1,p1,a,train\n2,p1,b,test\n3,p2,c,train\n4,p3,d,test\n",
    )
    add_finding(
        dataset["id"],
        "entity-overlap-finding",
        "entity_overlap",
        {
            "entity_column": "patient_id",
            "split_column": "partition",
            "entity_value": "p1",
            "splits": ["train", "test"],
            "row_indices": {"train": [0], "test": [1]},
        },
    )
    set_analysis_configuration(
        dataset["id"],
        target_column="value",
        entity_column="patient_id",
        time_column=None,
        split_column="partition",
        split_strategy={
            "strategy": "existing",
            "source": "user_confirmed_dataset_column",
            "test_ratio": 0.34,
            "random_seed": 319,
        },
    )
    result = preview(
        client,
        dataset["id"],
        [{
            "action": "rebuild_group_split",
            "finding_ids": ["entity-overlap-finding"],
            "entity_column": "patient_id",
            "split_column": "partition",
            "target_column": "value",
            "test_ratio": 0.34,
            "random_seed": 319,
        }],
    )
    repeat_preview = preview(
        client,
        dataset["id"],
        [{
            "action": "rebuild_group_split",
            "finding_ids": ["entity-overlap-finding"],
            "entity_column": "patient_id",
            "split_column": "partition",
            "target_column": "value",
            "test_ratio": 0.34,
            "random_seed": 319,
        }],
    )
    assert result["plan"]["preview_digest"] == repeat_preview["plan"]["preview_digest"]
    assert result["plan"]["analysis_configuration"]["entity_column"] == "patient_id"
    assert result["plan"]["analysis_configuration"]["target_column"] == "value"
    assert result["plan"]["expected_final_row_count"] == 4
    assert result["plan"]["split_configurations"][0]["algorithm"] == (
        "sha256_seeded_greedy_group_target_balance_v1"
    )
    assert result["plan"]["split_configurations"][0]["target_column"] == "value"

    completed = execute(client, dataset["id"], result)
    assert completed.status_code == 201, completed.text
    output = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/dataset"
    )
    frame = pd.read_csv(io.BytesIO(output.content), dtype=str)
    assert frame.groupby("patient_id")["partition"].nunique().max() == 1
    assert completed.json()["plan"]["verification"]["checks"]["entity_groups_separated"]
    manifest = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/manifest"
    ).json()
    assert manifest["entity_column"] == "patient_id"
    assert manifest["target_column"] == "value"
    assert manifest["split_strategy"] == "existing"
    assert manifest["configuration_snapshot"]["entity_column"] == "patient_id"
    assert manifest["final_row_count"] == len(frame) == 4
    assert manifest["final_column_count"] == len(frame.columns)
    assert manifest["imputation_strategies"] == []
    assert manifest["verified_finding_ids"] == ["entity-overlap-finding"]
    assert manifest["unresolved_findings_count"] == 0
    db = app.db.session.TestingSessionLocal()
    try:
        finding = db.query(leakage_models.LeakageFinding).filter_by(
            id="entity-overlap-finding"
        ).one()
        assert finding.status == "resolved"
    finally:
        db.close()


def test_temporal_finding_requires_and_verifies_confirmed_chronological_cutoff(client):
    dataset = upload_csv(
        client,
        "temporal remediation",
        "id,event_time,partition,value\n"
        "1,2020-01-01,train,a\n"
        "2,2020-02-01,train,b\n"
        "3,2020-01-15,test,c\n"
        "4,2020-03-01,test,d\n",
    )
    add_finding(
        dataset["id"],
        "temporal-overlap-finding",
        "temporal_leakage",
        {
            "time_column": "event_time",
            "split_column": "partition",
            "detection": "temporal_overlap",
            "splits": {
                "train": {
                    "min_time": "2020-01-01T00:00:00",
                    "max_time": "2020-02-01T00:00:00",
                    "valid_rows": 2,
                },
                "test": {
                    "min_time": "2020-01-15T00:00:00",
                    "max_time": "2020-03-01T00:00:00",
                    "valid_rows": 2,
                },
            },
            "invalid_timestamp_rows": 0,
        },
    )
    result = preview(
        client,
        dataset["id"],
        [
            {
                "action": "rebuild_chronological_split",
                "finding_ids": ["temporal-overlap-finding"],
                "time_column": "event_time",
                "split_column": "partition",
                "cutoff": "2020-01-31",
            }
        ],
    )
    assert result["plan"]["expected_final_row_count"] == 4
    completed = execute(client, dataset["id"], result)
    assert completed.status_code == 201, completed.text
    output = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/dataset"
    )
    frame = pd.read_csv(io.BytesIO(output.content), dtype=str)
    train_max = pd.to_datetime(
        frame.loc[frame["partition"] == "train", "event_time"]
    ).max()
    test_min = pd.to_datetime(
        frame.loc[frame["partition"] == "test", "event_time"]
    ).min()
    assert train_max < test_min
    assert completed.json()["plan"]["verification"]["checks"][
        "chronological_order_verified"
    ]


def test_sequential_group_then_chronological_repair_preserves_both_constraints(client):
    dataset = _joint_constraint_fixture(client, "sequential group then chronology")
    source_digest = _original_dataset_digest(dataset)
    _add_joint_group_finding(dataset["id"], "sequence-group-first")
    group_plan = preview(
        client,
        dataset["id"],
        [{
            "action": "rebuild_group_split",
            "finding_ids": ["sequence-group-first"],
            "entity_column": "entity_id",
            "split_column": "partition",
            "target_column": "label",
            "test_ratio": 0.5,
            "random_seed": 17,
        }],
    )
    first = execute(client, dataset["id"], group_plan)
    assert first.status_code == 201, first.text
    assert _original_dataset_digest(dataset) == source_digest
    first_artifact = client.get(
        f"/api/v1/operations/{group_plan['id']}/remediation-artifacts/dataset"
    )
    assert first_artifact.status_code == 200
    first_frame = pd.read_csv(io.BytesIO(first_artifact.content), dtype=str)
    _add_temporal_finding_for_artifact(
        dataset["id"], "sequence-time-second", first_frame
    )
    temporal_plan = preview(
        client,
        dataset["id"],
        [{
            "action": "rebuild_chronological_split",
            "finding_ids": ["sequence-time-second"],
            "time_column": "event_time",
            "split_column": "partition",
            "cutoff": "2020-01-03",
        }],
        source_operation_id=group_plan["id"],
    )
    assert temporal_plan["source_operation_id"] == group_plan["id"]
    assert temporal_plan["original_file_sha256"] == first.json()["output_file_sha256"]
    assert {item["kind"] for item in temporal_plan["plan"]["split_configurations"]} == {
        "group_aware", "chronological"
    }
    completed = _assert_joint_constraints(client, dataset["id"], temporal_plan)
    final_artifact = client.get(
        f"/api/v1/operations/{temporal_plan['id']}/remediation-artifacts/dataset"
    )
    assert final_artifact.status_code == 200
    assert hashlib.sha256(final_artifact.content).hexdigest() == completed["output_file_sha256"]
    final_frame = pd.read_csv(io.BytesIO(final_artifact.content), dtype=str)
    first_frame = pd.read_csv(io.BytesIO(first_artifact.content), dtype=str)
    assert len(final_frame) == len(first_frame)
    assert _original_dataset_digest(dataset) == source_digest


def test_sequential_chronological_then_group_repair_rejects_infeasible_artifact(client):
    dataset = upload_csv(
        client,
        "sequential chronology then group",
        "id,entity_id,event_time,label,partition\n"
        "1,A,2020-01-01,a,train\n"
        "2,B,2020-01-02,b,test\n"
        "3,C,2020-01-03,a,train\n"
        "4,A,2020-01-05,b,train\n"
        "5,D,2020-01-06,a,test\n"
        "6,E,2020-01-07,b,test\n",
    )
    set_analysis_configuration(
        dataset["id"],
        target_column="label",
        entity_column="entity_id",
        time_column="event_time",
        split_column="partition",
        split_strategy={"strategy": "existing", "test_ratio": 0.5, "random_seed": 17},
    )
    source_digest = _original_dataset_digest(dataset)
    original = pd.read_csv(ORIGINAL_DIR / dataset["storage_filename"], dtype=str)
    _add_temporal_finding_for_artifact(
        dataset["id"], "sequence-time-first", original
    )
    temporal_plan = preview(
        client,
        dataset["id"],
        [{
            "action": "rebuild_chronological_split",
            "finding_ids": ["sequence-time-first"],
            "time_column": "event_time",
            "split_column": "partition",
            "cutoff": "2020-01-03",
        }],
    )
    first = execute(client, dataset["id"], temporal_plan)
    assert first.status_code == 201, first.text
    assert _original_dataset_digest(dataset) == source_digest
    first_artifact = client.get(
        f"/api/v1/operations/{temporal_plan['id']}/remediation-artifacts/dataset"
    )
    assert first_artifact.status_code == 200
    first_frame = pd.read_csv(io.BytesIO(first_artifact.content), dtype=str)
    _add_group_finding_for_artifact(dataset["id"], "sequence-group-second", first_frame)
    response = client.post(
        f"/api/v1/datasets/{dataset['id']}/remediation-plans/preview",
        json={
            "source_operation_id": temporal_plan["id"],
            "actions": [{
            "action": "rebuild_group_split",
            "finding_ids": ["sequence-group-second"],
            "entity_column": "entity_id",
            "split_column": "partition",
            "target_column": "label",
            "test_ratio": 0.5,
            "random_seed": 17,
            }],
        },
    )
    assert response.status_code == 409
    assert "No feasible joint split" in response.text
    assert _original_dataset_digest(dataset) == source_digest


def test_sequential_joint_repair_rejects_entity_groups_crossing_cutoff(client):
    dataset = upload_csv(
        client,
        "infeasible sequential repair",
        "id,entity_id,event_time,label,partition\n"
        "1,A,2020-01-01,a,train\n"
        "2,A,2020-01-05,b,test\n"
        "3,B,2020-01-04,a,train\n"
        "4,C,2020-01-02,b,test\n",
    )
    set_analysis_configuration(
        dataset["id"],
        target_column="label",
        entity_column="entity_id",
        time_column="event_time",
        split_column="partition",
        split_strategy={"strategy": "existing", "test_ratio": 0.5, "random_seed": 17},
    )
    source_digest = _original_dataset_digest(dataset)
    _add_joint_group_finding(dataset["id"], "sequence-infeasible-group")
    group_plan = preview(
        client,
        dataset["id"],
        [{
            "action": "rebuild_group_split",
            "finding_ids": ["sequence-infeasible-group"],
            "entity_column": "entity_id",
            "split_column": "partition",
            "target_column": "label",
            "test_ratio": 0.5,
            "random_seed": 17,
        }],
    )
    assert execute(client, dataset["id"], group_plan).status_code == 201
    assert _original_dataset_digest(dataset) == source_digest
    add_finding(
        dataset["id"],
        "sequence-infeasible-time",
        "temporal_leakage",
        {
            "time_column": "event_time",
            "split_column": "partition",
            "detection": "temporal_overlap",
            "splits": {
                "train": {
                    "min_time": "2020-01-01T00:00:00",
                    "max_time": "2020-01-04T00:00:00",
                    "valid_rows": 2,
                },
                "test": {
                    "min_time": "2020-01-02T00:00:00",
                    "max_time": "2020-01-05T00:00:00",
                    "valid_rows": 2,
                },
            },
            "invalid_timestamp_rows": 0,
        },
    )
    response = client.post(
        f"/api/v1/datasets/{dataset['id']}/remediation-plans/preview",
        json={"actions": [{
            "action": "rebuild_chronological_split",
            "finding_ids": ["sequence-infeasible-time"],
            "time_column": "event_time",
            "split_column": "partition",
            "cutoff": "2020-01-03",
        }]},
    )
    assert response.status_code == 409
    assert "No feasible joint split" in response.text
    assert _original_dataset_digest(dataset) == source_digest


def test_artifact_chain_preserves_duplicate_removal_and_joint_constraints(client):
    dataset = upload_csv(
        client,
        "removed row artifact chain",
        "id,entity_id,event_time,label,partition\n"
        "1,A,2020-01-01,a,train\n"
        "2,A,2020-01-02,b,test\n"
        "3,B,2020-01-05,a,train\n"
        "4,B,2020-01-06,b,test\n"
        "5,C,2020-01-02,a,train\n"
        "6,D,2020-01-05,b,test\n"
        "duplicate-copy,A,2020-01-01,a,train\n",
    )
    set_analysis_configuration(
        dataset["id"],
        target_column="label",
        entity_column="entity_id",
        time_column="event_time",
        split_column="partition",
        split_strategy={"strategy": "existing", "test_ratio": 0.5, "random_seed": 17},
    )
    original_path = ORIGINAL_DIR / dataset["storage_filename"]
    original_bytes = original_path.read_bytes()
    original_frame = pd.read_csv(io.BytesIO(original_bytes), dtype=str)

    duplicate_hash = hash_row(original_frame.drop(columns=["id"]).iloc[0])
    add_finding(
        dataset["id"],
        "artifact-chain-duplicate",
        "exact_duplicate",
        {
            "hash": duplicate_hash,
            "duplicate_count": 2,
            "row_indices": [0, len(original_frame) - 1],
            "hash_excluded_columns": ["id"],
        },
    )
    duplicate_plan = preview(
        client,
        dataset["id"],
        [{
            "action": "exact_duplicate_keep_first",
            "finding_ids": ["artifact-chain-duplicate"],
        }],
    )
    duplicate_done = execute(client, dataset["id"], duplicate_plan)
    assert duplicate_done.status_code == 201, duplicate_done.text
    duplicate_artifact_response = client.get(
        f"/api/v1/operations/{duplicate_plan['id']}/remediation-artifacts/dataset"
    )
    duplicate_artifact_bytes = duplicate_artifact_response.content
    duplicate_artifact = pd.read_csv(io.BytesIO(duplicate_artifact_bytes), dtype=str)
    assert len(duplicate_artifact) == len(original_frame) - 1
    assert "duplicate-copy" not in duplicate_artifact["id"].tolist()
    duplicate_artifact_path = PROCESSED_DIR / duplicate_done.json()["output_filename"]

    _add_group_finding_for_artifact(
        dataset["id"], "artifact-chain-group", duplicate_artifact
    )
    group_plan = preview(
        client,
        dataset["id"],
        [{
            "action": "rebuild_group_split",
            "finding_ids": ["artifact-chain-group"],
            "entity_column": "entity_id",
            "split_column": "partition",
            "target_column": "label",
            "test_ratio": 0.5,
            "random_seed": 37,
        }],
        source_operation_id=duplicate_plan["id"],
    )
    assert group_plan["original_file_sha256"] == duplicate_done.json()["output_file_sha256"]
    group_done = execute(client, dataset["id"], group_plan)
    assert group_done.status_code == 201, group_done.text
    group_artifact_response = client.get(
        f"/api/v1/operations/{group_plan['id']}/remediation-artifacts/dataset"
    )
    group_artifact_bytes = group_artifact_response.content
    group_artifact = pd.read_csv(io.BytesIO(group_artifact_bytes), dtype=str)
    assert len(group_artifact) == len(original_frame) - 1
    assert "duplicate-copy" not in group_artifact["id"].tolist()
    group_artifact_path = PROCESSED_DIR / group_done.json()["output_filename"]

    _add_temporal_finding_for_artifact(
        dataset["id"], "artifact-chain-time", group_artifact
    )
    temporal_plan = preview(
        client,
        dataset["id"],
        [{
            "action": "rebuild_chronological_split",
            "finding_ids": ["artifact-chain-time"],
            "time_column": "event_time",
            "split_column": "partition",
            "cutoff": "2020-01-03",
        }],
        source_operation_id=group_plan["id"],
    )
    assert temporal_plan["original_file_sha256"] == group_done.json()["output_file_sha256"]
    temporal_done = execute(client, dataset["id"], temporal_plan)
    assert temporal_done.status_code == 201, temporal_done.text
    final_response = client.get(
        f"/api/v1/operations/{temporal_plan['id']}/remediation-artifacts/dataset"
    )
    final_frame = pd.read_csv(io.BytesIO(final_response.content), dtype=str)
    assert len(final_frame) == len(original_frame) - 1
    assert "duplicate-copy" not in final_frame["id"].tolist()
    assert final_frame.groupby("entity_id")["partition"].nunique().max() == 1
    assert pd.to_datetime(final_frame.loc[final_frame["partition"] == "train", "event_time"]).max() < pd.to_datetime(
        final_frame.loc[final_frame["partition"] == "test", "event_time"]
    ).min()
    assert duplicate_artifact_path.read_bytes() == duplicate_artifact_bytes
    assert group_artifact_path.read_bytes() == group_artifact_bytes
    assert original_path.read_bytes() == original_bytes
    assert hashlib.sha256(final_response.content).hexdigest() == temporal_done.json()["output_file_sha256"]


def test_cumulative_duplicate_then_target_repair_preserves_prior_output(client):
    headers = [
        "customer_id", "income", "loan_amount", "credit_score",
        "debt_ratio", "loan_repaid", "outcome_copy", "partition",
    ]
    rows: list[list[str]] = []
    for index in range(100):
        target = "1" if index % 2 else "0"
        rows.append([
            f"customer-{index:03d}", str(30000 + index * 100),
            str(5000 + index * 25), str(600 + index % 100),
            f"{0.1 + (index % 20) / 100:.2f}", target, target,
            "train" if index < 80 else "test",
        ])
    for index in range(5):
        duplicate = rows[index].copy()
        rows.append(duplicate)
    csv_text = ",".join(headers) + "\n" + "\n".join(
        ",".join(row) for row in rows
    ) + "\n"
    dataset = upload_csv(client, "cumulative synthetic repair", csv_text)
    source_path = ORIGINAL_DIR / dataset["storage_filename"]
    original_bytes = source_path.read_bytes()
    original_sha256 = hashlib.sha256(original_bytes).hexdigest()
    original = pd.read_csv(io.BytesIO(original_bytes), dtype=str)

    duplicate_ids = []
    for index in range(5):
        finding_id = f"cumulative-duplicate-{index}"
        duplicate_ids.append(finding_id)
        duplicate_hash = hash_row(original.drop(columns=["partition"]).iloc[index])
        add_finding(
            dataset["id"],
            finding_id,
            "exact_duplicate",
            {
                "hash": duplicate_hash,
                "duplicate_count": 2,
                "row_indices": [index, 100 + index],
                "hash_excluded_columns": ["partition"],
            },
        )
    add_finding(
        dataset["id"],
        "cumulative-target-copy",
        "target_leakage",
        {
            "target_column": "loan_repaid",
            "feature_column": "outcome_copy",
            "detection": "exact_target_duplicate",
            "matching_rows": 105,
            "total_valid_rows": 105,
        },
    )

    duplicate_plan = preview(client, dataset["id"], [{
        "action": "exact_duplicate_keep_first",
        "finding_ids": duplicate_ids,
    }])
    assert duplicate_plan["plan"]["original_file_sha256"] == original_sha256
    duplicate_done = execute(client, dataset["id"], duplicate_plan)
    assert duplicate_done.status_code == 201, duplicate_done.text
    duplicate_download = client.get(
        f"/api/v1/operations/{duplicate_plan['id']}/remediation-artifacts/dataset"
    )
    assert duplicate_download.status_code == 200
    first_bytes = duplicate_download.content
    first = pd.read_csv(io.BytesIO(first_bytes), dtype=str)
    assert first.shape == (100, 8)
    assert first["partition"].value_counts().to_dict() == {"train": 80, "test": 20}
    assert source_path.read_bytes() == original_bytes

    target_plan = preview(
        client,
        dataset["id"],
        [{
            "action": "exclude_target_features",
            "finding_ids": ["cumulative-target-copy"],
            "target_column": "loan_repaid",
            "feature_columns": ["outcome_copy"],
        }],
        source_operation_id=duplicate_plan["id"],
    )
    assert target_plan["source_operation_id"] == duplicate_plan["id"]
    assert target_plan["plan"]["original_file_sha256"] == duplicate_done.json()["output_file_sha256"]
    target_done = execute(client, dataset["id"], target_plan)
    assert target_done.status_code == 201, target_done.text
    final_download = client.get(
        f"/api/v1/operations/{target_plan['id']}/remediation-artifacts/dataset"
    )
    assert final_download.status_code == 200
    final = pd.read_csv(io.BytesIO(final_download.content), dtype=str)
    assert final.shape == (100, 7)
    assert "outcome_copy" not in final.columns
    assert final["customer_id"].nunique() == 100
    assert final["partition"].value_counts().to_dict() == {"train": 80, "test": 20}
    assert source_path.read_bytes() == original_bytes
    assert pd.read_csv(io.BytesIO(first_bytes), dtype=str).shape == (100, 8)
    assert target_done.json()["output_file_sha256"] == hashlib.sha256(final_download.content).hexdigest()

    db = app.db.session.TestingSessionLocal()
    try:
        duplicate_record = db.query(models.RepairRecord).filter_by(
            id=duplicate_plan["id"]
        ).one()
        target_record = db.query(models.RepairRecord).filter_by(
            id=target_plan["id"]
        ).one()
        duplicate_lineage = duplicate_record.operation_metadata["artifact_lineage"]
        target_lineage = target_record.operation_metadata["artifact_lineage"]
        duplicate_identity_ref = duplicate_record.operation_metadata["record_identity_evidence"]
        target_identity_ref = target_record.operation_metadata["record_identity_evidence"]
        assert duplicate_lineage["parent_operation_id"] is None
        assert duplicate_lineage["output_sha256"] == duplicate_done.json()["output_file_sha256"]
        assert target_lineage["parent_operation_id"] == duplicate_plan["id"]
        assert target_lineage["parent_sha256"] == duplicate_done.json()["output_file_sha256"]
        assert target_lineage["output_sha256"] == target_done.json()["output_file_sha256"]
        assert duplicate_identity_ref["status"] == target_identity_ref["status"] == "verified"
        assert duplicate_identity_ref["original_sha256"] == target_identity_ref["original_sha256"] == original_sha256
        duplicate_identity_evidence = json.loads(
            (PROCESSED_DIR / duplicate_identity_ref["filename"]).read_text(encoding="utf-8")
        )
        target_identity_evidence = json.loads(
            (PROCESSED_DIR / target_identity_ref["filename"]).read_text(encoding="utf-8")
        )
        assert duplicate_identity_evidence["row_count"] == 100
        # Identical source records at distinct ordinals retain distinct identities;
        # the duplicate occurrence is recorded as removed.
        original_identity = lambda ordinal: hashlib.sha256(json.dumps(
            {"source_sha256": original_sha256, "source_row_position": ordinal},
            sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        ).encode("utf-8")).hexdigest()
        retained_ids = {item["identity"] for item in duplicate_identity_evidence["retained_records"]}
        assert original_identity(0) in retained_ids
        assert original_identity(100) not in retained_ids
        assert original_identity(0) != original_identity(100)
        assert set(duplicate_identity_evidence["removed_record_ids"]) == {
            original_identity(100 + index) for index in range(5)
        }
        assert target_identity_evidence["retained_records"] == duplicate_identity_evidence["retained_records"]
    finally:
        db.close()

    db = app.db.session.TestingSessionLocal()
    try:
        stored_dataset = db.query(models.Dataset).filter_by(id=dataset["id"]).one()
        stored_dataset.profile = {
            **(stored_dataset.profile if isinstance(stored_dataset.profile, dict) else {}),
            "analysis_columns": {
                "configuration_confirmed": True,
                "split_column": "partition",
                "target_column": "loan_repaid",
                "entity_columns": ["customer_id"],
                "duplicate_exclusion_columns": ["partition"],
                "contamination_key_columns": [],
            },
        }
        db.commit()
    finally:
        db.close()

    impact = client.get(
        f"/api/v1/impact-metrics/{dataset['id']}",
        params={"repair_operation_id": target_plan["id"]},
    )
    assert impact.status_code == 200, impact.text
    impact_rows = impact.json()["analysis"]["rows"]
    assert impact_rows["verified_retained_count"]["value"] == 100
    assert impact_rows["unique_affected"]["value"] == 5
    assert impact_rows["removed_count"]["value"] == 5
    assert impact_rows["quarantined_count"]["value"] == 0
    assert impact_rows["identity_coverage"]["value"] == 1.0
    assert impact.json()["analysis"]["operations"]["selected_lineage_affected_rows_operation_sum"] == 5
    partition_transitions = impact.json()["analysis"]["partition_impact"]["record_transitions"]
    assert partition_transitions["status"] == "measured"
    assert partition_transitions["dispositions_by_original_partition"] == {
        "test": {
            "original_records": 20,
            "retained_records": 20,
            "reassigned_records": 0,
            "removed_records": 0,
            "quarantined_records": 0,
        },
        "train": {
            "original_records": 85,
            "retained_records": 80,
            "reassigned_records": 0,
            "removed_records": 5,
            "quarantined_records": 0,
        },
    }

    verification_response = client.post(
        f"/api/v1/impact-metrics/{dataset['id']}/verify",
        json={"repair_operation_id": target_plan["id"]},
    )
    assert verification_response.status_code == 200, verification_response.text
    verification = verification_response.json()["analysis"]
    assert verification["before"]["by_detector"]["exact_duplicate"] == 5
    assert verification["after"]["by_detector"].get("exact_duplicate", 0) == 0
    assert verification["verified_resolved_findings"]["status"] == "measured"
    detector_resolutions = [
        result["verified_resolved_findings"]
        for result in verification["detector_finding_matches"].values()
        if result["status"] == "measured"
    ]
    assert verification["verified_resolved_findings"]["value"] == sum(detector_resolutions)
    assert verification["verified_resolved_findings"]["value"] >= 1
    detector_residuals = [
        result["residual_matched_findings"]
        for result in verification["detector_finding_matches"].values()
        if result["status"] == "measured"
    ]
    assert verification["residual_matched_findings"]["value"] == sum(detector_residuals)
    assert verification["residual_matched_findings"]["value"] <= verification["after"]["total"]
    assert verification["newly_introduced_findings"]["value"] == 0

    # An intentional independent repair still reads the immutable upload.
    independent_finding = "cumulative-target-copy-independent"
    add_finding(
        dataset["id"],
        independent_finding,
        "target_leakage",
        {
            "target_column": "loan_repaid",
            "feature_column": "outcome_copy",
            "detection": "exact_target_duplicate",
            "matching_rows": 105,
            "total_valid_rows": 105,
        },
    )
    independent_plan = preview(client, dataset["id"], [{
        "action": "exclude_target_features",
        "finding_ids": [independent_finding],
        "target_column": "loan_repaid",
        "feature_columns": ["outcome_copy"],
    }])
    assert independent_plan["source_operation_id"] is None
    assert independent_plan["plan"]["original_file_sha256"] == original_sha256
    independent_done = execute(client, dataset["id"], independent_plan)
    assert independent_done.status_code == 201, independent_done.text
    independent_bytes = client.get(
        f"/api/v1/operations/{independent_plan['id']}/remediation-artifacts/dataset"
    ).content
    independent_frame = pd.read_csv(io.BytesIO(independent_bytes), dtype=str)
    assert independent_frame.shape == (105, 7)
    assert final.shape == (100, 7)
    assert source_path.read_bytes() == original_bytes


def test_repair_artifact_source_is_dataset_scoped_and_hash_verified(client):
    dataset = _joint_constraint_fixture(client, "artifact source validation")
    _add_joint_group_finding(dataset["id"], "artifact-source-group")
    plan = preview(
        client,
        dataset["id"],
        [{
            "action": "rebuild_group_split",
            "finding_ids": ["artifact-source-group"],
            "entity_column": "entity_id",
            "split_column": "partition",
            "target_column": "label",
            "test_ratio": 0.5,
            "random_seed": 23,
        }],
    )
    completed = execute(client, dataset["id"], plan)
    assert completed.status_code == 201, completed.text
    artifact_name = completed.json()["output_filename"]
    artifact_path = PROCESSED_DIR / artifact_name
    assert hashlib.sha256(artifact_path.read_bytes()).hexdigest() == completed.json()["output_file_sha256"]
    db = app.db.session.TestingSessionLocal()
    try:
        original_owner_id = db.query(models.User).filter_by(
            email="test-owner@example.test"
        ).one().id
        stored = db.query(models.RepairRecord).filter(
            models.RepairRecord.id == plan["id"]
        ).one()
        lineage = stored.operation_metadata["artifact_lineage"]
        assert lineage["parent_operation_id"] is None
        assert lineage["parent_sha256"] == _original_dataset_digest(dataset)
        assert lineage["output_sha256"] == completed.json()["output_file_sha256"]
        assert all(
            item["content_sha256"] == completed.json()["output_file_sha256"]
            for item in lineage["active_constraints"]
        )
    finally:
        db.close()

    artifact_frame = pd.read_csv(artifact_path, dtype=str)
    _add_temporal_finding_for_artifact(
        dataset["id"], "artifact-source-stale-preview", artifact_frame
    )
    child_plan = preview(
        client,
        dataset["id"],
        [{
            "action": "rebuild_chronological_split",
            "finding_ids": ["artifact-source-stale-preview"],
            "time_column": "event_time",
            "split_column": "partition",
            "cutoff": "2020-01-03",
        }],
        source_operation_id=plan["id"],
    )
    previewed_artifact = artifact_path.read_bytes()
    artifact_path.write_bytes(previewed_artifact + b"\n")
    stale_child = execute(client, dataset["id"], child_plan)
    assert stale_child.status_code == 409
    assert artifact_path.read_bytes() == previewed_artifact + b"\n"
    artifact_path.write_bytes(previewed_artifact)

    other_dataset = upload_csv(client, "different owned dataset", "id,value\n1,x\n")
    inaccessible = client.post(
        f"/api/v1/datasets/{other_dataset['id']}/remediation-plans/preview",
        json={
            "source_operation_id": plan["id"],
            "actions": [{
                "action": "review_only",
                "finding_ids": ["not-used"],
            }],
        },
    )
    assert inaccessible.status_code == 404

    db = app.db.session.TestingSessionLocal()
    try:
        foreign_owner = models.User(
            id="artifact-source-foreign-owner",
            email="artifact-source-foreign@example.test",
            display_name="Foreign artifact owner",
            password_hash="test-only",
        )
        db.add(foreign_owner)
        db.flush()
        saved_dataset = db.query(models.Dataset).filter_by(id=dataset["id"]).one()
        saved_dataset.owner_user_id = foreign_owner.id
        db.commit()
    finally:
        db.close()
    cross_owner = client.post(
        f"/api/v1/datasets/{other_dataset['id']}/remediation-plans/preview",
        json={
            "source_operation_id": plan["id"],
            "actions": [{"action": "review_only", "finding_ids": ["not-used"]}],
        },
    )
    assert cross_owner.status_code == 404
    db = app.db.session.TestingSessionLocal()
    try:
        saved_dataset = db.query(models.Dataset).filter_by(id=dataset["id"]).one()
        saved_dataset.owner_user_id = original_owner_id
        db.commit()
    finally:
        db.close()

    artifact_path.write_bytes(artifact_path.read_bytes() + b"\n")
    altered = client.post(
        f"/api/v1/datasets/{dataset['id']}/remediation-plans/preview",
        json={
            "source_operation_id": plan["id"],
            "actions": [{
                "action": "review_only",
                "finding_ids": ["artifact-source-group"],
            }],
        },
    )
    assert altered.status_code == 409
    assert "hash validation failed" in altered.text


def test_contamination_remediation_requires_explicit_retained_partition(client):
    dataset = upload_csv(
        client,
        "contamination remediation",
        "id,feature,partition\n1,same,train\n2,other,train\n"
        "3,same,test\n4,last,test\n",
    )
    frame = pd.read_csv(
        ORIGINAL_DIR / dataset["storage_filename"],
        dtype=str,
    )
    hash_frame = frame.drop(columns=["partition", "id"])
    same_hash = hash_row(hash_frame.iloc[0])
    add_finding(
        dataset["id"],
        "contamination-finding",
        "train_test_contamination",
        {
            "split_column": "partition",
            "detection": "exact_row_hash_overlap",
            "row_hash": same_hash,
            "splits": ["test", "train"],
            "row_indices": {"train": [0], "test": [2]},
            "column_count": 2,
        },
    )
    without_policy = client.post(
        f"/api/v1/datasets/{dataset['id']}/remediation-plans/preview",
        json={
            "actions": [
                {
                    "action": "exclude_contaminated_copies",
                    "finding_ids": ["contamination-finding"],
                    "split_column": "partition",
                }
            ]
        },
    )
    assert without_policy.status_code == 422
    assert "retained_partition" in str(without_policy.json()["detail"])

    result = preview(
        client,
        dataset["id"],
        [
            {
                "action": "exclude_contaminated_copies",
                "finding_ids": ["contamination-finding"],
                "split_column": "partition",
                "retained_partition": "train",
            }
        ],
    )
    assert result["plan"]["affected_source_row_positions_preview"] == [2]
    assert result["plan"]["affected_source_row_positions_count"] == 1
    completed = execute(client, dataset["id"], result)
    assert completed.status_code == 201, completed.text
    output = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/dataset"
    )
    cleaned = pd.read_csv(io.BytesIO(output.content), dtype=str)
    assert "same" in cleaned["feature"].tolist()
    assert cleaned.loc[cleaned["feature"] == "same", "partition"].tolist() == ["train"]
    assert completed.json()["plan"]["verification"]["checks"][
        "selected_contamination_groups_separated"
    ]


def test_all_eligible_selection_is_resolved_and_validated_by_backend(client):
    dataset = upload_csv(
        client,
        "select all duplicates",
        "id,value\n1,a\n2,a\n3,b\n4,b\n",
    )
    frame = pd.read_csv(ORIGINAL_DIR / dataset["storage_filename"], dtype=str)
    hash_frame = frame.drop(columns=["id"])
    for finding_id, indices in (("all-a", [0, 1]), ("all-b", [2, 3])):
        add_finding(
            dataset["id"],
            finding_id,
            "exact_duplicate",
            {
                "hash": hash_row(hash_frame.iloc[indices[0]]),
                "duplicate_count": 2,
                "row_indices": indices,
                "hash_excluded_columns": ["id"],
            },
        )
    result = preview(
        client,
        dataset["id"],
        [
            {
                "action": "exact_duplicate_keep_first",
                "selection_mode": "all_eligible",
                "finding_type": "exact_duplicate",
            }
        ],
    )
    assert result["plan"]["selected_count"] == 2
    assert result["plan"]["applied_count"] == 2
    assert result["plan"]["affected_source_row_positions_count"] == 2
    assert result["plan"]["selected_finding_ids_truncated"] is False


def test_changed_finding_evidence_stales_preview_and_original_is_unchanged(client):
    dataset = upload_csv(client, "stale remediation", "id,value\n1,a\n2,a\n")
    frame = pd.read_csv(ORIGINAL_DIR / dataset["storage_filename"], dtype=str)
    add_finding(
        dataset["id"],
        "stale-finding",
        "exact_duplicate",
        {
            "hash": hash_row(frame.drop(columns=["id"]).iloc[0]),
            "duplicate_count": 2,
            "row_indices": [0, 1],
            "hash_excluded_columns": ["id"],
        },
    )
    source_path = ORIGINAL_DIR / dataset["storage_filename"]
    original_bytes = source_path.read_bytes()
    result = preview(
        client,
        dataset["id"],
        [
            {
                "action": "exact_duplicate_keep_first",
                "finding_ids": ["stale-finding"],
            }
        ],
    )
    db = app.db.session.TestingSessionLocal()
    try:
        finding = db.query(leakage_models.LeakageFinding).filter_by(
            id="stale-finding"
        ).one()
        finding.description = "Finding changed after preview"
        db.commit()
    finally:
        db.close()
    stale = execute(client, dataset["id"], result)
    assert stale.status_code == 409
    assert "changed after preview" in stale.json()["detail"]
    assert source_path.read_bytes() == original_bytes
    operations = client.get(
        f"/api/v1/datasets/{dataset['id']}/remediation-plans"
    ).json()["items"]
    assert operations[0]["status"] == "stale"


def test_changed_original_file_stales_preview_without_overwriting_source(client):
    dataset = upload_csv(client, "source staleness", "id,value\n1,a\n2,a\n")
    frame = pd.read_csv(ORIGINAL_DIR / dataset["storage_filename"], dtype=str)
    add_finding(
        dataset["id"],
        "source-stale-finding",
        "exact_duplicate",
        {
            "hash": hash_row(frame.drop(columns=["id"]).iloc[0]),
            "duplicate_count": 2,
            "row_indices": [0, 1],
            "hash_excluded_columns": ["id"],
        },
    )
    source_path = ORIGINAL_DIR / dataset["storage_filename"]
    result = preview(
        client,
        dataset["id"],
        [{
            "action": "exact_duplicate_keep_first",
            "finding_ids": ["source-stale-finding"],
        }],
    )
    changed_source = b"id,value\n1,a\n2,changed\n"
    source_path.write_bytes(changed_source)
    stale = execute(client, dataset["id"], result)
    assert stale.status_code == 409
    assert source_path.read_bytes() == changed_source
    operations = client.get(
        f"/api/v1/datasets/{dataset['id']}/remediation-plans"
    ).json()["items"]
    assert operations[0]["status"] == "stale"


def test_entity_overlap_quarantine_creates_separate_verified_quarantine_artifact(client):
    dataset = upload_csv(
        client,
        "entity quarantine plan",
        "id,patient_id,value,partition\n"
        "1,p1,a,train\n2,p1,b,test\n3,p2,c,train\n",
    )
    source_path = ORIGINAL_DIR / dataset["storage_filename"]
    original_bytes = source_path.read_bytes()
    add_finding(
        dataset["id"],
        "entity-quarantine-finding",
        "entity_overlap",
        {
            "entity_column": "patient_id",
            "split_column": "partition",
            "entity_value": "p1",
            "splits": ["train", "test"],
            "row_indices": {"train": [0], "test": [1]},
        },
    )
    result = preview(
        client,
        dataset["id"],
        [{
            "action": "quarantine_evidenced_rows",
            "finding_ids": ["entity-quarantine-finding"],
            "entity_column": "patient_id",
        }],
    )
    assert result["plan"]["affected_source_row_positions_preview"] == [0, 1]
    completed = execute(client, dataset["id"], result)
    assert completed.status_code == 201, completed.text
    operation = completed.json()
    verification = operation["plan"]["verification"]
    assert operation["status"] == "completed", {
        key: value
        for key, value in verification["checks"].items()
        if value is not True
    }
    assert operation["plan"]["verification"]["checks"]["entity_groups_separated"]
    assert source_path.read_bytes() == original_bytes

    cleaned = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/dataset"
    )
    quarantined = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/quarantine"
    )
    assert cleaned.status_code == quarantined.status_code == 200
    assert pd.read_csv(io.BytesIO(cleaned.content))["patient_id"].tolist() == ["p2"]
    assert pd.read_csv(io.BytesIO(quarantined.content))["patient_id"].tolist() == ["p1", "p1"]
    db = app.db.session.TestingSessionLocal()
    try:
        record = db.query(models.RepairRecord).filter_by(id=result["id"]).one()
        identity_ref = record.operation_metadata["record_identity_evidence"]
    finally:
        db.close()
    assert identity_ref["status"] == "verified"
    evidence = json.loads((PROCESSED_DIR / identity_ref["filename"]).read_text(encoding="utf-8"))
    assert len(evidence["quarantined_record_ids"]) == 2
    assert evidence["quarantined_record_ids"] == evidence["removed_record_ids"]
    impact = client.get(
        f"/api/v1/impact-metrics/{dataset['id']}",
        params={"repair_operation_id": result["id"]},
    )
    assert impact.status_code == 200, impact.text
    impact_rows = impact.json()["analysis"]["rows"]
    assert impact_rows["removed_count"]["value"] == 2
    assert impact_rows["quarantined_count"]["value"] == 2
    assert impact_rows["unique_affected_entities"]["value"] == 1
    assert impact_rows["removed_quarantined_overlap"]["categories_overlap"] is True

    quarantine_bytes = quarantined.content
    add_finding(
        dataset["id"],
        "post-quarantine-review",
        "temporal_leakage",
        {"review_only": True},
    )
    followup = preview(
        client,
        dataset["id"],
        [{"action": "review_only", "finding_ids": ["post-quarantine-review"]}],
        source_operation_id=result["id"],
    )
    assert followup["original_file_sha256"] == operation["output_file_sha256"]
    followup_done = execute(client, dataset["id"], followup)
    assert followup_done.status_code == 201, followup_done.text
    cumulative_impact = client.get(
        f"/api/v1/impact-metrics/{dataset['id']}",
        params={"repair_operation_id": followup["id"]},
    )
    assert cumulative_impact.status_code == 200, cumulative_impact.text
    assert cumulative_impact.json()["analysis"]["rows"]["unique_affected_entities"]["value"] == 1
    followup_artifact = client.get(
        f"/api/v1/operations/{followup['id']}/remediation-artifacts/dataset"
    )
    assert followup_artifact.status_code == 200
    followup_frame = pd.read_csv(io.BytesIO(followup_artifact.content), dtype=str)
    assert followup_frame["patient_id"].tolist() == ["p2"]
    assert client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/quarantine"
    ).content == quarantine_bytes
    assert source_path.read_bytes() == original_bytes


def test_selected_duplicate_and_contamination_verification_share_stable_row_identity(client):
    # Arbitrary, non-domain-specific columns make this a regression test for
    # source row identity across duplicate removal, split rewriting, and feature
    # exclusion in one deterministic plan.
    csv_text = (
        "record_key,target_code,unsafe_input,event_clock,fold,entity_key,reading\n"
        "r-a,positive,positive,2022-01-10,train,g-1,shared\n"
        "r-b,positive,positive,2022-03-10,test,g-1,shared\n"
        "r-c,negative,negative,2022-03-01,train,g-2,other-train\n"
        "r-d,negative,negative,2022-02-15,test,g-3,other-test\n"
        "r-e,positive,positive,2022-01-15,train,g-4,other-1\n"
        "r-f,negative,negative,2022-01-25,train,g-5,other-2\n"
        "r-g,positive,positive,2022-02-10,test,g-6,other-3\n"
        "r-h,negative,negative,2022-04-01,test,g-7,other-4\n"
    )
    dataset = upload_csv(client, "arbitrary identity regression", csv_text)
    frame = pd.read_csv(
        ORIGINAL_DIR / dataset["storage_filename"], dtype=str
    )

    duplicate_hash = hash_row(
        frame.drop(columns=["record_key", "event_clock", "fold"]).iloc[0]
    )
    add_finding(
        dataset["id"],
        "arbitrary-duplicate",
        "exact_duplicate",
        {
            "hash": duplicate_hash,
            "duplicate_count": 2,
            "row_indices": [0, 1],
            "hash_excluded_columns": ["record_key", "event_clock", "fold"],
        },
    )
    contamination_hash = hash_row(frame[["unsafe_input", "reading"]].iloc[0])
    add_finding(
        dataset["id"],
        "arbitrary-contamination",
        "train_test_contamination",
        {
            "split_column": "fold",
            "detection": "configured_key_hash_overlap",
            "row_hash": contamination_hash,
            "splits": ["test", "train"],
            "row_indices": {"train": [0], "test": [1]},
            "matching_fields": ["unsafe_input", "reading"],
        },
    )
    add_finding(
        dataset["id"],
        "arbitrary-target",
        "target_leakage",
        {
            "target_column": "target_code",
            "feature_column": "unsafe_input",
            "detection": "exact_target_duplicate",
            "matching_rows": 8,
            "total_valid_rows": 8,
        },
    )
    add_finding(
        dataset["id"],
        "arbitrary-temporal",
        "temporal_leakage",
        {
            "time_column": "event_clock",
            "split_column": "fold",
            "detection": "temporal_overlap",
            "splits": {
                "train": {
                    "min_time": "2022-01-10T00:00:00",
                    "max_time": "2022-03-01T00:00:00",
                    "valid_rows": 4,
                },
                "test": {
                    "min_time": "2022-02-10T00:00:00",
                    "max_time": "2022-04-01T00:00:00",
                    "valid_rows": 4,
                },
            },
            "invalid_timestamp_rows": 0,
        },
    )
    set_analysis_configuration(
        dataset["id"],
        target_column="target_code",
        entity_column="entity_key",
        time_column="event_clock",
        split_column="fold",
        split_strategy={
            "strategy": "existing",
            "source": "user_confirmed_dataset_column",
            "test_ratio": 0.5,
            "random_seed": 29,
        },
    )

    result = preview(
        client,
        dataset["id"],
        [
            {
                "action": "exact_duplicate_keep_first",
                "finding_ids": ["arbitrary-duplicate"],
            },
            {
                "action": "exclude_contaminated_copies",
                "finding_ids": ["arbitrary-contamination"],
                "split_column": "fold",
                "retained_partition": "train",
            },
            {
                "action": "exclude_target_features",
                "finding_ids": ["arbitrary-target"],
                "target_column": "target_code",
                "feature_columns": ["unsafe_input"],
            },
            {
                "action": "rebuild_chronological_split",
                "finding_ids": ["arbitrary-temporal"],
                "time_column": "event_clock",
                "split_column": "fold",
                "cutoff": "2022-02-20",
            },
        ],
    )
    plan = result["plan"]
    assert plan["expected_final_row_count"] == 7
    assert plan["expected_output_source_row_identities_sha256"]
    assert plan["row_identity_scheme"] == "source_sha256_plus_zero_based_position_v1"

    completed = execute(client, dataset["id"], result)
    assert completed.status_code == 201, completed.text
    operation = completed.json()
    verification = operation["plan"]["verification"]
    assert verification["checks"]["output_source_identity_mapping_matches_plan"]
    assert verification["checks"]["output_source_identity_content_matches"]
    assert verification["checks"]["selected_exact_duplicate_groups_resolved"]
    assert verification["checks"]["selected_contamination_groups_separated"]
    assert verification["checks"]["chronological_order_verified"]
    assert verification["finding_verification"][
        "arbitrary-contamination"
    ]["verification_basis"] == (
        "source_row_identity_and_verified_projection_after_feature_exclusion"
    )
    assert set(operation["plan"]["verified_finding_ids"]) == {
        "arbitrary-duplicate",
        "arbitrary-contamination",
        "arbitrary-target",
        "arbitrary-temporal",
    }

    output = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/dataset"
    )
    cleaned = pd.read_csv(io.BytesIO(output.content), dtype=str)
    assert cleaned["record_key"].tolist() == [
        "r-a",
        "r-c",
        "r-d",
        "r-e",
        "r-f",
        "r-g",
        "r-h",
    ]
    assert "unsafe_input" not in cleaned.columns
    assert len(cleaned["target_code"]) == 7
    train_max = pd.to_datetime(
        cleaned.loc[cleaned["fold"] == "train", "event_clock"]
    ).max()
    test_min = pd.to_datetime(
        cleaned.loc[cleaned["fold"] == "test", "event_clock"]
    ).min()
    assert train_max < test_min

    report = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/report"
    )
    report_rows = pd.read_csv(io.BytesIO(report.content), dtype=str)
    assert set(report_rows["status"]) == {"included"}
    manifest = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/manifest"
    ).json()
    assert manifest["final_status"] == "fully_remediated_for_selected_rules", {
        "verification_status": manifest["verification"]["status"],
        "detector_results_after": manifest["detector_results_after"],
        "unresolved_findings_count": manifest["unresolved_findings_count"],
        "finding_verification": manifest["verification"].get(
            "finding_verification"
        ),
    }
    assert manifest["verification"]["checks"]["selected_exact_duplicate_groups_resolved"]
    assert manifest["verification"]["checks"]["selected_contamination_groups_separated"]
    assert manifest["verified_finding_ids"] == sorted(
        {
            "arbitrary-duplicate",
            "arbitrary-contamination",
            "arbitrary-target",
            "arbitrary-temporal",
        }
    )


def test_preview_rejects_chronological_split_that_moves_retained_contamination_row(client):
    dataset = upload_csv(
        client,
        "incompatible partition constraints",
        "record,value,event_clock,fold\n"
        "a,match,2022-01-01,train\n"
        "b,match,2022-01-02,test\n"
        "c,train-only,2022-03-01,train\n"
        "d,test-only,2022-02-15,test\n",
    )
    frame = pd.read_csv(
        ORIGINAL_DIR / dataset["storage_filename"], dtype=str
    )
    matching_hash = hash_row(frame[["value"]].iloc[0])
    add_finding(
        dataset["id"],
        "constraint-contamination",
        "train_test_contamination",
        {
            "split_column": "fold",
            "row_hash": matching_hash,
            "row_indices": {"train": [0], "test": [1]},
            "matching_fields": ["value"],
        },
    )
    add_finding(
        dataset["id"],
        "constraint-temporal",
        "temporal_leakage",
        {
            "time_column": "event_clock",
            "split_column": "fold",
            "splits": {
                "train": {
                    "min_time": "2022-01-01T00:00:00",
                    "max_time": "2022-03-01T00:00:00",
                    "valid_rows": 2,
                },
                "test": {
                    "min_time": "2022-01-02T00:00:00",
                    "max_time": "2022-02-15T00:00:00",
                    "valid_rows": 2,
                },
            },
            "invalid_timestamp_rows": 0,
        },
    )

    response = client.post(
        f"/api/v1/datasets/{dataset['id']}/remediation-plans/preview",
        json={
            "actions": [
                {
                    "action": "exclude_contaminated_copies",
                    "finding_ids": ["constraint-contamination"],
                    "split_column": "fold",
                    "retained_partition": "test",
                },
                {
                    "action": "rebuild_chronological_split",
                    "finding_ids": ["constraint-temporal"],
                    "time_column": "event_clock",
                    "split_column": "fold",
                    "cutoff": "2022-02-01",
                },
            ]
        },
    )
    assert response.status_code == 409
    assert "conflicts with the explicitly retained partition" in str(
        response.json()["detail"]
    )


def test_duplicate_detector_cannot_resolve_a_selected_group_without_its_canonical_row():
    from app.services.remediation_service import (
        _sha256_json,
        _post_remediation_detector_results,
        _reconcile_selected_finding_detector_status,
        _source_row_identity,
        _verified_finding_ids,
        _verify_plan,
    )

    source = pd.DataFrame(
        {
            "arbitrary_key": ["x1", "x2", "y1"],
            "measure": ["same", "same", "other"],
            "partition_name": ["left", "right", "right"],
        }
    )
    plan = {
        "original_file_sha256": "a" * 64,
        "expected_output_source_row_positions_sha256": _sha256_json([2]),
        "expected_output_source_row_identities_sha256": _sha256_json(
            [_source_row_identity("a" * 64, 2)]
        ),
        "applied_finding_ids": ["duplicate-without-canonical"],
        "action_results": [
            {
                "action": "exact_duplicate_keep_first",
                "applied_finding_ids": ["duplicate-without-canonical"],
            }
        ],
        "finding_snapshot": [
            {
                "id": "duplicate-without-canonical",
                "finding_type": "exact_duplicate",
                "evidence": {
                    "row_indices": [0, 1],
                    "hash_excluded_columns": ["arbitrary_key", "partition_name"],
                },
            }
        ],
        "duplicate_group_constraints": [
            {
                "finding_id": "duplicate-without-canonical",
                "source_row_positions": [0, 1],
                "source_row_identities": [
                    _source_row_identity("a" * 64, 0),
                    _source_row_identity("a" * 64, 1),
                ],
                "keep_first_source_row_position": 0,
                "keep_first_source_row_identity": _source_row_identity(
                    "a" * 64, 0
                ),
            }
        ],
        "excluded_feature_columns": [],
        "expected_final_row_count": 1,
        "expected_output_change": True,
        "split_updates": {},
    }
    output = source.iloc[[2]].reset_index(drop=True)
    verification = _verify_plan(
        output_frame=output,
        output_source_row_positions=[2],
        quarantine_frame=None,
        quarantine_source_row_positions=[],
        source_frame=source,
        plan=plan,
    )
    detector = _post_remediation_detector_results(
        output,
        {
            "split_column": None,
            "split_strategy": "none",
        },
    )
    assert detector["exact_duplicate"]["status"] == "passed"
    assert verification["checks"]["selected_exact_duplicate_groups_resolved"] is False
    _reconcile_selected_finding_detector_status(detector, plan, set())
    assert detector["exact_duplicate"]["status"] == "review_required"
    assert detector["exact_duplicate"]["selected_finding_verification_failed"] is True
    assert _verified_finding_ids(
        plan,
        {
            **verification["checks"],
            "output_source_identity_mapping_matches_plan": True,
            "output_source_identity_content_matches": True,
            "output_bytes_round_trip_matches": True,
            "source_sha256_unchanged": True,
            "final_sha256_matches_output": True,
            "output_schema_matches_expected": True,
            "output_row_count_matches_expected": True,
        },
        verification["finding_checks"],
    ) == []


def test_failed_identity_verification_agrees_in_report_manifest_and_detector_state(
    client, monkeypatch
):
    from app.services import remediation_service

    dataset = upload_csv(
        client,
        "failed identity report regression",
        "record,value\nk-1,same\nk-2,same\nk-3,unique\n",
    )
    frame = pd.read_csv(
        ORIGINAL_DIR / dataset["storage_filename"], dtype=str
    )
    duplicate_hash = hash_row(frame.drop(columns=["record"]).iloc[0])
    add_finding(
        dataset["id"],
        "failed-identity-duplicate",
        "exact_duplicate",
        {
            "hash": duplicate_hash,
            "duplicate_count": 2,
            "row_indices": [0, 1],
            "hash_excluded_columns": ["record"],
        },
    )
    result = preview(
        client,
        dataset["id"],
        [
            {
                "action": "exact_duplicate_keep_first",
                "finding_ids": ["failed-identity-duplicate"],
            }
        ],
    )

    original_transform = remediation_service._execute_transform

    def wrong_identity_mapping(source, plan):
        output, quarantine, _, quarantine_positions = original_transform(
            source, plan
        )
        # The file bytes still contain the actual kept-first output, but this
        # deliberately incorrect mapping says the later duplicate survived.
        return output, quarantine, [1, 2], quarantine_positions

    monkeypatch.setattr(
        remediation_service, "_execute_transform", wrong_identity_mapping
    )
    completed = execute(client, dataset["id"], result)
    assert completed.status_code == 201, completed.text
    operation = completed.json()
    verification = operation["plan"]["verification"]
    assert operation["status"] == "failed"
    assert verification["checks"]["selected_exact_duplicate_groups_resolved"] is False
    assert (
        verification["detector_results_after"]["exact_duplicate"]["status"]
        == "review_required"
    )
    assert operation["plan"]["verified_finding_ids"] == []
    assert operation["plan"]["final_status"] == "failed"

    report_response = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/report"
    )
    assert report_response.status_code == 200
    report = pd.read_csv(io.BytesIO(report_response.content), dtype=str)
    assert report.iloc[0]["status"] == "failed_verification"

    manifest_response = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/manifest"
    )
    assert manifest_response.status_code == 200
    manifest = manifest_response.json()
    assert manifest["final_status"] == "failed"
    assert manifest["verification"]["detector_results_after"][
        "exact_duplicate"
    ]["status"] == "review_required"
    assert manifest["verified_finding_ids"] == []
    assert manifest["unresolved_findings_count"] == 1

    db = app.db.session.TestingSessionLocal()
    try:
        finding = db.query(leakage_models.LeakageFinding).filter_by(
            id="failed-identity-duplicate"
        ).one()
        assert finding.status == "open"
    finally:
        db.close()


def test_contamination_cannot_pass_when_all_selected_copies_disappear():
    from app.services.remediation_service import (
        _post_remediation_detector_results,
        _reconcile_selected_finding_detector_status,
        _sha256_json,
        _source_row_identity,
        _verify_plan,
    )

    source = pd.DataFrame(
        {
            "record_code": ["c-1", "c-2", "c-3"],
            "match_key": ["same", "same", "unique"],
            "split_name": ["left", "right", "left"],
        }
    )
    source_hash = "c" * 64
    row_hash = hash_row(source[["match_key"]].iloc[0])
    expected_positions = [2]
    plan = {
        "original_file_sha256": source_hash,
        "expected_output_source_row_positions_sha256": _sha256_json(
            expected_positions
        ),
        "expected_output_source_row_identities_sha256": _sha256_json(
            [_source_row_identity(source_hash, 2)]
        ),
        "applied_finding_ids": ["contamination-without-retained-copy"],
        "finding_snapshot": [
            {
                "id": "contamination-without-retained-copy",
                "finding_type": "train_test_contamination",
                "evidence": {},
            }
        ],
        "action_results": [
            {
                "action": "exclude_contaminated_copies",
                "applied_finding_ids": [
                    "contamination-without-retained-copy"
                ],
            }
        ],
        "contamination_constraints": [
            {
                "finding_id": "contamination-without-retained-copy",
                "action": "exclude_contaminated_copies",
                "split_column": "split_name",
                "row_hash": row_hash,
                "matching_fields": ["match_key"],
                "retained_partition": "right",
                "retained_source_row_positions": [1],
                "retained_source_row_identities": [
                    _source_row_identity(source_hash, 1)
                ],
                "excluded_source_row_positions": [0],
                "excluded_source_row_identities": [
                    _source_row_identity(source_hash, 0)
                ],
            }
        ],
        "excluded_feature_columns": [],
        "expected_final_row_count": 1,
        "expected_output_change": True,
        "split_updates": {},
        "quarantine_source_row_positions": [],
    }
    output = source.iloc[[2]].reset_index(drop=True)
    verification = _verify_plan(
        output_frame=output,
        output_source_row_positions=expected_positions,
        quarantine_frame=None,
        quarantine_source_row_positions=[],
        source_frame=source,
        plan=plan,
    )
    detector = _post_remediation_detector_results(
        output,
        {"split_column": "split_name", "split_strategy": "existing"},
    )
    assert detector["train_test_contamination"]["status"] == "passed"
    assert (
        verification["checks"]["selected_contamination_groups_separated"]
        is False
    )
    assert (
        verification["finding_checks"][
            "contamination-without-retained-copy"
        ]["selected_contamination_group_policy_verified"]
        is False
    )
    _reconcile_selected_finding_detector_status(detector, plan, set())
    assert detector["train_test_contamination"]["status"] == "review_required"


def test_contamination_verification_survives_excluding_its_evidenced_feature(
    client,
):
    """Feature exclusion must not invalidate source-identity remediation proof."""
    dataset = upload_csv(
        client,
        "excluded contamination evidence",
        "record_token,target_label,leak_marker,partition\n"
        "source-train,positive,positive,train\n"
        "source-test,positive,positive,test\n",
    )
    source_path = ORIGINAL_DIR / dataset["storage_filename"]
    source_bytes = source_path.read_bytes()
    frame = pd.read_csv(
        source_path, dtype=str
    )
    duplicate_hash = hash_row(
        frame.drop(columns=["record_token", "partition"]).iloc[0]
    )
    contamination_hash = hash_row(frame[["leak_marker"]].iloc[0])
    add_finding(
        dataset["id"],
        "excluded-feature-duplicate",
        "exact_duplicate",
        {
            "hash": duplicate_hash,
            "duplicate_count": 2,
            "row_indices": [0, 1],
            "hash_excluded_columns": ["record_token", "partition"],
        },
    )
    add_finding(
        dataset["id"],
        "excluded-feature-contamination",
        "train_test_contamination",
        {
            "split_column": "partition",
            "detection": "configured_key_hash_overlap",
            "row_hash": contamination_hash,
            "splits": ["test", "train"],
            "row_indices": {"train": [0], "test": [1]},
            "matching_fields": ["leak_marker"],
        },
    )
    add_finding(
        dataset["id"],
        "excluded-feature-target",
        "target_leakage",
        {
            "target_column": "target_label",
            "feature_column": "leak_marker",
            "detection": "exact_target_duplicate",
            "matching_rows": 2,
            "total_valid_rows": 2,
        },
    )
    set_analysis_configuration(
        dataset["id"],
        target_column="target_label",
        entity_column=None,
        time_column=None,
        split_column="partition",
        split_strategy={"strategy": "existing"},
    )

    result = preview(
        client,
        dataset["id"],
        [
            {
                "action": "exact_duplicate_keep_first",
                "finding_ids": ["excluded-feature-duplicate"],
            },
            {
                "action": "exclude_contaminated_copies",
                "finding_ids": ["excluded-feature-contamination"],
                "split_column": "partition",
                "retained_partition": "train",
            },
            {
                "action": "exclude_target_features",
                "finding_ids": ["excluded-feature-target"],
                "target_column": "target_label",
                "feature_columns": ["leak_marker"],
            },
        ],
    )
    completed = execute(client, dataset["id"], result)
    assert completed.status_code == 201, completed.text
    operation = completed.json()
    verification = operation["plan"]["verification"]

    assert (
        verification["detector_results_after"]["train_test_contamination"][
            "remaining_condition_count"
        ]
        == 0
    )
    assert (
        verification["detector_results_after"]["train_test_contamination"][
            "status"
        ]
        == "passed"
    )
    assert (
        verification["checks"]["selected_contamination_groups_separated"]
        is True
    )
    assert verification["status"] == "verified"
    assert operation["status"] == "completed"
    assert (
        verification["finding_verification"][
            "excluded-feature-contamination"
        ]["status"]
        == "verified"
    )
    assert (
        verification["finding_verification"][
            "excluded-feature-contamination"
        ]["verification_basis"]
        == "source_row_identity_and_verified_projection_after_feature_exclusion"
    )
    assert operation["plan"]["verified_finding_ids"] == [
        "excluded-feature-contamination",
        "excluded-feature-duplicate",
        "excluded-feature-target",
    ]

    output = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/dataset"
    )
    assert output.status_code == 200
    cleaned = pd.read_csv(io.BytesIO(output.content), dtype=str)
    assert source_path.read_bytes() == source_bytes
    assert cleaned["record_token"].tolist() == ["source-train"]
    assert cleaned["partition"].tolist() == ["train"]
    assert cleaned["target_label"].tolist() == ["positive"]
    assert "leak_marker" not in cleaned.columns

    manifest = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/manifest"
    ).json()
    assert manifest["final_status"] == "fully_remediated_for_selected_rules"
    assert manifest["verification"]["checks"][
        "selected_contamination_groups_separated"
    ] is True
    assert manifest["verification"]["finding_verification"][
        "excluded-feature-contamination"
    ]["verification_basis"] == (
        "source_row_identity_and_verified_projection_after_feature_exclusion"
    )
    report = client.get(
        f"/api/v1/operations/{result['id']}/remediation-artifacts/report"
    )
    report_rows = pd.read_csv(io.BytesIO(report.content), dtype=str)
    statuses = dict(zip(report_rows["finding_id"], report_rows["status"]))
    assert statuses["excluded-feature-contamination"] == "included"
    db = app.db.session.TestingSessionLocal()
    try:
        finding = db.query(leakage_models.LeakageFinding).filter_by(
            id="excluded-feature-contamination"
        ).one()
        assert finding.status == "resolved"
    finally:
        db.close()


def test_remediation_endpoints_enforce_dataset_ownership(client):
    dataset = upload_csv(client, "foreign remediation", "id,value\n1,a\n2,a\n")
    db = app.db.session.TestingSessionLocal()
    try:
        other_user = models.User(
            id="another-owner",
            email="another-remediation-owner@example.test",
            display_name="Other",
            password_hash="test-only",
        )
        db.add(other_user)
        db.commit()
        saved = db.query(models.Dataset).filter_by(id=dataset["id"]).one()
        saved.owner_user_id = other_user.id
        db.commit()
    finally:
        db.close()
    response = client.post(
        f"/api/v1/datasets/{dataset['id']}/remediation-plans/preview",
        json={
            "actions": [
                {
                    "action": "review_only",
                    "selection_mode": "all_eligible",
                    "finding_type": "exact_duplicate",
                }
            ]
        },
    )
    assert response.status_code == 404


def test_review_only_can_create_a_manifest_without_claiming_finding_repaired(client):
    dataset = upload_csv(client, "review output", "id,value\n1,a\n2,b\n")
    add_finding(
        dataset["id"],
        "review-only-finding",
        "temporal_leakage",
        {"time_column": "event_time"},
    )
    result = preview(
        client,
        dataset["id"],
        [
            {
                "action": "review_only",
                "finding_ids": ["review-only-finding"],
            }
        ],
    )
    assert result["plan"]["applied_count"] == 0
    completed = execute(client, dataset["id"], result)
    assert completed.status_code == 201
    data = completed.json()
    assert data["plan"]["final_status"] == "review_required"
    assert data["plan"]["unresolved_findings_count"] == 1
    assert data["status"] == "completed"


@pytest.mark.parametrize(
    "bad_body",
    [
        {"actions": []},
        {
            "actions": [
                {
                    "action": "exclude_contaminated_copies",
                    "selection_mode": "all_eligible",
                    "finding_type": "entity_overlap",
                }
            ]
        },
        {
            "actions": [
                {
                    "action": "rebuild_group_split",
                    "finding_ids": ["id"],
                    "entity_column": "entity",
                    "split_column": "split",
                    "test_ratio": 1.0,
                    "random_seed": 0,
                }
            ]
        },
    ],
)
def test_schema_rejects_invalid_remediation_configuration(client, bad_body):
    dataset = upload_csv(client, "invalid configuration", "id,value\n1,a\n")
    response = client.post(
        f"/api/v1/datasets/{dataset['id']}/remediation-plans/preview",
        json=bad_body,
    )
    assert response.status_code == 422
