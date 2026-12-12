"""Validated, data-only import of externally produced evaluation evidence."""
import hashlib
import json
import math
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.dataset_service import get_dataset_file_path, verify_dataset_integrity
from app.db import models
from app.schemas.workflows import ExternalEvaluationImport
from app.services.evaluation_execution import (
    _classification_metrics, _load_frame, _regression_metrics, model_snapshot,
)
from app.services.remediation_service import resolve_remediation_artifact
from app.utils.file_storage import compute_file_sha256

MAX_IMPORT_BYTES = 1024 * 1024
ALLOWED_METRICS = {
    "accuracy", "balanced_accuracy", "precision_macro", "recall_macro", "f1_macro",
    "precision_weighted", "recall_weighted", "f1_weighted", "mae", "mse", "rmse", "r2",
}


def _fail(message: str, status: int = 422):
    raise HTTPException(status, detail=message)


def validate_external_import(db: Session, owner_id: str, payload: ExternalEvaluationImport) -> dict:
    try:
        encoded = json.dumps(payload.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        _fail("Import contains unsupported or non-finite JSON values.")
    if len(encoded.encode("utf-8")) > MAX_IMPORT_BYTES:
        _fail("Import exceeds the 1 MiB limit.")
    _validate_metric_definitions(payload.metrics, payload.metric_definitions)
    model = db.query(models.ModelArtifact).filter_by(id=payload.model_artifact_id, owner_user_id=owner_id).first()
    dataset = db.query(models.Dataset).filter_by(id=payload.dataset_id, owner_user_id=owner_id).first()
    if model is None or dataset is None:
        _fail("Owned model and dataset records are required.", 404)
    model_bytes = model_snapshot(model)
    model_hash = hashlib.sha256(model_bytes).hexdigest()
    if model_hash.lower() != payload.model_sha256.lower():
        _fail("model_sha256 does not match the owned model artifact.", 409)
    if payload.source_operation_id:
        repair = db.query(models.RepairRecord).filter_by(
            id=payload.source_operation_id, dataset_id=dataset.id, status="completed"
        ).first()
        if repair is None:
            _fail("Selected repair artifact was not found for this dataset.", 404)
        path, _, _ = resolve_remediation_artifact(
            db=db, operation_id=payload.source_operation_id, owner_user_id=owner_id, artifact="dataset"
        )
        source_hash = compute_file_sha256(path)
    else:
        if not verify_dataset_integrity(dataset):
            _fail("Original dataset failed integrity verification.", 409)
        path = Path(get_dataset_file_path(dataset))
        source_hash = dataset.file_sha256
    if not source_hash or source_hash.lower() != payload.dataset_sha256.lower():
        _fail("dataset_sha256 does not match the explicitly selected source artifact.", 409)
    try:
        frame = _load_frame(path)
    except (ValueError, OSError):
        _fail("Selected dataset source is unavailable or unsupported.", 409)
    if payload.target_column not in frame.columns or payload.partition_column not in frame.columns:
        _fail("target_column or partition_column is not present in the selected source.")
    if payload.feature_columns is not None and (
        len(set(payload.feature_columns)) != len(payload.feature_columns)
        or payload.target_column in payload.feature_columns
        or any(column not in frame.columns for column in payload.feature_columns)
    ):
        _fail("feature_columns must be unique, present in the source, and exclude the target.")
    scoped = frame.loc[frame[payload.partition_column].astype(str) == payload.evaluation_partition]
    if scoped.empty:
        _fail("The selected evaluation partition contains no rows.")
    if payload.evaluated_samples > len(scoped):
        _fail("evaluated_samples exceeds the selected partition size.")
    predictions = payload.predictions
    if payload.task_type == "regression":
        if payload.output_interpretation not in (None, "regression_scalar"):
            _fail("Regression imports support only regression_scalar output interpretation.")
    elif payload.output_interpretation not in (
        None, "direct_class_labels", "binary_probability", "binary_logit",
        "multiclass_probabilities", "multiclass_logits",
    ):
        _fail("Unsupported classification output_interpretation.")
    elif payload.task_type == "binary_classification" and payload.class_labels and len(payload.class_labels) != 2:
        _fail("Binary classification requires exactly two class labels.")
    elif payload.task_type == "multiclass_classification" and payload.class_labels and len(payload.class_labels) < 3:
        _fail("Multiclass classification requires at least three class labels.")
    recalculated = None
    alignment_checked = False
    if predictions is not None:
        if len(predictions) != payload.evaluated_samples:
            _fail("predictions length must equal evaluated_samples.")
        row_ids = [item.row_id for item in predictions]
        if len(set(row_ids)) != len(row_ids):
            _fail("Prediction row_id values must be unique.")
        # Row IDs are zero-based physical data-row positions (header excluded),
        # stable for the selected immutable source hash.
        try:
            row_positions = [int(value) for value in row_ids]
        except ValueError:
            _fail("Prediction row_id must be a zero-based dataset row position.")
        if any(str(position) != row_id or position < 0 for position, row_id in zip(row_positions, row_ids)):
            _fail("Prediction row_id must be a canonical non-negative row position.")
        expected_positions = set(int(i) for i in scoped.index)
        if set(row_positions) != expected_positions:
            _fail("Prediction row IDs must cover exactly the selected partition.")
        records = {position: item for position, item in zip(row_positions, predictions)}
        actual_values = scoped[payload.target_column].tolist()
        aligned = [records[int(position)] for position in scoped.index]
        if payload.task_type == "regression":
            if any(item.scores is not None for item in aligned):
                _fail("Regression prediction records do not accept classification scores.")
            try:
                actual = [float(value) for value in actual_values]
                supplied_actual = [float(item.target) for item in aligned]
                predicted = [float(item.prediction) for item in aligned]
            except (ValueError, TypeError):
                _fail("Regression targets and predictions must be finite numbers.")
            if not all(math.isfinite(x) for x in actual + supplied_actual + predicted):
                _fail("Regression targets and predictions must be finite numbers.")
            if supplied_actual != actual:
                _fail("Imported targets do not align with the selected dataset partition.")
            recalculated = _regression_metrics(actual, predicted)
        else:
            labels = payload.class_labels or []
            if len(labels) < 2 or len(set(labels)) != len(labels):
                _fail("Classification imports require unique class_labels.")
            actual = [str(value) for value in actual_values]
            supplied_actual = [str(item.target) for item in aligned]
            predicted = [str(item.prediction) for item in aligned]
            if supplied_actual != actual:
                _fail("Imported targets do not align with the selected dataset partition.")
            if any(value not in labels for value in actual + predicted):
                _fail("Imported target or prediction is outside class_labels.")
            for item in aligned:
                if item.scores is not None:
                    if len(item.scores) != len(labels) or any(
                        not math.isfinite(value) or value < 0 or value > 1 for value in item.scores
                    ):
                        _fail("Classification scores must be finite probabilities in [0,1] matching class_labels.")
                    if abs(sum(item.scores) - 1.0) > 1e-4:
                        _fail("Classification probability scores must sum to 1.")
            recalculated = _classification_metrics(actual, predicted, labels)
        alignment_checked = True
        if payload.metrics:
            _validate_metrics(payload.task_type, payload.metrics, payload.class_labels, payload.evaluated_samples)
            for key, value in payload.metrics.items():
                if key in recalculated and isinstance(recalculated[key], (int, float)):
                    if abs(float(value) - float(recalculated[key])) > 1e-5:
                        _fail(f"Supplied metric '{key}' conflicts with recalculated prediction-level evidence.")
                elif key == "confusion_matrix" and value != recalculated.get(key):
                    _fail("Supplied metric 'confusion_matrix' conflicts with recalculated prediction-level evidence.")
    else:
        if not payload.metrics:
            _fail("Provide prediction-level evidence or at least one externally reported metric.")
        if payload.task_type != "regression" and (
            not payload.class_labels or len(set(payload.class_labels)) != len(payload.class_labels)
        ):
            _fail("Classification metrics-only imports require an explicit unique class_labels mapping.")
        _validate_metrics(payload.task_type, payload.metrics, payload.class_labels, payload.evaluated_samples)
    prediction_sample = None
    if predictions is not None:
        prediction_sample = [
            {"row_id": item.row_id, "target": item.target, "prediction": item.prediction,
             "scores": item.scores}
            for item in sorted(predictions, key=lambda item: int(item.row_id))[:100]
        ]

    digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    return {
        "validation_digest": digest,
        "sample_count": payload.evaluated_samples,
        "mode": "prediction_level" if predictions is not None else "metrics_only",
        "evidence_origin": (
            "externally_supplied_predictions_metrics_recalculated"
            if predictions is not None else "externally_reported_metrics"
        ),
        "validation": {
            "model_artifact_identity_checked": True,
            "dataset_artifact_identity_checked": True,
            "ground_truth_alignment_checked": alignment_checked,
            "dataset_population_coverage_checked": alignment_checked,
            "metrics_recalculated": recalculated is not None,
            "prediction_origin": "external",
            "local_worker_execution": False,
        },
        "recalculated_metrics": recalculated,
        "prediction_sample": prediction_sample,
        "supplied_metrics_consistency": "consistent" if predictions is not None and payload.metrics else "not_applicable",
        "external_metrics": payload.metrics if predictions is None else None,
        "source_kind": "repair_artifact" if payload.source_operation_id else "original_dataset",
    }


def _validate_metrics(task: str, metrics: dict, labels=None, sample_count=None) -> None:
    allowed = {
        "binary_classification": (ALLOWED_METRICS - {"mae", "mse", "rmse", "r2"}) | {"confusion_matrix"},
        "multiclass_classification": (ALLOWED_METRICS - {"mae", "mse", "rmse", "r2"}) | {"confusion_matrix"},
        "regression": {"mae", "mse", "rmse", "r2"},
    }[task]
    if not metrics or set(metrics) - allowed:
        _fail("metrics contains unsupported names for the declared task.")
    for key, value in metrics.items():
        if key == "confusion_matrix":
            if not isinstance(value, list) or not labels or len(value) != len(labels):
                _fail("confusion_matrix must be square and match class_labels.")
            if any(not isinstance(row, list) or len(row) != len(labels) for row in value):
                _fail("confusion_matrix must be square and match class_labels.")
            if any(type(cell) is not int or cell < 0 for row in value for cell in row):
                _fail("confusion_matrix cells must be non-negative integer counts.")
            if sample_count is not None and sum(sum(row) for row in value) != sample_count:
                _fail("confusion_matrix counts must sum to evaluated_samples.")
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            _fail(f"Metric '{key}' must be a finite number.")
        if key in {"accuracy", "balanced_accuracy", "precision_macro", "recall_macro", "f1_macro",
                   "precision_weighted", "recall_weighted", "f1_weighted"} and not 0 <= value <= 1:
            _fail(f"Metric '{key}' must be within [0,1].")
        if key in {"mae", "mse", "rmse"} and value < 0:
            _fail(f"Metric '{key}' cannot be negative.")
        if key == "r2" and value > 1:
            _fail("Metric 'r2' cannot exceed 1.")


def _validate_metric_definitions(metrics: dict, definitions: dict) -> None:
    if not isinstance(definitions, dict):
        _fail("metric_definitions must be a JSON object.")
    if set(definitions) - set(metrics):
        _fail("metric_definitions may only describe metrics included in this import.")
    for name, definition in definitions.items():
        if isinstance(definition, str):
            if len(definition) > 200:
                _fail(f"Metric definition for '{name}' is too long.")
            continue
        if not isinstance(definition, dict):
            _fail(f"Metric definition for '{name}' must be a short string or object.")
        average = definition.get("average")
        if average is not None and average not in {"binary", "micro", "macro", "weighted", "samples"}:
            _fail(f"Metric definition for '{name}' has an unsupported averaging method.")
    for name in ("precision", "recall", "f1"):
        if name in metrics and name not in definitions:
            _fail(f"metric_definitions['{name}'] must state its averaging method.")


def persist_external_import(
    db: Session, owner_id: str, payload: ExternalEvaluationImport, validation: dict
) -> models.ModelEvaluation:
    # Deterministic primary key makes an external experiment identifier idempotent
    # without adding a migration or relying on a non-portable JSON uniqueness index.
    record_id = str(uuid5(NAMESPACE_URL, f"dlcv-external:{owner_id}:{payload.external_experiment_id}"))
    if db.query(models.ModelEvaluation).filter_by(id=record_id).first():
        _fail("This external_experiment_id has already been imported.", 409)
    result_metrics = validation["recalculated_metrics"] or validation["external_metrics"]
    result_metrics = dict(result_metrics)
    result_metrics.update({
        "task_type": payload.task_type,
        "evaluated_samples": payload.evaluated_samples,
        "evidence_origin": validation["evidence_origin"],
        "validation": validation["validation"],
        "external_metadata": {
            "experiment_id": payload.external_experiment_id,
            "evaluation_name": payload.evaluation_name,
            "framework": payload.external_framework,
            "framework_version": payload.external_framework_version,
            "evaluated_at": payload.evaluated_at,
            "metric_definitions": payload.metric_definitions,
            "preprocessing": payload.preprocessing,
            "training": payload.training,
            "notes": payload.notes,
        },
    })
    if payload.class_labels:
        result_metrics["class_labels"] = payload.class_labels
    if validation.get("prediction_sample") is not None:
        result_metrics["external_prediction_sample"] = validation["prediction_sample"]
    result_metrics["evaluation_evidence"] = {
        "evidence_origin": validation["evidence_origin"],
        "model_id": payload.model_artifact_id,
        "model_sha256": payload.model_sha256.lower(),
        "dataset_id": payload.dataset_id,
        "evaluated_samples": payload.evaluated_samples,
        "source": {
            "kind": validation["source_kind"],
            "operation_id": payload.source_operation_id,
            "sha256": payload.dataset_sha256.lower(),
        },
        "target_column": payload.target_column,
        "partition_column": payload.partition_column,
        "evaluation_label": payload.evaluation_partition,
        "feature_columns": payload.feature_columns or [],
        "task_type": payload.task_type,
        "output_interpretation": payload.output_interpretation,
        "class_labels": payload.class_labels or [],
        "metric_definitions": payload.metric_definitions,
    }
    record = models.ModelEvaluation(
        id=record_id,
        owner_user_id=owner_id,
        model_artifact_id=payload.model_artifact_id,
        dataset_id=payload.dataset_id,
        evaluation_type="post_remediation" if payload.source_operation_id else "baseline",
        split_strategy="external",
        split_config={
            "external_experiment_id": payload.external_experiment_id,
            "external_mode": validation["mode"],
            "task_type": payload.task_type,
            "source_operation_id": payload.source_operation_id,
            "model_sha256": payload.model_sha256.lower(),
            "dataset_sha256": payload.dataset_sha256.lower(),
            "predictions_imported": payload.predictions is not None,
        },
        target_column=payload.target_column,
        metrics_json=result_metrics,
        status="completed",
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
