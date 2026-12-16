"""Real Docker-worker Phase 6A/6B acceptance checks using disposable fixtures."""
import hashlib
import io
import os
import uuid

import numpy as np
import pandas as pd
import pytest
import torch

from app.db import models, session
from app.services.docker_model_worker import DockerWorker
from app.services.evaluation_execution import run_fixed_model_evaluation, train_controlled_linear
from app.services.evaluation_evidence import (
    load_prediction_evidence,
    matched_metrics,
)
from app.services.evaluation_service import assess_evaluation_compatibility
from app.schemas.workflows import ModelTrainingCreate
from app.utils import artifact_storage, file_storage
from tests.test_model_worker import example


pytestmark = pytest.mark.skipif(
    not os.environ.get("MODEL_WORKER_IMAGE"),
    reason="Pinned Phase 6A/6B Docker worker image not configured",
)


@pytest.fixture
def vault(tmp_path, monkeypatch):
    path = tmp_path / "phase6-model-vault"
    path.mkdir()
    monkeypatch.setattr(artifact_storage, "MODEL_DIR", path)
    return path


def _linear_state(weight: float, bias: float = 0.0) -> bytes:
    buffer = io.BytesIO()
    torch.save({
        "weight": torch.tensor([[weight]], dtype=torch.float32),
        "bias": torch.tensor([bias], dtype=torch.float32),
    }, buffer)
    return buffer.getvalue()


def _assets(db, owner_id, csv_text, model_bytes, metadata=None):
    source = csv_text.encode()
    filename, _, digest = file_storage.save_upload_file(source, "evaluation.csv", "tabular")
    dataset = models.Dataset(
        name="synthetic-evaluation", type="tabular", format="CSV",
        sample_count=len(csv_text.splitlines()) - 1, feature_count=1, class_count=2,
        status="ready", storage_filename=filename, file_sha256=digest,
        columns=[{"name": "x"}, {"name": "target"}, {"name": "partition"}],
        owner_user_id=owner_id,
    )
    storage_name, model_hash, size = artifact_storage.save_model_artifact(model_bytes, "synthetic.pt")
    model = models.ModelArtifact(
        owner_user_id=owner_id, name="synthetic-linear", version="test",
        storage_filename=storage_name, original_filename="synthetic.pt", format="PyTorch",
        sha256=model_hash, size_bytes=size,
        metadata_json={"architecture": "linear-f32-v1", **(metadata or {})},
    )
    db.add_all([dataset, model])
    db.commit()
    db.refresh(dataset)
    db.refresh(model)
    return dataset, model, source, model_bytes


def _evaluation(dataset, model, target, task, interpretation, labels=None, source_operation_id=None):
    config = {
        "feature_columns": ["x"], "input_name": "input", "input_dtype": "float32",
        "architecture": "linear-f32-v1", "task_type": task,
        "output_interpretation": interpretation, "class_labels": labels or [],
        "partition_column": "partition", "evaluation_label": "test", "batch_size": 2,
    }
    if source_operation_id:
        config["source_operation_id"] = source_operation_id
    return models.ModelEvaluation(
        owner_user_id=dataset.owner_user_id, model_artifact_id=model.id,
        dataset_id=dataset.id, evaluation_type="baseline", split_strategy="existing",
        split_config=config, target_column=target, status="pending",
    )


def test_real_signature_discovery_and_hash_binding(vault):
    for fmt in ("ONNX", "PyTorch", "TorchScript"):
        try:
            data, input_name = example(fmt)
        except pytest.skip.Exception:
            continue
        signature = DockerWorker().discover(
            data, hashlib.sha256(data).hexdigest(), fmt, "linear-f32-v1"
        )["signature"]
        assert signature["inputs"][0]["name"] == input_name
        assert signature["outputs"]
        with pytest.raises(Exception, match="ARTIFACT_MISMATCH"):
            DockerWorker().discover(data + b"x", hashlib.sha256(data).hexdigest(), fmt, "linear-f32-v1")


def test_controlled_fit_worker_module_diagnostic():
    code = """
import json,sys
sys.path.insert(0,"/worker")
from controlled_fit import fit
request={"operation":"fit_linear_v1","task":"classification","features":[[-1.0],[1.0]],
         "targets":["no","yes"],"class_labels":["no","yes"],"seed":23,
         "iterations":4,"learning_rate":0.05}
try:
    encoded=fit(request)
    print(json.dumps({"status":"OK","response_bytes":len(encoded)}))
except Exception as exc:
    print(json.dumps({"status":"ERROR","type":type(exc).__name__,"message":str(exc)[:160]}))
"""
    raw, _ = DockerWorker()._execute(b"", diagnostic=code)
    result = __import__("json").loads(raw)
    assert result["status"] == "OK", result


