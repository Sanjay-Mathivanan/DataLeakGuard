import hashlib

import pytest

from app.db import models, session
from app.schemas.workflows import ExternalEvaluationImport
from app.services.external_evaluation_service import validate_external_import
from app.utils import artifact_storage, file_storage


def _fixtures(db, monkeypatch, tmp_path):
    owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
    source = b"x,target,partition\n0,no,train\n1,yes,test\n2,no,test\n"
    filename, _, digest = file_storage.save_upload_file(source, "external-import.csv", "tabular")
    dataset = models.Dataset(
        name="external-import", type="tabular", format="CSV", sample_count=3,
        feature_count=2, status="ready", storage_filename=filename, file_sha256=digest,
        columns=[{"name": "x"}, {"name": "target"}, {"name": "partition"}],
        owner_user_id=owner.id,
    )
    model_dir = tmp_path / "model-vault"
    model_dir.mkdir()
    monkeypatch.setattr(artifact_storage, "MODEL_DIR", model_dir)
    model_bytes = b"synthetic immutable model fixture"
    model_filename, model_hash, model_size = artifact_storage.save_model_artifact(model_bytes, "fixture.onnx")
    model = models.ModelArtifact(
        owner_user_id=owner.id, name="external fixture", storage_filename=model_filename,
        original_filename="fixture.onnx", format="ONNX", sha256=model_hash, size_bytes=model_size,
    )
    db.add_all([dataset, model])
    db.commit()
    db.refresh(dataset)
    db.refresh(model)
    return owner, dataset, model, digest, model_hash


def _prediction_payload(dataset, model, dataset_hash, model_hash):
    return {
        "schema_version": "1.0",
        "external_experiment_id": "external-fixture-predictions",
        "evaluation_name": "Synthetic externally predicted run",
        "model_artifact_id": model.id,
        "model_sha256": model_hash,
        "dataset_id": dataset.id,
        "dataset_sha256": dataset_hash,
        "evaluation_partition": "test",
        "partition_column": "partition",
        "task_type": "binary_classification",
        "target_column": "target",
        "class_labels": ["no", "yes"],
        "feature_columns": ["x"],
        "output_interpretation": "direct_class_labels",
        "evaluated_samples": 2,
        "predictions": [
            {"row_id": "1", "target": "yes", "prediction": "yes"},
            {"row_id": "2", "target": "no", "prediction": "yes"},
        ],
        "external_framework": "synthetic-test",
        "external_framework_version": "1",
    }


def test_prediction_import_recalculates_metrics_and_confirm_is_digest_bound(client, test_db, monkeypatch, tmp_path):
    db = session.TestingSessionLocal()
    try:
        _, dataset, model, dataset_hash, model_hash = _fixtures(db, monkeypatch, tmp_path)
        payload = _prediction_payload(dataset, model, dataset_hash, model_hash)
    finally:
        db.close()
    preview = client.post("/api/v1/model-evaluations/import/validate", json=payload)
    assert preview.status_code == 200, preview.text
    evidence = preview.json()
    assert evidence["evidence_origin"] == "externally_supplied_predictions_metrics_recalculated"
    assert evidence["validation"]["ground_truth_alignment_checked"] is True
    assert evidence["validation"]["local_worker_execution"] is False
    metrics = evidence["recalculated_metrics"]
    assert metrics["evaluated_samples"] == 2
    assert metrics["confusion_matrix"] == [[0, 1], [0, 1]]
    assert metrics["accuracy"] == 0.5
    saved = client.post("/api/v1/model-evaluations/import", json={
        "payload": payload, "validation_digest": evidence["validation_digest"],
    })
    assert saved.status_code == 201, saved.text
    assert saved.json()["metrics_json"]["evidence_origin"] == evidence["evidence_origin"]
    impact = client.get(f"/api/v1/impact-metrics/{dataset.id}")
    assert impact.status_code == 200
    assert impact.json()["model_evaluation_references"]["evaluations"][0]["evidence_origin"] == evidence["evidence_origin"]
    report = client.post("/api/v1/reports", json={"title": "evaluation snapshot", "dataset_id": dataset.id})
    assert report.status_code == 201, report.text
    assert report.json()["content"]["model_evaluation_evidence"][0]["evaluations"][0]["evidence_origin"] == evidence["evidence_origin"]
    duplicate = client.post("/api/v1/model-evaluations/import", json={
        "payload": payload, "validation_digest": evidence["validation_digest"],
    })
    assert duplicate.status_code == 409


