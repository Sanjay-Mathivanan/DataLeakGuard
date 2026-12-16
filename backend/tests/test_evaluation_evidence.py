import hashlib
import json
import uuid
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.db import models, session
from app.services import evaluation_execution
from app.services.evaluation_evidence import (
    _evidence_path,
    load_prediction_evidence,
    matched_metrics,
    persist_prediction_evidence,
)
from app.services.remediation_service import _source_row_identity
from app.services.evaluation_service import compare_evaluations
from app.utils import artifact_storage, file_storage


@pytest.fixture
def model_vault(tmp_path, monkeypatch):
    path = tmp_path / "evaluation-models"
    path.mkdir()
    monkeypatch.setattr(artifact_storage, "MODEL_DIR", path)
    return path


def test_actual_evaluation_path_persists_aligned_private_evidence(
    test_db, model_vault, monkeypatch
):
    db = session.TestingSessionLocal()
    owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
    csv_data = (
        "reading,outcome,fold\n"
        "7,0,train\n"
        "1,0,holdout\n"
        "9,1,train\n"
        "3,1,holdout\n"
    ).encode()
    filename, _, source_hash = file_storage.save_upload_file(
        csv_data, "synthetic-evaluation.csv", "tabular"
    )
    dataset = models.Dataset(
        name="synthetic-evidence-fixture",
        type="tabular",
        format="CSV",
        sample_count=4,
        feature_count=1,
        class_count=2,
        status="ready",
        storage_filename=filename,
        file_sha256=source_hash,
        columns=[{"name": name} for name in ("reading", "outcome", "fold")],
        owner_user_id=owner.id,
    )
    model_bytes = b"fixture-only-model-bytes"
    model_name, model_hash, size = artifact_storage.save_model_artifact(
        model_bytes, "fixture.model"
    )
    model = models.ModelArtifact(
        owner_user_id=owner.id,
        name="fixture-model",
        version="fixture",
        storage_filename=model_name,
        original_filename="fixture.model",
        format="PyTorch",
        sha256=model_hash,
        size_bytes=size,
        metadata_json={},
    )
    db.add_all([dataset, model])
    db.commit()
    db.refresh(dataset)
    db.refresh(model)
    evaluation = models.ModelEvaluation(
        owner_user_id=owner.id,
        model_artifact_id=model.id,
        dataset_id=dataset.id,
        evaluation_type="baseline",
        split_strategy="existing",
        split_config={
            "feature_columns": ["reading"],
            "input_name": "input",
            "input_dtype": "float32",
            "task_type": "binary_classification",
            "output_interpretation": "direct_class_labels",
            "class_labels": ["0", "1"],
            "partition_column": "fold",
            "evaluation_label": "holdout",
            "batch_size": 1,
        },
        target_column="outcome",
        status="pending",
    )
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)

    class FakeWorker:
        def discover(self, *_args, **_kwargs):
            return {"signature": {
                "inputs": [{"name": "input", "type": "tensor(float)", "shape": [None, 1]}],
                "outputs": [{"name": "scores", "shape": [None, 1]}],
            }}

        def predict(self, _bytes, _hash, _format, vectors, _architecture=None):
            tensor = vectors[0]["inputs"]["input"]
            values = tensor["values"]
            count = tensor["shape"][0]
            encoded = [0 if values[i] < 2 else 1 for i in range(count)]
            return {"vectors": [{
                "status": "PASS",
                "output": {
                    "dtype": "float32",
                    "shape": [count],
                    "values": encoded,
                },
            }], "execution": {"isolation": "test-double"}}

    monkeypatch.setattr(evaluation_execution, "DockerWorker", FakeWorker)
    try:
        metrics = evaluation_execution.run_fixed_model_evaluation(
            db, evaluation, owner.id
        )
        evaluation.metrics_json = metrics
        evidence = load_prediction_evidence(evaluation)
        assert metrics["evaluated_samples"] == 2
        assert evidence["identity_scope"] == "original_dataset"
        assert evidence["record_ids"] == [
            _source_row_identity(source_hash, 1),
            _source_row_identity(source_hash, 3),
        ]
        assert evidence["targets"] == ["0", "1"]
        assert evidence["predictions"] == ["0", "1"]
        assert evidence["population_digest"] == metrics["evaluation_evidence"][
            "prediction_evidence"
        ]["population_digest"]
        assert len(metrics["evaluation_evidence"]["prediction_evidence"]) < 10
    finally:
        db.close()