def test_real_classification_and_regression_evaluation(test_db, vault):
    db = session.TestingSessionLocal()
    owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
    classification_csv = (
        "x,target,partition\n"
        "0,0,train\n1,1,train\n"
        "0,0,test\n1,1,test\n0,0,test\n1,1,test\n"
    )
    dataset, model, original, _ = _assets(db, owner.id, classification_csv, _linear_state(1))
    try:
        classification = _evaluation(
            dataset, model, "target", "binary_classification", "direct_class_labels", ["0", "1"]
        )
        db.add(classification)
        db.commit()
        result = run_fixed_model_evaluation(db, classification, owner.id)
        classification.metrics_json = result
        persisted_classification = load_prediction_evidence(classification, db, owner.id)
        recomputed_classification = matched_metrics(
            persisted_classification, persisted_classification
        )["baseline_metrics"]
        assert result["evaluated_samples"] == 4
        assert result["confusion_matrix"] == [[2, 0], [0, 2]]
        assert result["accuracy"] == 1.0
        assert recomputed_classification["confusion_matrix"] == result["confusion_matrix"]
        assert recomputed_classification["accuracy"] == result["accuracy"]
        assert result["evaluation_evidence"]["prediction_alignment"].startswith("input row order")
        assert len(result["evaluation_evidence"]["worker_runs"]) == 2

        regression_csv = (
            "x,target,partition\n0,0,train\n1,2,train\n"
            "1,3,test\n2,3,test\n3,9,test\n"
        )
        reg_dataset, reg_model, reg_original, _ = _assets(
            db, owner.id, regression_csv, _linear_state(2)
        )
        regression = _evaluation(reg_dataset, reg_model, "target", "regression", "regression_scalar")
        db.add(regression)
        db.commit()
        metrics = run_fixed_model_evaluation(db, regression, owner.id)
        regression.metrics_json = metrics
        persisted_regression = load_prediction_evidence(regression, db, owner.id)
        recomputed_regression = matched_metrics(
            persisted_regression, persisted_regression
        )["baseline_metrics"]
        assert metrics["evaluated_samples"] == 3
        assert metrics["mae"] == pytest.approx(5 / 3)
        assert metrics["mse"] == pytest.approx(11 / 3)
        assert metrics["rmse"] == pytest.approx(np.sqrt(11 / 3))
        assert metrics["r2"] == pytest.approx(13 / 24)
        assert recomputed_regression["mae"] == pytest.approx(metrics["mae"])
        assert recomputed_regression["mse"] == pytest.approx(metrics["mse"])
        assert recomputed_regression["r2"] == pytest.approx(metrics["r2"])
        assert metrics["residual_sample"] == [-1, 1, -3]
        assert file_storage.get_file_path(dataset.storage_filename).read_bytes() == original
        assert file_storage.get_file_path(reg_dataset.storage_filename).read_bytes() == reg_original
    finally:
        db.close()