def test_metrics_only_import_is_explicitly_unverified_and_rejects_stale_digest(client, test_db, monkeypatch, tmp_path):
    db = session.TestingSessionLocal()
    try:
        _, dataset, model, dataset_hash, model_hash = _fixtures(db, monkeypatch, tmp_path)
        payload = _prediction_payload(dataset, model, dataset_hash, model_hash)
    finally:
        db.close()
    payload.pop("predictions")
    payload["external_experiment_id"] = "external-fixture-metrics"
    payload["metrics"] = {"accuracy": 0.5}
    preview = client.post("/api/v1/model-evaluations/import/validate", json=payload)
    assert preview.status_code == 200, preview.text
    assert preview.json()["evidence_origin"] == "externally_reported_metrics"
    assert preview.json()["validation"]["metrics_recalculated"] is False
    stale = client.post("/api/v1/model-evaluations/import", json={
        "payload": payload, "validation_digest": hashlib.sha256(b"different payload").hexdigest(),
    })
    assert stale.status_code == 409


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (lambda p: p.update(schema_version="9.0"), "schema_version"),
        (lambda p: p.update(task_type="clustering"), "task_type"),
        (lambda p: p.update(class_labels=["no", "no"]), "class_labels"),
        (lambda p: p["predictions"][0].update(scores=[1.2, -0.2]), "probabilities"),
        (lambda p: p.update(metrics={"accuracy": float("nan")}), "finite"),
        (lambda p: p.update(metrics={"accuracy": 1.2}), "within"),
        (lambda p: p.update(evaluated_samples=1), "predictions length"),
        (lambda p: p["predictions"][0].update(target="no"), "do not align"),
        (lambda p: p.update(model_sha256="0" * 64), "model_sha256"),
        (lambda p: p.update(dataset_sha256="0" * 64), "dataset_sha256"),
    ],
)
def test_external_import_rejects_invalid_evidence(
    client, test_db, monkeypatch, tmp_path, mutation, message
):
    db = session.TestingSessionLocal()
    try:
        owner, dataset, model, dataset_hash, model_hash = _fixtures(
            db, monkeypatch, tmp_path
        )
        payload = _prediction_payload(dataset, model, dataset_hash, model_hash)
        mutation(payload)
        if payload.get("schema_version") != "1.0" or payload.get("task_type") not in {
            "binary_classification", "multiclass_classification", "regression"
        }:
            response = client.post("/api/v1/model-evaluations/import/validate", json=payload)
            assert response.status_code == 422
            return
        try:
            parsed = ExternalEvaluationImport.model_validate(payload)
        except Exception as exc:
            pytest.fail(f"Expected service-level validation for {message}, got schema error: {exc}")
        with pytest.raises(Exception, match=message):
            validate_external_import(db, owner.id, parsed)
    finally:
        db.close()


def test_external_import_rejects_cross_owner_and_oversized_payload(
    test_db, monkeypatch, tmp_path
):
    db = session.TestingSessionLocal()
    try:
        owner, dataset, model, dataset_hash, model_hash = _fixtures(
            db, monkeypatch, tmp_path
        )
        payload = _prediction_payload(dataset, model, dataset_hash, model_hash)
        parsed = ExternalEvaluationImport.model_validate(payload)
        with pytest.raises(Exception, match="Owned model and dataset"):
            validate_external_import(db, "different-owner", parsed)

        oversized = payload | {
            "preprocessing": {"details": "x" * (1024 * 1024 + 1)},
            "external_experiment_id": "oversized-fixture",
        }
        with pytest.raises(Exception, match="1 MiB"):
            validate_external_import(
                db, owner.id, ExternalEvaluationImport.model_validate(oversized)
            )
    finally:
        db.close()