def _stored_evidence(eval_id, owner, dataset, model, source_hash, ids, targets, predictions):
    source = {"kind": "original_dataset", "dataset_id": dataset, "sha256": source_hash}
    ref = persist_prediction_evidence(
        evaluation_id=eval_id,
        owner_id=owner,
        dataset_id=dataset,
        model_id=model,
        model_sha256=hashlib.sha256(model.encode()).hexdigest(),
        source=source,
        original_sha256=source_hash,
        record_ids=ids,
        identity_scope="original_dataset",
        targets=targets,
        predictions=predictions,
        protocol={
            "task_type": "binary_classification",
            "target_column": "response",
            "class_labels": ["no", "yes"],
            "positive_class": "yes",
            "decision_threshold": 0.5,
            "metric_definitions": {"averages": "macro and support-weighted"},
        },
    )
    return SimpleNamespace(
        id=eval_id,
        owner_user_id=owner,
        dataset_id=dataset,
        model_artifact_id=model,
        split_config={
            "task_type": "binary_classification",
            "source_operation_id": None,
        },
        target_column="response",
        metrics_json={"evaluation_evidence": {
            "model_id": model,
            "source": source,
            "model_sha256": hashlib.sha256(model.encode()).hexdigest(),
            "dataset_id": dataset,
            "prediction_evidence": ref,
        }},
    )


def test_matched_metrics_recompute_actual_intersection_and_coverages(isolated_storage):
    identities = [hashlib.sha256(f"row-{i}".encode()).hexdigest() for i in range(4)]
    baseline = _stored_evidence(
        str(uuid.uuid4()), "owner", "dataset", "model-a", "a" * 64,
        identities[:3], ["no", "yes", "yes"], ["no", "no", "yes"],
    )
    corrected = _stored_evidence(
        str(uuid.uuid4()), "owner", "dataset", "model-b", "b" * 64,
        identities[1:], ["yes", "yes", "no"], ["yes", "yes", "no"],
    )
    left = load_prediction_evidence(baseline)
    right = load_prediction_evidence(corrected)
    result = matched_metrics(left, right)
    assert result["population_relationship"] == "partially_overlapping"
    assert result["matched_record_count"] == 2
    assert result["baseline_only_record_count"] == 1
    assert result["corrected_only_record_count"] == 1
    assert result["baseline_population_coverage"] == pytest.approx(2 / 3)
    assert result["corrected_population_coverage"] == pytest.approx(2 / 3)
    assert result["baseline_metrics"]["accuracy"] == 0.5
    assert result["corrected_metrics"]["accuracy"] == 1.0


def test_partial_population_acceptance_fixture_recomputes_matched_metrics_from_predictions(isolated_storage):
    """Synthetic non-domain fixture matching the manually observed 25/20 shape."""
    identities = [
        hashlib.sha256(f"synthetic-record-{index}".encode()).hexdigest()
        for index in range(25)
    ]
    targets = ["no"] * 14 + ["yes"] * 6 + ["no"] + ["yes"] * 4
    baseline_predictions = list(targets)
    baseline_predictions[0] = "yes"
    corrected_predictions = list(baseline_predictions[:20])
    protocol_labels = ["no", "yes"]
    shared_hash = hashlib.sha256(b"model-shared").hexdigest()
    baseline = _stored_evidence(
        str(uuid.uuid4()), "owner", "dataset-synthetic", "model-shared", "a" * 64,
        identities, targets, baseline_predictions,
    )
    corrected = _stored_evidence(
        str(uuid.uuid4()), "owner", "dataset-synthetic", "model-shared", "b" * 64,
        identities[:20], targets[:20], corrected_predictions,
    )
    baseline_loaded = load_prediction_evidence(baseline)
    corrected_loaded = load_prediction_evidence(corrected)
    matched = matched_metrics(baseline_loaded, corrected_loaded)
    full_baseline_metrics = evaluation_execution._classification_metrics(
        targets, baseline_predictions, protocol_labels
    )
    full_corrected_metrics = evaluation_execution._classification_metrics(
        targets[:20], corrected_predictions, protocol_labels
    )

    assert baseline_loaded["model_id"] == corrected_loaded["model_id"] == "model-shared"
    assert baseline_loaded["model_sha256"] == corrected_loaded["model_sha256"] == shared_hash
    assert full_baseline_metrics["accuracy"] == pytest.approx(0.96)
    assert full_baseline_metrics["precision_macro"] == pytest.approx(0.954545, abs=1e-6)
    assert full_baseline_metrics["recall_macro"] == pytest.approx(0.966667, abs=1e-6)
    assert full_baseline_metrics["f1_macro"] == pytest.approx(0.958949, abs=1e-6)
    assert full_corrected_metrics["accuracy"] == pytest.approx(0.95)
    assert full_corrected_metrics["precision_macro"] == pytest.approx(0.928571, abs=1e-6)
    assert full_corrected_metrics["recall_macro"] == pytest.approx(0.964286, abs=1e-6)
    assert full_corrected_metrics["f1_macro"] == pytest.approx(0.943020, abs=1e-6)
    assert matched["population_relationship"] == "partially_overlapping"
    assert matched["matched_record_count"] == 20
    assert matched["baseline_only_record_count"] == 5
    assert matched["corrected_only_record_count"] == 0
    assert matched["baseline_population_coverage"] == pytest.approx(0.8)
    assert matched["corrected_population_coverage"] == pytest.approx(1.0)
    assert matched["baseline_metrics"]["accuracy"] == pytest.approx(0.95)
    assert matched["corrected_metrics"]["accuracy"] == pytest.approx(0.95)
    assert matched["baseline_metrics"]["precision_macro"] == pytest.approx(0.928571, abs=1e-6)
    assert matched["corrected_metrics"]["recall_macro"] == pytest.approx(0.964286, abs=1e-6)