def test_real_controlled_training_and_repair_lineage(test_db, vault, monkeypatch):
    monkeypatch.setenv("MODEL_WORKER_TRAINING_ENABLED", "true")
    db = session.TestingSessionLocal()
    owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
    csv_text = (
        "x,target,partition\n"
        "-3,no,train\n-2,no,train\n-1,no,train\n"
        "1,yes,train\n2,yes,train\n3,yes,train\n"
        "-2,no,test\n2,yes,test\n"
    )
    dataset, original_model, original_bytes, original_model_bytes = _assets(
        db, owner.id, csv_text, _linear_state(1)
    )
    try:
        request = ModelTrainingCreate(
            dataset_id=dataset.id, feature_columns=["x"], target_column="target",
            partition_column="partition", train_label="train", test_label="test",
            task_type="binary_classification", estimator="logistic_regression",
            class_labels=["no", "yes"], preprocessing="standardize",
            seed=23, iterations=100, learning_rate=0.05,
        )
        trained = train_controlled_linear(db, owner.id, request)
        digest = hashlib.sha256(artifact_storage.get_model_path(trained.storage_filename).read_bytes()).hexdigest()
        assert digest == trained.sha256
        training = trained.metadata_json["dlcv_training"]
        assert training["preprocessing"]["fit_scope"] == "training_partition_only"
        assert training["training_samples"] == 6 and training["heldout_samples"] == 2
        assert training["worker_runtime"]["execution"]["isolation"] == "docker-cgroup-v2-v1"

        evaluation = _evaluation(
            dataset, trained, "target", "binary_classification", "multiclass_logits", ["no", "yes"]
        )
        db.add(evaluation)
        db.commit()
        metrics = run_fixed_model_evaluation(db, evaluation, owner.id)
        evaluation.metrics_json = metrics
        trained_evidence = load_prediction_evidence(evaluation, db, owner.id)
        trained_recomputed = matched_metrics(
            trained_evidence, trained_evidence
        )["baseline_metrics"]
        assert metrics["evaluated_samples"] == 2
        assert metrics["evaluation_evidence"]["model_sha256"] == digest
        assert trained_evidence["protocol"]["preprocessing"]["fit_scope"] == "training_partition_only"
        assert trained_recomputed["accuracy"] == metrics["accuracy"]
        assert original_model_bytes == artifact_storage.get_model_path(original_model.storage_filename).read_bytes()
        assert file_storage.get_file_path(dataset.storage_filename).read_text() == csv_text

        repaired_text = csv_text.replace("2,yes,test", "2,yes,test")
        repaired_bytes = repaired_text.encode()
        repaired_name = f"phase6-{uuid.uuid4().hex}.csv"
        repaired_path = file_storage.PROCESSED_DIR / repaired_name
        repaired_path.write_bytes(repaired_bytes)
        repair = models.RepairRecord(
            dataset_id=dataset.id, operation_type="consolidated_remediation", status="completed",
            input_file_sha256=dataset.file_sha256, output_file_sha256=hashlib.sha256(repaired_bytes).hexdigest(),
            output_filename=repaired_name, affected_rows=0, operation_metadata={},
        )
        db.add(repair)
        db.commit()
        db.refresh(repair)
        repaired_eval = _evaluation(
            dataset, trained, "target", "binary_classification", "multiclass_logits",
            ["no", "yes"], repair.id,
        )
        db.add(repaired_eval)
        db.commit()
        repaired_metrics = run_fixed_model_evaluation(db, repaired_eval, owner.id)
        evidence = repaired_metrics["evaluation_evidence"]
        assert evidence["source"]["kind"] == "repair_artifact"
        assert evidence["source"]["operation_id"] == repair.id
        assert evidence["source"]["sha256"] == hashlib.sha256(repaired_bytes).hexdigest()
        assert assess_evaluation_compatibility(
            metrics, repaired_metrics
        )["status"] == "DESCRIPTIVE_ONLY"

        repaired_request = request.model_copy(update={"source_operation_id": repair.id})
        retrained = train_controlled_linear(db, owner.id, repaired_request)
        retrained_contract = retrained.metadata_json["dlcv_training"]
        assert retrained_contract["dataset_source"]["kind"] == "repair_artifact"
        assert retrained_contract["dataset_source"]["operation_id"] == repair.id
        retrained_eval = _evaluation(
            dataset, retrained, "target", "binary_classification", "multiclass_logits",
            ["no", "yes"], repair.id,
        )
        db.add(retrained_eval)
        db.commit()
        retrained_metrics = run_fixed_model_evaluation(db, retrained_eval, owner.id)
        assert retrained_metrics["evaluated_samples"] == 2
        assert retrained_metrics["evaluation_evidence"]["model_sha256"] == retrained.sha256
    finally:
        db.close()


