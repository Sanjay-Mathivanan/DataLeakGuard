"""Phase 5 regressions for target, temporal, and contamination detectors."""

from __future__ import annotations

import hashlib
import io

import pandas as pd

from app.utils.file_storage import ORIGINAL_DIR
from app.services.leakage_detection_service import analyze_target_leakage_features


def upload_frame(client, frame: pd.DataFrame, name: str) -> dict:
    response = client.post(
        "/api/v1/datasets",
        data={
            "name": name,
            "type": "tabular",
            "format": "CSV",
            "description": "Disposable Phase 5 detector regression fixture",
        },
        files={
            "file": (
                f"{name}.csv",
                frame.to_csv(index=False).encode("utf-8"),
                "text/csv",
            )
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def analyze(client, dataset_id: str, **configuration) -> dict:
    response = client.post(
        f"/api/v1/datasets/{dataset_id}/analyze/leakage",
        json={"configuration_confirmed": True, **configuration},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_near_exact_target_copy_is_reviewable_across_arbitrary_schema(client):
    target = ["north", "south"] * 50
    copied_feature = list(target)
    copied_feature[7] = "changed-a"
    copied_feature[82] = "changed-b"
    dataset = upload_frame(
        client,
        pd.DataFrame(
            {
                "response_group": target,
                "post_response_snapshot": copied_feature,
                "ordinary_measure": list(range(100)),
            }
        ),
        "near-copy classification fixture",
    )

    result = analyze(
        client,
        dataset["id"],
        target_column="response_group",
        split_strategy="none",
    )
    findings = [
        finding
        for finding in result["findings"]
        if finding["finding_type"] == "target_leakage"
        and finding["evidence"].get("feature_column") == "post_response_snapshot"
    ]

    assert len(findings) == 1
    evidence = findings[0]["evidence"]
    assert evidence["target_column"] == "response_group"
    assert evidence["detection"] == "near_exact_target_copy"
    assert evidence["classification"] == "suspected_near_exact_copy"
    assert evidence["matching_rows"] == 98
    assert evidence["total_valid_rows"] == 100
    assert evidence["mismatch_row_indices"] == [7, 82]
    assert result["detector_applicability"]["target_leakage"]["status"] == "evaluated"


def test_constant_target_copy_is_checked_before_variation_heuristics(client):
    dataset = upload_frame(
        client,
        pd.DataFrame(
            {
                "constant_label": ["ready"] * 4,
                "constant_label_snapshot": ["ready"] * 4,
                "unrelated_constant": ["other"] * 4,
            }
        ),
        "constant target fixture",
    )

    result = analyze(
        client,
        dataset["id"],
        target_column="constant_label",
        split_strategy="none",
    )
    exact_copies = [
        finding
        for finding in result["findings"]
        if finding["finding_type"] == "target_leakage"
        and finding["evidence"].get("feature_column") == "constant_label_snapshot"
    ]

    assert len(exact_copies) == 1
    assert exact_copies[0]["evidence"]["classification"] == "confirmed_exact_copy"
    assert not any(
        finding["finding_type"] == "target_leakage"
        and finding["evidence"].get("feature_column") == "unrelated_constant"
        for finding in result["findings"]
    )


def test_target_copy_comparison_normalizes_numeric_string_type_conversion():
    frame = pd.DataFrame(
        {
            "numeric_target": [1, 0, 2, 1],
            "text_snapshot": ["1.0", "0.0", "2.0", "1.0"],
        }
    )

    analysis = analyze_target_leakage_features(frame, "numeric_target")
    snapshot = next(
        candidate
        for candidate in analysis["candidates"]
        if candidate["evidence"]["feature_column"] == "text_snapshot"
    )

    assert snapshot["evidence"]["detection"] == "exact_target_duplicate"
    assert snapshot["evidence"]["matching_rows"] == 4


def test_missing_target_rows_are_excluded_but_keep_detector_in_review(client):
    dataset = upload_frame(
        client,
        pd.DataFrame(
            {
                "target_marker": ["yes", "no", None, "yes"],
                "target_snapshot": ["yes", "no", "yes", "yes"],
            }
        ),
        "target missing values fixture",
    )

    result = analyze(
        client,
        dataset["id"],
        target_column="target_marker",
        split_strategy="none",
    )
    finding = next(
        finding
        for finding in result["findings"]
        if finding["finding_type"] == "target_leakage"
        and finding["evidence"]["feature_column"] == "target_snapshot"
    )

    assert finding["evidence"]["matching_rows"] == 3
    assert finding["evidence"]["total_valid_rows"] == 3
    assert result["detector_applicability"]["target_leakage"]["status"] == "review_required"
    assert result["detector_applicability"]["target_leakage"]["missing_target_rows"] == 1


def test_majority_constant_feature_is_not_mistaken_for_near_exact_copy(client):
    dataset = upload_frame(
        client,
        pd.DataFrame(
            {
                "rare_positive_target": ["negative"] * 99 + ["positive"],
                "constant_majority_feature": ["negative"] * 100,
            }
        ),
        "imbalanced constant feature fixture",
    )

    result = analyze(
        client,
        dataset["id"],
        target_column="rare_positive_target",
        split_strategy="none",
    )

    assert not any(
        finding["finding_type"] == "target_leakage"
        for finding in result["findings"]
    )
    assert result["detector_applicability"]["target_leakage"]["status"] == "evaluated"


def test_profile_and_temporal_analysis_share_mixed_datetime_parsing(client):
    frame = pd.DataFrame(
        {
            "event_clock": [
                "2025-01-01T00:00:00Z",
                "2026-01-20 00:00:00",
                "2025-04-11T00:00:00+00:00",
                "2025-05-05 18:00:00",
            ],
            "partition_marker": ["train", "train", "test", "test"],
            "sample_measure": [1, 2, 3, 4],
        }
    )
    dataset = upload_frame(client, frame, "mixed datetime chronology fixture")

    profile = client.post(
        f"/api/v1/datasets/{dataset['id']}/profiling"
    )
    assert profile.status_code == 201, profile.text
    time_profile = next(
        column
        for column in profile.json()["profile"]["column_profiles"]
        if column["name"] == "event_clock"
    )
    assert time_profile["statistics"]["invalid_or_unparseable_count"] == 0
    assert time_profile["statistics"]["maximum"].startswith("2026-01-20")

    result = analyze(
        client,
        dataset["id"],
        split_strategy="existing",
        split_column="partition_marker",
        time_column="event_clock",
        temporal_objective="future_prediction",
    )
    applicability = result["detector_applicability"]["temporal_leakage"]
    temporal_findings = [
        finding
        for finding in result["findings"]
        if finding["finding_type"] == "temporal_leakage"
    ]

    assert applicability["status"] == "evaluated"
    assert applicability["invalid_or_missing_timestamp_rows"] == 0
    assert len(temporal_findings) == 1
    evidence = temporal_findings[0]["evidence"]
    assert evidence["splits"]["train"]["max_time"].startswith("2026-01-20")
    assert evidence["earlier_split"] == "train"
    assert evidence["later_split"] == "test"
    assert any(
        record["row_index"] == 1 and record["partition"] == "train"
        for record in evidence["affected_records"]
    )


def test_temporal_detector_marks_valid_chronology_clear_with_mixed_zones(client):
    dataset = upload_frame(
        client,
        pd.DataFrame(
            {
                "recorded_at": [
                    "2025-01-01T00:00:00Z",
                    "2025-01-02 00:00:00",
                    "2025-01-04T00:00:00+02:00",
                    "2025-01-05T00:00:00Z",
                ],
                "fold_name": ["training", "training", "testing", "testing"],
            }
        ),
        "valid mixed-zone chronology fixture",
    )

    result = analyze(
        client,
        dataset["id"],
        split_strategy="existing",
        split_column="fold_name",
        time_column="recorded_at",
        temporal_objective="future_prediction",
    )

    assert not any(
        finding["finding_type"] == "temporal_leakage"
        for finding in result["findings"]
    )
    assert result["detector_applicability"]["temporal_leakage"]["status"] == "evaluated"
    assert (
        result["detector_applicability"]["temporal_leakage"][
            "invalid_or_missing_timestamp_rows"
        ]
        == 0
    )


def test_invalid_and_missing_timestamps_are_not_reported_as_clear(client):
    dataset = upload_frame(
        client,
        pd.DataFrame(
            {
                "occurred_at": [
                    "2025-01-01",
                    "2025-01-02",
                    "2025-01-03",
                    "2025-01-04",
                    "2025-01-05",
                    "2025-01-06",
                    "2025-01-07",
                    "2025-01-08",
                    "not-a-date",
                    None,
                ],
                "partition_code": ["train"] * 5 + ["test"] * 5,
            }
        ),
        "incomplete timestamp fixture",
    )

    profile = client.post(f"/api/v1/datasets/{dataset['id']}/profiling")
    assert profile.status_code == 201, profile.text
    time_profile = next(
        column
        for column in profile.json()["profile"]["column_profiles"]
        if column["name"] == "occurred_at"
    )
    result = analyze(
        client,
        dataset["id"],
        split_strategy="existing",
        split_column="partition_code",
        time_column="occurred_at",
        temporal_objective="future_prediction",
    )

    assert time_profile["statistics"]["invalid_or_unparseable_count"] == 1
    assert time_profile["statistics"]["missing_timestamp_count"] == 1
    assert result["detector_applicability"]["temporal_leakage"]["status"] == "review_required"
    assert (
        result["detector_applicability"]["temporal_leakage"][
            "invalid_or_missing_timestamp_rows"
        ]
        == 2
    )


def test_unknown_partition_names_do_not_get_alphabetically_ordered(client):
    dataset = upload_frame(
        client,
        pd.DataFrame(
            {
                "event_time": [
                    "2025-01-01",
                    "2025-01-10",
                    "2025-01-02",
                    "2025-01-03",
                ],
                "partition_code": ["development", "development", "holdout", "holdout"],
            }
        ),
        "unknown chronology labels fixture",
    )

    result = analyze(
        client,
        dataset["id"],
        split_strategy="existing",
        split_column="partition_code",
        time_column="event_time",
        temporal_objective="future_prediction",
    )

    assert not any(
        finding["finding_type"] == "temporal_leakage"
        for finding in result["findings"]
    )
    assert result["detector_applicability"]["temporal_leakage"]["status"] == "review_required"
    assert result["detector_applicability"]["temporal_leakage"]["unrecognized_partition_values"]


def test_contamination_requires_exact_content_or_explicit_matching_keys(client):
    dataset = upload_frame(
        client,
        pd.DataFrame(
            {
                "sample_reference": ["row-1", "row-2", "row-3", "row-4"],
                "feature_signature": ["same-a", "same-a", "same-b", "same-c"],
                "measurement": [8, 8, 3, 5],
                "partition_marker": ["train", "test", "train", "test"],
            }
        ),
        "explicit contamination key fixture",
    )

    exact_content_result = analyze(
        client,
        dataset["id"],
        split_strategy="existing",
        split_column="partition_marker",
    )
    assert not any(
        finding["finding_type"] == "train_test_contamination"
        for finding in exact_content_result["findings"]
    )
    assert (
        exact_content_result["detector_applicability"]["train_test_contamination"][
            "matching_strategy"
        ]
        == "exact_row_content"
    )

    configured_key_result = analyze(
        client,
        dataset["id"],
        split_strategy="existing",
        split_column="partition_marker",
        contamination_key_columns=["feature_signature", "measurement"],
    )
    contamination = [
        finding
        for finding in configured_key_result["findings"]
        if finding["finding_type"] == "train_test_contamination"
    ]

    assert len(contamination) == 1
    assert contamination[0]["evidence"]["matching_fields"] == [
        "feature_signature",
        "measurement",
    ]
    assert contamination[0]["evidence"]["row_indices"] == {
        "test": [1],
        "train": [0],
    }
    assert (
        configured_key_result["detector_applicability"]["train_test_contamination"][
            "matching_strategy"
        ]
        == "user_configured_key"
    )


def test_exact_row_contamination_is_detected_and_no_match_stays_clear(client):
    exact_duplicates = upload_frame(
        client,
        pd.DataFrame(
            {
                "stable_reference": ["same", "same", "other", "unique"],
                "signal_value": [2, 2, 3, 4],
                "partition_tag": ["train", "test", "train", "test"],
            }
        ),
        "exact row contamination fixture",
    )
    exact_result = analyze(
        client,
        exact_duplicates["id"],
        split_strategy="existing",
        split_column="partition_tag",
    )
    assert len(
        [
            finding
            for finding in exact_result["findings"]
            if finding["finding_type"] == "train_test_contamination"
        ]
    ) == 1

    clean = upload_frame(
        client,
        pd.DataFrame(
            {
                "record_code": ["a", "b", "c", "d"],
                "feature_value": [1, 2, 3, 4],
                "partition_tag": ["train", "train", "test", "test"],
            }
        ),
        "clean partition fixture",
    )
    clean_result = analyze(
        client,
        clean["id"],
        split_strategy="existing",
        split_column="partition_tag",
    )
    assert not any(
        finding["finding_type"] == "train_test_contamination"
        for finding in clean_result["findings"]
    )
    assert (
        clean_result["detector_applicability"]["train_test_contamination"]["status"]
        == "evaluated"
    )


def test_near_target_copy_is_excluded_only_after_explicit_remediation(client):
    target = ["class-a", "class-b"] * 50
    copied_feature = list(target)
    copied_feature[11] = "different-a"
    copied_feature[72] = "different-b"
    dataset = upload_frame(
        client,
        pd.DataFrame(
            {
                "chosen_target": target,
                "suspected_snapshot": copied_feature,
                "retained_feature": list(range(100)),
            }
        ),
        "explicit target remediation fixture",
    )
    source_path = ORIGINAL_DIR / dataset["storage_filename"]
    source_hash_before = hashlib.sha256(source_path.read_bytes()).hexdigest()

    analysis = analyze(
        client,
        dataset["id"],
        target_column="chosen_target",
        split_strategy="none",
    )
    finding = next(
        finding
        for finding in analysis["findings"]
        if finding["finding_type"] == "target_leakage"
        and finding["evidence"].get("feature_column") == "suspected_snapshot"
    )

    preview = client.post(
        f"/api/v1/datasets/{dataset['id']}/remediation-plans/preview",
        json={
            "actions": [
                {
                    "action": "exclude_target_features",
                    "finding_ids": [finding["id"]],
                    "target_column": "chosen_target",
                    "feature_columns": ["suspected_snapshot"],
                }
            ]
        },
    )
    assert preview.status_code == 201, preview.text
    execution = client.post(
        f"/api/v1/datasets/{dataset['id']}/remediation-plans/{preview.json()['id']}/execute",
        json={
            "preview_token": preview.json()["plan"]["preview_token"],
            "confirmed": True,
        },
    )
    assert execution.status_code == 201, execution.text
    operation = execution.json()
    artifact = client.get(
        f"/api/v1/operations/{operation['id']}/remediation-artifacts/dataset"
    )
    assert artifact.status_code == 200, artifact.text
    output = pd.read_csv(io.BytesIO(artifact.content), dtype=str)

    assert "chosen_target" in output.columns
    assert "suspected_snapshot" not in output.columns
    assert output["chosen_target"].tolist() == target
    assert operation["plan"]["verification"]["checks"]["selected_target_preserved"]
    assert operation["plan"]["verification"]["checks"][
        "selected_target_features_excluded"
    ]
    assert operation["plan"]["verification"]["detector_results_after"][
        "target_leakage"
    ]["status"] == "passed"
    assert hashlib.sha256(source_path.read_bytes()).hexdigest() == source_hash_before


def test_mixed_timestamp_chronological_remediation_is_reverified(client):
    dataset = upload_frame(
        client,
        pd.DataFrame(
            {
                "observed_time": [
                    "2025-01-01T00:00:00Z",
                    "2026-01-20 00:00:00",
                    "2025-04-11T00:00:00+00:00",
                    "2025-05-05 18:00:00",
                ],
                "data_partition": ["train", "train", "test", "test"],
                "response_value": ["a", "b", "c", "d"],
            }
        ),
        "mixed timestamp remediation fixture",
    )
    source_path = ORIGINAL_DIR / dataset["storage_filename"]
    source_hash_before = hashlib.sha256(source_path.read_bytes()).hexdigest()

    analysis = analyze(
        client,
        dataset["id"],
        split_strategy="existing",
        split_column="data_partition",
        time_column="observed_time",
        temporal_objective="future_prediction",
    )
    temporal_finding = next(
        finding
        for finding in analysis["findings"]
        if finding["finding_type"] == "temporal_leakage"
    )
    preview = client.post(
        f"/api/v1/datasets/{dataset['id']}/remediation-plans/preview",
        json={
            "actions": [
                {
                    "action": "rebuild_chronological_split",
                    "finding_ids": [temporal_finding["id"]],
                    "time_column": "observed_time",
                    "split_column": "data_partition",
                    "cutoff": "2025-01-02T00:00:00Z",
                }
            ]
        },
    )
    assert preview.status_code == 201, preview.text
    execution = client.post(
        f"/api/v1/datasets/{dataset['id']}/remediation-plans/{preview.json()['id']}/execute",
        json={
            "preview_token": preview.json()["plan"]["preview_token"],
            "confirmed": True,
        },
    )
    assert execution.status_code == 201, execution.text
    operation = execution.json()
    verification = operation["plan"]["verification"]

    assert verification["checks"]["chronological_order_verified"]
    assert verification["detector_results_after"]["temporal_leakage"]["status"] == "passed"
    assert hashlib.sha256(source_path.read_bytes()).hexdigest() == source_hash_before