def test_matched_regression_recomputes_error_metrics_on_intersection():
    identity_a = hashlib.sha256(b"regression-a").hexdigest()
    identity_b = hashlib.sha256(b"regression-b").hexdigest()
    protocol = {
        "task_type": "regression",
        "target_column": "measurement",
        "class_labels": None,
        "positive_class": None,
        "decision_threshold": 0.5,
        "metric_definitions": {"averages": "not_applicable"},
    }
    shared_actual = [2.0, 4.0]
    baseline = {
        "identity_scope": "original_dataset",
        "source": {"sha256": "a" * 64},
        "record_ids": [identity_a, identity_b],
        "targets": shared_actual,
        "predictions": [1.0, 6.0],
        "protocol": protocol,
    }
    corrected = {
        "identity_scope": "original_dataset",
        "source": {"sha256": "b" * 64},
        "record_ids": [identity_b, identity_a],
        "targets": [4.0, 2.0],
        "predictions": [4.0, 2.0],
        "protocol": protocol,
    }
    result = matched_metrics(baseline, corrected)
    assert result["population_relationship"] == "identical"
    assert result["baseline_metrics"]["mae"] == 1.5
    assert result["corrected_metrics"]["mae"] == 0.0
    assert result["corrected_metrics"]["rmse"] == 0.0
    assert "actual_sample" not in result["baseline_metrics"]
    assert "predicted_sample" not in result["baseline_metrics"]
    assert "residual_sample" not in result["baseline_metrics"]


def test_prediction_evidence_digest_tampering_is_rejected(isolated_storage):
    identity = hashlib.sha256(b"one-record").hexdigest()
    evaluation = _stored_evidence(
        str(uuid.uuid4()), "owner", "dataset", "model", "c" * 64,
        [identity], ["yes"], ["yes"],
    )
    path = _evidence_path(evaluation.id)
    path.write_text(path.read_text(encoding="utf-8").replace('"yes"', '"no"', 1), encoding="utf-8")
    with pytest.raises(HTTPException) as failure:
        load_prediction_evidence(evaluation)
    assert failure.value.status_code == 409