def test_real_isolated_linear_regression_training_and_heldout_evaluation(
    test_db, vault, monkeypatch
):
    """Train twice in Docker, then evaluate the persisted model on untouched rows."""
    monkeypatch.setenv("MODEL_WORKER_TRAINING_ENABLED", "true")
    db = session.TestingSessionLocal()
    owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
    csv_text = (
        "x,target,partition\n"
        "-4,-11,train\n-3,-8.5,train\n-2,-6,train\n-1,-3.5,train\n"
        "0,-1,train\n1,1.5,train\n2,4,train\n3,6.5,train\n"
        "-5,-13.5,test\n5,11,test\n"
    )
    dataset, original_model, original_dataset_bytes, original_model_bytes = _assets(
        db, owner.id, csv_text, _linear_state(1)
    )
    original_dataset_hash = dataset.file_sha256
    request = ModelTrainingCreate(
        dataset_id=dataset.id,
        feature_columns=["x"],
        target_column="target",
        partition_column="partition",
        train_label="train",
        test_label="test",
        task_type="regression",
        estimator="linear_regression",
        preprocessing="standardize",
        seed=71,
        iterations=500,
        learning_rate=0.03,
    )
    try:
        trained = train_controlled_linear(db, owner.id, request)
        repeated = train_controlled_linear(db, owner.id, request)
        contract = trained.metadata_json["dlcv_training"]
        repeat_contract = repeated.metadata_json["dlcv_training"]
        assert contract["preprocessing"]["fit_scope"] == "training_partition_only"
        assert contract["training_samples"] == 8
        assert contract["heldout_samples"] == 2
        assert contract["configuration"]["seed"] == 71
        assert trained.id != repeated.id != original_model.id

        trained_bytes = artifact_storage.get_model_path(trained.storage_filename).read_bytes()
        repeat_bytes = artifact_storage.get_model_path(repeated.storage_filename).read_bytes()
        trained_hash = hashlib.sha256(trained_bytes).hexdigest()
        assert trained_hash == trained.sha256
        assert hashlib.sha256(repeat_bytes).hexdigest() == repeated.sha256
        assert trained.owner_user_id == owner.id and repeated.owner_user_id == owner.id
        # Torch serialization may encode archive metadata differently across
        # invocations; compare the actual held-out behavior, not byte identity.
        assert repeat_contract["preprocessing"] == contract["preprocessing"]

        evaluation = _evaluation(
            dataset, trained, "target", "regression", "regression_scalar"
        )
        evaluation.split_config.update({
            "partition_column": "partition",
            "evaluation_label": "test",
            "batch_size": 1,
        })
        db.add(evaluation)
        db.commit()
        metrics = run_fixed_model_evaluation(db, evaluation, owner.id)

        # The fitted relationship is y = 2.5*x - 1.0; held-out truth
        # deliberately includes a known +0.5 residual on the second row.
        expected_predictions = [-13.5, 11.5]
        expected_targets = [-13.5, 11.0]
        predicted = metrics["predicted_sample"]
        assert metrics["evaluated_samples"] == 2
        assert predicted[0] == pytest.approx(expected_predictions[0], abs=0.25)
        assert predicted[1] == pytest.approx(expected_predictions[1], abs=0.25)
        assert metrics["mae"] < 0.3
        assert metrics["mse"] < 0.2
        assert metrics["rmse"] < 0.36
        assert metrics["r2"] > 0.999
        independent_residuals = [
            prediction - target for prediction, target in zip(
                predicted, expected_targets, strict=True
            )
        ]
        independent_mse = sum(value * value for value in independent_residuals) / 2
        target_mean = sum(expected_targets) / 2
        target_total = sum((value - target_mean) ** 2 for value in expected_targets)
        assert metrics["mae"] == pytest.approx(
            sum(abs(value) for value in independent_residuals) / 2, abs=1e-8
        )
        assert metrics["mse"] == pytest.approx(independent_mse, abs=1e-8)
        assert metrics["rmse"] == pytest.approx(independent_mse ** 0.5, abs=1e-8)
        assert metrics["r2"] == pytest.approx(
            1 - independent_mse * 2 / target_total, abs=1e-8
        )
        assert len(metrics["residual_sample"]) == 2
        assert metrics["evaluation_evidence"]["model_sha256"] == trained_hash
        assert metrics["evaluation_evidence"]["preprocessing"]["fit_scope"] == "training_partition_only"

        repeated_evaluation = _evaluation(
            dataset, repeated, "target", "regression", "regression_scalar"
        )
        repeated_evaluation.split_config.update({
            "partition_column": "partition",
            "evaluation_label": "test",
            "batch_size": 2,
        })
        db.add(repeated_evaluation)
        db.commit()
        repeated_metrics = run_fixed_model_evaluation(db, repeated_evaluation, owner.id)
        assert repeated_metrics["predicted_sample"] == pytest.approx(predicted, abs=1e-6)
        assert repeated_metrics["mae"] == pytest.approx(metrics["mae"], abs=1e-6)

        # Persist the actual result in the disposable test DB as the production
        # execution lifecycle does; keep the original source/model immutable.
        evaluation.metrics_json = metrics
        evaluation.status = "completed"
        db.commit()
        db.refresh(evaluation)
        assert evaluation.metrics_json["evaluation_evidence"]["model_sha256"] == trained_hash
        assert dataset.file_sha256 == original_dataset_hash
        assert file_storage.get_file_path(dataset.storage_filename).read_bytes() == original_dataset_bytes
        assert artifact_storage.get_model_path(original_model.storage_filename).read_bytes() == original_model_bytes
        assert trained.storage_filename != original_model.storage_filename
    finally:
        db.close()


def test_actual_training_gate_is_closed_by_default(test_db, vault, monkeypatch):
    monkeypatch.delenv("MODEL_WORKER_TRAINING_ENABLED", raising=False)
    with pytest.raises(Exception, match="disabled"):
        train_controlled_linear(None, "owner", object())
