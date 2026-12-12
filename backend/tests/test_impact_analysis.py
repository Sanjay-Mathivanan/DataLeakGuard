import hashlib
import json
import uuid

from app.db import models, session
from app.db.leakage_models import LeakageFinding
from app.utils.file_storage import compute_file_sha256


def _dataset(owner_id: str, name: str, columns: list[str]) -> models.Dataset:
    return models.Dataset(
        name=name,
        type="tabular",
        format="CSV",
        sample_count=4,
        feature_count=len(columns),
        status="ready",
        columns=[{"name": column} for column in columns],
        owner_user_id=owner_id,
    )


def _operation_metadata(positions: list[int]) -> dict:
    digest = hashlib.sha256(
        json.dumps(positions, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return {
        "row_identity_scheme": "source_sha256_plus_zero_based_position_v1",
        "affected_source_row_positions": positions,
        "affected_source_row_positions_sha256": digest,
        "execution_status": "fully_remediated_for_selected_rules",
        "verification": {"all_checks_passed": True},
    }


def test_dataset_impact_contract_preserves_legacy_metrics_and_deduplicates_rows(
    client, test_db
):
    db = session.TestingSessionLocal()
    try:
        owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
        first = _dataset(owner.id, "synthetic-schema-alpha", ["signal_a", "outcome_a", "fold_a"])
        second = _dataset(owner.id, "synthetic-schema-beta", ["measure_b", "label_b", "cohort_b"])
        db.add_all([first, second])
        db.flush()
        db.add_all([
            LeakageFinding(
                dataset_id=first.id, finding_type="target_leakage", severity="high",
                status="resolved", description="synthetic evidence", evidence={},
            ),
            LeakageFinding(
                dataset_id=first.id, finding_type="entity_overlap", severity="medium",
                status="open", description="synthetic evidence", evidence={},
            ),
            models.RepairRecord(
                dataset_id=first.id, operation_type="repair", status="completed",
                input_file_sha256="a" * 64, output_file_sha256="b" * 64,
                affected_rows=2, operation_metadata=_operation_metadata([1, 2]),
            ),
            models.RepairRecord(
                dataset_id=first.id, operation_type="repair", status="completed",
                input_file_sha256="a" * 64, output_file_sha256="c" * 64,
                affected_rows=2, operation_metadata=_operation_metadata([2, 3]),
            ),
        ])
        db.commit()
        first_id, second_id = first.id, second.id
    finally:
        db.close()

    alpha = client.get(f"/api/v1/impact-metrics/{first_id}")
    assert alpha.status_code == 200, alpha.text
    payload = alpha.json()
    assert payload["metrics"] == {
        "findings_total": 2,
        "findings_open": 1,
        "findings_high_severity": 1,
        "operations_total": 2,
        "operations_completed": 2,
        "affected_rows": 4,
    }
    analysis = payload["analysis"]
    assert analysis["schema_version"] == "1.0"
    assert analysis["scope"] == {"type": "dataset", "dataset_id": first_id}
    assert analysis["analysis_id"] == payload["id"]
    assert analysis["created_at"]
    assert analysis["selected_repaired_artifact"]["status"] == "not_selected"
    assert analysis["findings"]["recorded_resolved"] == 1
    assert analysis["findings"]["verified_resolved"]["status"] == "unavailable"
    assert analysis["findings"]["by_detector_type"] == {
        "target_leakage": 1, "entity_overlap": 1
    }
    assert analysis["rows"]["unique_affected"]["value"] == 3
    assert analysis["rows"]["original_count"]["value"] is None

    beta = client.get(f"/api/v1/impact-metrics/{second_id}")
    assert beta.status_code == 200, beta.text
    assert beta.json()["analysis"]["findings"]["persisted_total"] == 0
    assert beta.json()["analysis"]["operations"]["affected_rows_operation_sum"] == 0


def test_impact_marks_legacy_row_identity_unavailable(client, test_db):
    db = session.TestingSessionLocal()
    try:
        owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
        dataset = _dataset(owner.id, "synthetic-legacy", ["feature", "target", "partition"])
        db.add(dataset)
        db.flush()
        db.add(models.RepairRecord(
            dataset_id=dataset.id, operation_type="repair", status="completed",
            input_file_sha256="d" * 64, output_file_sha256="e" * 64,
            affected_rows=5, operation_metadata={"legacy": True},
        ))
        db.commit()
        dataset_id = dataset.id
    finally:
        db.close()

    response = client.get(f"/api/v1/impact-metrics/{dataset_id}")
    assert response.status_code == 200, response.text
    identity = response.json()["analysis"]["rows"]["unique_affected"]
    assert identity["value"] is None
    assert identity["status"] == "unavailable"
    assert identity["unavailable_operation_count"] == 1


def test_selected_verified_repair_reports_artifact_row_and_quality_evidence(
    client, test_db, isolated_storage
):
    original_dir = next(path for source, path in isolated_storage.items() if source.name == "original")
    processed_dir = next(path for source, path in isolated_storage.items() if source.name == "processed")
    original_path = original_dir / "synthetic-original.csv"
    output_path = processed_dir / "synthetic-repaired.csv"
    original_path.write_text("signal_x,target_y,partition_z\n1,A,learn\n1,A,learn\n2,B,holdout\n", encoding="utf-8")
    output_path.write_text("signal_x,target_y,partition_z\n1,A,learn\n2,B,holdout\n", encoding="utf-8")
    original_hash = compute_file_sha256(original_path)
    output_hash = compute_file_sha256(output_path)

    db = session.TestingSessionLocal()
    try:
        owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
        dataset = _dataset(owner.id, "synthetic-selected-repair", ["signal_x", "target_y", "partition_z"])
        dataset.profile = {
            "analysis_columns": {
                "configuration_confirmed": True,
                "split_column": "partition_z",
                "target_column": "target_y",
                "entity_columns": [],
                "duplicate_exclusion_columns": [],
                "contamination_key_columns": [],
            }
        }
        dataset.storage_filename = original_path.name
        dataset.file_sha256 = original_hash
        db.add(dataset)
        db.flush()
        metadata = {
            "verification": {"all_checks_passed": True},
            "artifact_lineage": {
                "parent_operation_id": None,
                "parent_sha256": original_hash,
                "output_sha256": output_hash,
            },
        }
        operation = models.RepairRecord(
            dataset_id=dataset.id,
            operation_type="consolidated_remediation",
            status="completed",
            input_file_sha256=original_hash,
            output_file_sha256=output_hash,
            output_filename=output_path.name,
            affected_rows=1,
            operation_metadata=metadata,
        )
        db.add(operation)
        db.commit()
        dataset_id, operation_id = dataset.id, operation.id
    finally:
        db.close()

    response = client.get(
        f"/api/v1/impact-metrics/{dataset_id}",
        params={"repair_operation_id": operation_id},
    )
    assert response.status_code == 200, response.text
    analysis = response.json()["analysis"]
    assert analysis["repair_lineage"]["status"] == "verified"
    assert analysis["repair_lineage"]["operation_ids"] == [operation_id]
    assert analysis["rows"]["original_count"]["value"] == 3
    assert analysis["rows"]["selected_source_count"]["value"] == 3
    assert analysis["rows"]["retained_count"]["value"] == 2
    assert analysis["rows"]["net_row_count_change"]["value"] == -1
    assert analysis["rows"]["retention_rate"]["value"] == 2 / 3
    assert analysis["rows"]["removed_count"]["status"] == "unavailable"
    assert analysis["dataset_quality"]["columns_before"] == 3
    assert analysis["dataset_quality"]["duplicate_rows_before"] == 1
    assert analysis["dataset_quality"]["duplicate_rows_after"] == 0
    assert analysis["partition_impact"]["before"]["partition_counts"] == {
        "holdout": 1, "learn": 2
    }
    assert analysis["partition_impact"]["after"]["partition_counts"] == {
        "holdout": 1, "learn": 1
    }


def test_explicit_verification_scans_selected_artifact_without_mutating_findings(
    client, test_db, isolated_storage
):
    original_dir = next(path for source, path in isolated_storage.items() if source.name == "original")
    processed_dir = next(path for source, path in isolated_storage.items() if source.name == "processed")
    original_path = original_dir / "verification-original.csv"
    output_path = processed_dir / "verification-repaired.csv"
    original_path.write_text(
        "measure_q,label_r,fold_s\n1,A,learn\n1,A,learn\n2,B,holdout\n",
        encoding="utf-8",
    )
    output_path.write_text(
        "measure_q,label_r,fold_s\n1,A,learn\n2,B,holdout\n",
        encoding="utf-8",
    )
    original_hash = compute_file_sha256(original_path)
    output_hash = compute_file_sha256(output_path)
    db = session.TestingSessionLocal()
    try:
        owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
        dataset = _dataset(owner.id, "verification-schema", ["measure_q", "label_r", "fold_s"])
        dataset.storage_filename = original_path.name
        dataset.file_sha256 = original_hash
        dataset.profile = {
            "analysis_columns": {
                "configuration_confirmed": True,
                "entity_columns": [],
                "duplicate_exclusion_columns": [],
                "contamination_key_columns": [],
                "split_column": "fold_s",
                "target_column": "label_r",
                "time_column": None,
                "temporal_objective": None,
            }
        }
        db.add(dataset)
        db.flush()
        operation = models.RepairRecord(
            dataset_id=dataset.id,
            operation_type="consolidated_remediation",
            status="completed",
            input_file_sha256=original_hash,
            output_file_sha256=output_hash,
            output_filename=output_path.name,
            affected_rows=1,
            operation_metadata={
                "verification": {"all_checks_passed": True},
                "artifact_lineage": {
                    "parent_operation_id": None,
                    "parent_sha256": original_hash,
                    "output_sha256": output_hash,
                },
            },
        )
        db.add(operation)
        db.commit()
        dataset_id, operation_id = dataset.id, operation.id
    finally:
        db.close()

    response = client.post(
        f"/api/v1/impact-metrics/{dataset_id}/verify",
        json={"repair_operation_id": operation_id},
    )
    assert response.status_code == 200, response.text
    evidence = response.json()["analysis"]
    assert evidence["execution_status"] == "completed"
    assert evidence["before"]["by_detector"].get("exact_duplicate", 0) >= 1
    assert evidence["after"]["by_detector"].get("exact_duplicate", 0) == 0
    assert evidence["comparable_net_finding_reduction_rate"] > 0
    assert evidence["verified_resolved_findings"]["status"] == "unavailable"
    exact_duplicate = evidence["detectors"]["exact_duplicate"]
    assert exact_duplicate["original_scan_count"]["status"] == "measured"
    assert exact_duplicate["original_scan_count"]["value"] >= 1
    assert exact_duplicate["repaired_scan_count"] == {
        "value": 0,
        "status": "measured",
        "reason": None,
    }
    assert exact_duplicate["comparison"]["status"] in {"comparable", "not_compared"}
    assert exact_duplicate["identity_matching"]["status"] in {
        "measured", "partially_available", "unavailable",
    }
    db = session.TestingSessionLocal()
    try:
        assert db.query(LeakageFinding).filter_by(dataset_id=dataset_id).count() == 0
        saved = db.query(models.ImpactMetric).filter_by(dataset_id=dataset_id).one()
        assert saved.metrics_json["analysis_verification"]["kind"] == "artifact_leakage_verification"
        assert saved.metrics_json["findings_total"] == 0
    finally:
        db.close()

    summary = client.get(
        f"/api/v1/impact-metrics/{dataset_id}",
        params={"repair_operation_id": operation_id},
    )
    assert summary.status_code == 200, summary.text
    verified_analysis = summary.json()["analysis"]
    assert verified_analysis["leakage_verification"]["execution_status"] == "completed"
    assert verified_analysis["findings"]["verified_resolved"]["status"] == (
        verified_analysis["leakage_verification"]["verified_resolved_findings"]["status"]
    )
    assert verified_analysis["findings"]["verified_resolved"]["value"] == (
        verified_analysis["leakage_verification"]["verified_resolved_findings"]["value"]
    )
    assert verified_analysis["findings"]["verified_residual_count"]["value"] == (
        verified_analysis["leakage_verification"]["residual_matched_findings"]["value"]
    )
    assert verified_analysis["findings"]["residual_scan_findings"]["value"] == (
        verified_analysis["leakage_verification"]["residual_findings"]
    )

    report = client.post(
        "/api/v1/reports",
        json={
            "dataset_id": dataset_id,
            "repair_operation_id": operation_id,
            "title": "Selected artifact assurance evidence",
        },
    )
    assert report.status_code == 201, report.text
    report_content = report.json()["content"]
    phase7 = report_content["dataset_reports"][0]["phase7_evidence"]
    assert phase7["scope"]["repair_operation_id"] == operation_id
    assert phase7["scope"]["selected_repaired_artifact"]["sha256"] == output_hash
    assert phase7["impact_analysis"]["rows"]["original_count"]["value"] == 3
    report_verification = phase7["leakage_verification"]
    assert report_verification["execution_status"] == "completed"
    assert report_verification["detectors"]["exact_duplicate"]["repaired_scan_count"]["value"] == 0
    assert report_verification["before_scan"]["by_detector"]["exact_duplicate"] >= 1
    assert report_verification["after_scan"]["by_detector"].get("exact_duplicate", 0) == 0
    assert report_verification["verification_id"] == phase7["impact_analysis_reference"]["analysis_id"]
    assert report_verification["persisted_at"]
    report_findings = phase7["impact_analysis"]["findings"]
    assert report_findings["verified_resolved"]["status"] == (
        report_verification["verified_resolved_findings"]["status"]
    )
    assert report_findings["verified_resolved"]["value"] == (
        report_verification["verified_resolved_findings"]["value"]
    )
    assert "finding_identities" not in json.dumps(report_verification)
    assert report_content["scope"]["repair_operation_id"] == operation_id
    downloaded = client.get(
        f"/api/v1/reports/{report.json()['id']}/download?format=json"
    )
    assert downloaded.status_code == 200
    assert json.loads(downloaded.content) == report_content

    # A changed detector configuration invalidates reuse of the old scan, but
    # the already-generated report remains an immutable historical snapshot.
    db = session.TestingSessionLocal()
    try:
        persisted_dataset = db.query(models.Dataset).filter_by(id=dataset_id).one()
        changed_profile = dict(persisted_dataset.profile)
        changed_configuration = dict(changed_profile["analysis_columns"])
        changed_configuration["target_column"] = "different_target"
        changed_profile["analysis_columns"] = changed_configuration
        persisted_dataset.profile = changed_profile
        db.commit()
    finally:
        db.close()
    changed_scope = client.get(
        f"/api/v1/impact-metrics/{dataset_id}",
        params={"repair_operation_id": operation_id},
    )
    assert changed_scope.status_code == 200, changed_scope.text
    assert changed_scope.json()["analysis"]["leakage_verification"]["status"] == "not_performed"
    historical = client.get(f"/api/v1/reports/{report.json()['id']}")
    assert historical.status_code == 200
    assert historical.json()["content"] == report_content


def test_selected_repair_rejects_cyclic_and_missing_parent_lineage(client, test_db):
    db = session.TestingSessionLocal()
    try:
        owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
        cyclic_dataset = _dataset(owner.id, "synthetic-cyclic-lineage", ["x", "target"])
        cyclic_dataset.file_sha256 = "a" * 64
        missing_dataset = _dataset(owner.id, "synthetic-missing-ancestor", ["measure", "label"])
        missing_dataset.file_sha256 = "c" * 64
        db.add_all([cyclic_dataset, missing_dataset])
        db.flush()
        cycle_a_id, cycle_b_id = str(uuid.uuid4()), str(uuid.uuid4())
        cycle_a = models.RepairRecord(
            id=cycle_a_id,
            dataset_id=cyclic_dataset.id,
            operation_type="synthetic",
            status="completed",
            input_file_sha256="b" * 64,
            output_file_sha256="a" * 64,
            output_filename="unused-cycle-a.csv",
            operation_metadata={
                "verification": {"all_checks_passed": True},
                "artifact_lineage": {
                    "parent_operation_id": cycle_b_id,
                    "parent_sha256": "b" * 64,
                    "output_sha256": "a" * 64,
                },
            },
        )
        cycle_b = models.RepairRecord(
            id=cycle_b_id,
            dataset_id=cyclic_dataset.id,
            operation_type="synthetic",
            status="completed",
            input_file_sha256="a" * 64,
            output_file_sha256="b" * 64,
            output_filename="unused-cycle-b.csv",
            operation_metadata={
                "verification": {"all_checks_passed": True},
                "artifact_lineage": {
                    "parent_operation_id": cycle_a_id,
                    "parent_sha256": "a" * 64,
                    "output_sha256": "b" * 64,
                },
            },
        )
        missing_parent_id = str(uuid.uuid4())
        missing_parent = models.RepairRecord(
            dataset_id=missing_dataset.id,
            operation_type="synthetic",
            status="completed",
            input_file_sha256="d" * 64,
            output_file_sha256="e" * 64,
            output_filename="unused-missing-parent.csv",
            operation_metadata={
                "verification": {"all_checks_passed": True},
                "artifact_lineage": {
                    "parent_operation_id": missing_parent_id,
                    "parent_sha256": "d" * 64,
                    "output_sha256": "e" * 64,
                },
            },
        )
        db.add_all([cycle_a, cycle_b, missing_parent])
        db.commit()
        cyclic_id, missing_dataset_id, missing_operation_id = (
            cyclic_dataset.id,
            missing_dataset.id,
            missing_parent.id,
        )
    finally:
        db.close()

    cyclic = client.get(
        f"/api/v1/impact-metrics/{cyclic_id}",
        params={"repair_operation_id": cycle_a_id},
    )
    assert cyclic.status_code == 409
    assert "cyclic" in cyclic.json()["detail"].casefold()

    missing = client.get(
        f"/api/v1/impact-metrics/{missing_dataset_id}",
        params={"repair_operation_id": missing_operation_id},
    )
    assert missing.status_code == 409
    assert "parent is missing" in missing.json()["detail"].casefold()


def test_comparison_api_accepts_different_models_only_for_explicit_model_mode(
    client, test_db
):
    db = session.TestingSessionLocal()
    try:
        owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
        dataset = _dataset(owner.id, "synthetic-evaluation", ["measure", "label", "fold"])
        model_before = models.ModelArtifact(
            owner_user_id=owner.id, name="before", storage_filename="not-opened-a",
            original_filename="before.onnx", sha256="1" * 64, size_bytes=1,
        )
        model_after = models.ModelArtifact(
            owner_user_id=owner.id, name="after", storage_filename="not-opened-b",
            original_filename="after.onnx", sha256="2" * 64, size_bytes=1,
        )
        db.add_all([dataset, model_before, model_after])
        db.flush()
        evidence = {
            "dataset_id": dataset.id,
            "evaluated_samples": 4,
            "target_column": "label",
            "partition_column": "fold",
            "evaluation_label": "holdout",
            "feature_columns": ["measure"],
            "task_type": "classification",
            "output_interpretation": "direct_class_labels",
            "preprocessing": "none",
            "class_labels": ["no", "yes"],
            "positive_class": "yes",
            "decision_threshold": 0.5,
            "metric_definitions": {"averages": "macro"},
            "evidence_origin": "locally_executed_evaluation",
            "source": {
                "kind": "original_dataset",
                "operation_id": None,
                "sha256": "a" * 64,
            },
        }
        evaluations = []
        for artifact, accuracy in ((model_before, 0.75), (model_after, 1.0)):
            evaluations.append(models.ModelEvaluation(
                owner_user_id=owner.id,
                model_artifact_id=artifact.id,
                dataset_id=dataset.id,
                evaluation_type="baseline",
                split_strategy="existing",
                split_config={"partition_column": "fold", "test_label": "holdout"},
                target_column="label",
                metrics_json={
                    "accuracy": accuracy,
                    "confusion_matrix": [[3, 1], [0, 2 if accuracy < 1 else 1]],
                    "task_type": "classification",
                    "evaluation_evidence": {
                        **evidence,
                        "model_id": artifact.id,
                        "model_sha256": artifact.sha256,
                    },
                },
                status="completed",
            ))
        db.add_all(evaluations)
        db.commit()
        before_id, after_id = (item.id for item in evaluations)
    finally:
        db.close()

    body = {
        "baseline_evaluation_id": before_id,
        "corrected_evaluation_id": after_id,
    }
    strict = client.post("/api/v1/model-evaluations/compare", json=body)
    assert strict.status_code == 201, strict.text
    assert strict.json()["comparison_json"]["compatibility"]["status"] == "DESCRIPTIVE_ONLY"
    same_evaluation = client.post(
        "/api/v1/model-evaluations/compare",
        json={
            "baseline_evaluation_id": before_id,
            "corrected_evaluation_id": before_id,
        },
    )
    assert same_evaluation.status_code == 422
    purpose_aware = client.post(
        "/api/v1/model-evaluations/compare",
        json={**body, "comparison_mode": "model_versus_model"},
    )
    assert purpose_aware.status_code == 201, purpose_aware.text
    comparison = purpose_aware.json()["comparison_json"]
    assert comparison["compatibility"]["status"] == "DESCRIPTIVE_ONLY"
    assert comparison["metric_deltas"]["accuracy"] is None
    assert comparison["compatibility"]["causal_claim_supported"] is False
    assert comparison["confusion_matrix_comparison"] is None
    assert "purpose_specific_verified_evidence" in comparison["compatibility"]["failed_conditions"]

    comparison_modes = [
        "strict_identical_population",
        "verified_matched_record",
        "remediation_impact",
        "retraining_impact",
        "model_versus_model",
        "partition_impact",
        "descriptive",
    ]
    for mode in comparison_modes:
        response = client.post(
            "/api/v1/model-evaluations/compare",
            json={**body, "comparison_mode": mode},
        )
        assert response.status_code == 201, (mode, response.text)
        result = response.json()["comparison_json"]
        compatibility = result["compatibility"]
        assert result["comparison_mode"] == mode
        assert compatibility["comparison_mode"] == mode
        assert isinstance(compatibility.get("reasons"), list)
        assert compatibility["status"] in {
            "COMPARABLE", "DESCRIPTIVE_ONLY", "MATCHED_COMPARISON_UNAVAILABLE"
        }
        if compatibility["status"] != "COMPARABLE":
            assert result["confusion_matrix_comparison"] is None
            assert set(result["metric_deltas"].values()) <= {None}

    unsupported = client.post(
        "/api/v1/model-evaluations/compare",
        json={**body, "comparison_mode": "assume_improvement"},
    )
    assert unsupported.status_code == 422