def test_comparison_service_returns_verified_matched_subset(test_db, model_vault, client):
    db = session.TestingSessionLocal()
    owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
    dataset_bytes = b"x,target,fold\n1,no,test\n2,yes,test\n3,yes,test\n"
    filename, _, source_hash = file_storage.save_upload_file(
        dataset_bytes, "matched-comparison.csv", "tabular"
    )
    dataset = models.Dataset(
        name="matched-fixture",
        type="tabular",
        format="CSV",
        sample_count=3,
        feature_count=1,
        class_count=2,
        status="ready",
        storage_filename=filename,
        file_sha256=source_hash,
        columns=[{"name": name} for name in ("x", "target", "fold")],
        owner_user_id=owner.id,
    )
    model_records = []
    for name in ("baseline-model", "corrected-model"):
        storage_name, digest, size = artifact_storage.save_model_artifact(
            name.encode(), f"{name}.model"
        )
        model = models.ModelArtifact(
            owner_user_id=owner.id,
            name=name,
            version="synthetic",
            storage_filename=storage_name,
            original_filename=f"{name}.model",
            format="PyTorch",
            sha256=digest,
            size_bytes=size,
            metadata_json={},
        )
        db.add(model)
        model_records.append(model)
    db.add(dataset)
    db.commit()
    db.refresh(dataset)
    for model in model_records:
        db.refresh(model)

    record_ids = [
        hashlib.sha256(f"match-{index}".encode()).hexdigest()
        for index in range(3)
    ]
    eval_records = []
    for index, model in enumerate(model_records):
        evaluation = models.ModelEvaluation(
            owner_user_id=owner.id,
            model_artifact_id=model.id,
            dataset_id=dataset.id,
            evaluation_type="baseline",
            split_strategy="existing",
            split_config={
                "task_type": "binary_classification",
                "source_operation_id": None,
            },
            target_column="target",
            status="completed",
            metrics_json={},
        )
        db.add(evaluation)
        db.commit()
        db.refresh(evaluation)
        source = {
            "kind": "original_dataset",
            "dataset_id": dataset.id,
            "sha256": source_hash,
        }
        refs = persist_prediction_evidence(
            evaluation_id=evaluation.id,
            owner_id=owner.id,
            dataset_id=dataset.id,
            model_id=model.id,
            model_sha256=model.sha256,
            source=source,
            original_sha256=source_hash,
            record_ids=record_ids if index == 0 else record_ids[1:],
            identity_scope="original_dataset",
            targets=["no", "yes", "yes"] if index == 0 else ["yes", "yes"],
            predictions=["no", "no", "yes"] if index == 0 else ["yes", "yes"],
            protocol={
                "task_type": "binary_classification",
                "target_column": "target",
                "output_interpretation": "direct_class_labels",
                "class_labels": ["no", "yes"],
                "positive_class": "yes",
                "decision_threshold": 0.5,
                "metric_definitions": {"averages": "macro and support-weighted"},
            },
        )
        evaluation.metrics_json = {
            "task_type": "classification",
            "accuracy": 0.67 if index == 0 else 1.0,
            "evaluation_evidence": {
                "model_id": model.id,
                "model_sha256": model.sha256,
                "dataset_id": dataset.id,
                "source": source,
                "prediction_evidence": refs,
            },
        }
        eval_records.append(evaluation)
    db.commit()
    try:
        comparison = compare_evaluations(
            db,
            eval_records[0].id,
            eval_records[1].id,
            owner.id,
            "verified_matched_record",
        )
        result = comparison.comparison_json
        matched = result["matched_record_comparison"]
        assert result["compatibility"]["status"] == "COMPARABLE"
        assert matched["matched_record_count"] == 2
        assert matched["baseline_metrics"]["accuracy"] == 0.5
        assert matched["corrected_metrics"]["accuracy"] == 1.0
        assert matched["metric_differences"]["accuracy"] == 0.5
        assert matched["percentage_point_differences"]["accuracy"] == 50.0
        assert matched["performance_assessment"] == "observed_improvement"
        report = client.post(
            "/api/v1/reports",
            json={
                "dataset_id": dataset.id,
                "title": "Matched evaluation evidence",
                "baseline_evaluation_id": eval_records[0].id,
                "corrected_evaluation_id": eval_records[1].id,
                "comparison_mode": "verified_matched_record",
            },
        )
        assert report.status_code == 201, report.text
        content = report.json()["content"]
        assert content["scope"]["comparison_mode"] == "verified_matched_record"
        report_comparison = content["evaluation_comparison"]
        assert report_comparison["compatibility"]["status"] == "COMPARABLE"
        report_matched = report_comparison["matched_record_comparison"]
        assert report_matched["matched_record_count"] == 2
        assert report_matched["matched_subset_only"] is True
        assert report_matched["baseline_metrics"]["accuracy"] == 0.5
        assert "record_ids" not in json.dumps(report_matched)
        assert "targets" not in json.dumps(report_matched)
    finally:
        db.close()
