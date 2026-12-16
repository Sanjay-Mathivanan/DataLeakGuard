"""Bounded, fixed-model evaluation over explicitly mapped tabular data.

The API process parses user-owned tabular data and constructs finite tensors;
untrusted model bytes are executed only by DockerWorker.
"""
import hashlib
import json
import math
import os
import uuid
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.dataset_service import get_dataset_file_path, verify_dataset_integrity
from app.db import models
from app.services.docker_model_worker import DockerWorker, WorkerError, MAX_ARTIFACT
from app.services.remediation_service import resolve_remediation_artifact
from app.services.evaluation_evidence import (
    evaluated_record_ids,
    persist_prediction_evidence,
)
from app.utils.artifact_storage import get_model_path
from app.utils.file_storage import compute_file_sha256
from app.utils.artifact_storage import save_model_artifact

MAX_SOURCE_BYTES = 30 * 1024 * 1024
MAX_ROWS = 3000
MAX_FEATURES = 512
MAX_BATCH = 128
MAX_ELEMENTS = 65536
MAX_WORKER_BATCHES = 64
SUPPORTED_DTYPES = {"float32", "float64", "int32", "int64"}


def model_snapshot(artifact: models.ModelArtifact) -> bytes:
    """Read a bounded registered artifact once and bind it to its recorded digest."""
    try:
        path = get_model_path(artifact.storage_filename)
    except ValueError:
        raise HTTPException(409, "Registered model artifact path is invalid.") from None
    try:
        if (not path.is_file() or path.stat().st_size > MAX_ARTIFACT
                or path.stat().st_size != artifact.size_bytes):
            raise HTTPException(409, "Model artifact is unavailable or exceeds the execution limit.")
        with path.open("rb") as stream:
            data = stream.read(MAX_ARTIFACT + 1)
    except OSError:
        raise HTTPException(409, "Model artifact is unavailable.") from None
    if len(data) > MAX_ARTIFACT or hashlib.sha256(data).hexdigest() != artifact.sha256:
        raise HTTPException(409, "Registered model artifact failed integrity verification.")
    return data


def _load_frame(path: Path) -> pd.DataFrame:
    if not path.is_file() or path.stat().st_size > MAX_SOURCE_BYTES:
        raise ValueError("Dataset artifact is missing or exceeds the 30 MiB evaluation limit.")
    suffix = path.suffix.lower()
    if suffix == ".csv":
        frame = pd.read_csv(path, nrows=MAX_ROWS + 1)
    elif suffix == ".xlsx":
        frame = pd.read_excel(path, nrows=MAX_ROWS + 1)
    else:
        raise ValueError("Evaluation supports CSV and XLSX tabular artifacts only.")
    if len(frame) > MAX_ROWS:
        raise ValueError(f"Evaluation is limited to {MAX_ROWS} rows; select a smaller supported dataset.")
    if frame.columns.duplicated().any():
        raise ValueError("Dataset contains duplicate column names.")
    return frame


def _tensor_output(output: Any, output_name: str | None) -> dict:
    if isinstance(output, dict) and set(output) == {"dict"}:
        values = output["dict"]
        if not isinstance(values, dict) or not values:
            raise ValueError("Model output mapping is empty.")
        if output_name:
            if output_name not in values:
                raise ValueError("Configured output name is not present in the model result.")
            output = values[output_name]
        elif len(values) == 1:
            output = next(iter(values.values()))
        else:
            raise ValueError("Select an output tensor because this model returns multiple outputs.")
    if not isinstance(output, dict) or not {"dtype", "shape", "values"} <= set(output):
        raise ValueError("Worker output is not a supported numerical tensor.")
    if output["dtype"] not in SUPPORTED_DTYPES or not isinstance(output["shape"], list):
        raise ValueError("Worker output dtype or shape is unsupported.")
    count = math.prod(output["shape"]) if output["shape"] else 1
    values = output["values"]
    if (not isinstance(values, list) or len(values) != count
            or any(type(value) not in (int, float) or not math.isfinite(value) for value in values)):
        raise ValueError("Worker output contains invalid or non-finite values.")
    return output


def _classification_metrics(actual: list[str], predicted: list[str], labels: list[str]) -> dict:
    matrix = [[0 for _ in labels] for _ in labels]
    for truth, guess in zip(actual, predicted, strict=True):
        if truth not in labels or guess not in labels:
            raise ValueError("Observed target or model class is outside the configured class mapping.")
        matrix[labels.index(truth)][labels.index(guess)] += 1
    per_class = {}
    precisions, recalls, f1s, supports = [], [], [], []
    total = len(actual)
    for index, label in enumerate(labels):
        tp = matrix[index][index]
        support = sum(matrix[index])
        predicted_count = sum(row[index] for row in matrix)
        precision = tp / predicted_count if predicted_count else None
        recall = tp / support if support else None
        f1 = (2 * precision * recall / (precision + recall)
              if precision is not None and recall is not None and precision + recall else None)
        per_class[label] = {"support": support, "precision": precision, "recall": recall, "f1": f1}
        precisions.append(precision)
        recalls.append(recall)
        f1s.append(f1)
        supports.append(support)
    def mean_defined(items):
        return sum(items) / len(items) if items and all(item is not None for item in items) else None
    def weighted(items):
        pairs = [(v, s) for v, s in zip(items, supports, strict=True) if v is not None and s]
        denom = sum(s for _, s in pairs)
        return sum(v * s for v, s in pairs) / denom if denom else None
    correct = sum(matrix[i][i] for i in range(len(labels)))
    return {
        "task_type": "classification", "evaluated_samples": total,
        "correct_predictions": correct, "incorrect_predictions": total - correct,
        "accuracy": correct / total if total else None,
        "balanced_accuracy": mean_defined(recalls),
        "precision_macro": mean_defined(precisions), "recall_macro": mean_defined(recalls),
        "f1_macro": mean_defined(f1s), "precision_weighted": weighted(precisions),
        "recall_weighted": weighted(recalls), "f1_weighted": weighted(f1s),
        "confusion_matrix": matrix, "class_labels": labels, "per_class_metrics": per_class,
        "unavailable_metrics": {
            "roc_auc": "Probability/score calibration and AUC calculation are not implemented.",
            "log_loss": "Probability calibration and log-loss calculation are not implemented.",
            "precision": "A generic precision alias is ambiguous; use precision_macro or precision_weighted.",
            "recall": "A generic recall alias is ambiguous; use recall_macro or recall_weighted.",
            "f1": "A generic F1 alias is ambiguous; use f1_macro or f1_weighted.",
        },
        "metric_definitions": {"averages": "macro and support-weighted; undefined per-class denominators are omitted"},
    }


def _regression_metrics(actual: list[float], predicted: list[float]) -> dict:
    if not actual:
        raise ValueError("The selected evaluation partition has no rows.")
    residuals = [p - y for y, p in zip(actual, predicted, strict=True)]
    absolute = [abs(value) for value in residuals]
    squared = [value * value for value in residuals]
    mean_y = sum(actual) / len(actual)
    total = sum((value - mean_y) ** 2 for value in actual)
    return {
        "task_type": "regression", "evaluated_samples": len(actual),
        "mae": sum(absolute) / len(actual), "mse": sum(squared) / len(actual),
        "rmse": math.sqrt(sum(squared) / len(actual)),
        "r2": 1 - sum(squared) / total if len(actual) > 1 and total else None,
        "r2_unavailable_reason": None if len(actual) > 1 and total else "Requires at least two samples and non-constant targets.",
        "mean_residual": sum(residuals) / len(residuals),
        "diagnostic_sample_count": min(100, len(actual)),
        "actual_sample": actual[:100], "predicted_sample": predicted[:100],
        "residual_sample": residuals[:100],
    }


def run_fixed_model_evaluation(db: Session, evaluation: models.ModelEvaluation, user_id: str) -> dict:
    config = evaluation.split_config if isinstance(evaluation.split_config, dict) else {}
    required = ("feature_columns", "input_name", "input_dtype", "task_type", "output_interpretation")
    missing = [key for key in required if not config.get(key)]
    if missing:
        raise HTTPException(422, detail={"code": "EVALUATION_CONFIGURATION_INCOMPLETE",
                                         "missing": missing})
    features = config["feature_columns"]
    if (not isinstance(features, list) or not features or len(features) > MAX_FEATURES
            or any(not isinstance(name, str) or not name for name in features)
            or len(set(features)) != len(features)):
        raise HTTPException(422, "Select 1–512 unique feature columns in model input order.")
    if evaluation.target_column in features:
        raise HTTPException(422, "The target column cannot also be a model feature.")
    dtype = config["input_dtype"]
    if dtype not in SUPPORTED_DTYPES:
        raise HTTPException(422, "Input dtype must be a supported numeric tensor dtype.")
    if config["task_type"] not in {"binary_classification", "multiclass_classification", "regression"}:
        raise HTTPException(422, "Supported tasks are binary/multiclass classification and single-output regression.")
    if config["output_interpretation"] not in {
        "direct_class_labels", "binary_probability", "binary_logit",
        "multiclass_probabilities", "multiclass_logits", "regression_scalar",
    }:
        raise HTTPException(422, "Unsupported output interpretation.")
    task = config["task_type"]
    interpretation = config["output_interpretation"]
    labels = [str(value) for value in config.get("class_labels", [])]
    if task == "regression":
        if interpretation != "regression_scalar":
            raise HTTPException(422, "Regression requires scalar numerical output interpretation.")
    else:
        if len(labels) < 2 or len(labels) > 50 or len(set(labels)) != len(labels):
            raise HTTPException(422, "Classification requires an explicit unique class_labels mapping.")
        if task == "binary_classification" and interpretation in {"binary_probability", "binary_logit"}:
            if len(labels) != 2 or str(config.get("positive_class", "")) not in labels:
                raise HTTPException(422, "Binary scores require two labels and an explicit positive class.")
            threshold = config.get("decision_threshold", 0.5)
            if type(threshold) not in (int, float) or not math.isfinite(threshold) or not 0 <= threshold <= 1:
                raise HTTPException(422, "Decision threshold must be finite and within [0, 1].")
        elif interpretation in {"binary_probability", "binary_logit"}:
            raise HTTPException(422, "Binary score interpretation is valid only for binary classification.")

    dataset = db.query(models.Dataset).filter_by(
        id=evaluation.dataset_id, owner_user_id=user_id
    ).first()
    artifact = db.query(models.ModelArtifact).filter_by(
        id=evaluation.model_artifact_id, owner_user_id=user_id
    ).first()
    if dataset is None or artifact is None:
        raise HTTPException(404, "Evaluation asset not found.")
    model_bytes = model_snapshot(artifact)
    model_hash = hashlib.sha256(model_bytes).hexdigest()
    if len(model_bytes) > MAX_ARTIFACT or model_hash != artifact.sha256:
        raise HTTPException(409, "Registered model artifact failed integrity verification.")

    source_operation_id = config.get("source_operation_id")
    if source_operation_id:
        repair = db.query(models.RepairRecord).filter_by(id=source_operation_id).first()
        if repair is None or repair.dataset_id != dataset.id:
            raise HTTPException(404, "Selected repair artifact does not belong to this dataset.")
        path, _, _ = resolve_remediation_artifact(
            db=db, operation_id=source_operation_id, owner_user_id=user_id, artifact="dataset"
        )
        source_hash = compute_file_sha256(path)
        source_identity = {"kind": "repair_artifact", "operation_id": source_operation_id,
                           "sha256": source_hash}
    else:
        if not verify_dataset_integrity(dataset):
            raise HTTPException(409, "Original dataset failed integrity verification.")
        path = Path(get_dataset_file_path(dataset))
        source_hash = dataset.file_sha256
        source_identity = {"kind": "original_dataset", "dataset_id": dataset.id,
                           "sha256": source_hash}
    frame = _load_frame(path)
    source_frame = frame
    if evaluation.target_column not in frame.columns or any(name not in frame.columns for name in features):
        raise HTTPException(422, "The selected target or feature column is unavailable in this source artifact.")
    if len(frame) == 0:
        raise HTTPException(422, "The selected evaluation source contains no rows.")
    partition_column = config.get("partition_column")
    partition_label = config.get("evaluation_label")
    partition_column = partition_column or config.get("split_column")
    partition_label = partition_label or config.get("test_label")
    if config.get("split_strategy") == "generated":
        raise HTTPException(422, "Generated evaluation splits are not implemented; select an observed held-out partition.")
    if not partition_column or not partition_label or partition_column not in frame.columns:
        raise HTTPException(422, "Select an existing held-out partition column and label; full-dataset evaluation is disabled.")
    frame = frame.loc[frame[partition_column].astype(str) == str(partition_label)]
    selected_source_positions = [int(position) for position in frame.index.tolist()]
    if frame.empty:
        raise HTTPException(422, "The selected evaluation partition contains no rows.")
    if frame[features + [evaluation.target_column]].isna().any().any():
        raise HTTPException(422, "Selected features and target contain missing values; configure compatible preprocessing first.")
    if any(not pd.api.types.is_numeric_dtype(frame[name]) for name in features):
        raise HTTPException(422, "Categorical and text feature encodings are not implemented; provide numeric model-ready columns.")
    try:
        numeric = frame[features].to_numpy(dtype="float64")
        targets = frame[evaluation.target_column].tolist()
    except (TypeError, ValueError):
        raise HTTPException(422, "Selected feature or target values are incompatible with the declared task.") from None
    if not bool(pd.notna(numeric).all()) or not all(math.isfinite(float(v)) for row in numeric for v in row):
        raise HTTPException(422, "Selected features contain non-finite values.")
    if task == "regression":
        try:
            actual_targets = [float(value) for value in targets]
        except (TypeError, ValueError):
            raise HTTPException(422, "Regression target must contain numeric values.") from None
        if not all(math.isfinite(value) for value in actual_targets):
            raise HTTPException(422, "Regression targets must be finite.")
    else:
        actual_targets = [str(value) for value in targets]
        if any(value not in labels for value in actual_targets):
            raise HTTPException(422, "Observed target labels do not match the explicit class mapping.")
    training_contract = (artifact.metadata_json or {}).get("dlcv_training") if isinstance(artifact.metadata_json, dict) else None
    if isinstance(training_contract, dict):
        if training_contract.get("feature_columns") != features:
            raise HTTPException(422, "This trained artifact requires its recorded ordered feature mapping.")
        preprocessing = training_contract.get("preprocessing", {})
        if preprocessing.get("method") == "standardize":
            means, scales = preprocessing.get("mean"), preprocessing.get("scale")
            if not isinstance(means, list) or not isinstance(scales, list) or len(means) != len(features) or len(scales) != len(features):
                raise HTTPException(409, "Recorded training preprocessing contract is invalid.")
            numeric = (numeric - means) / scales
    if dtype.startswith("int"):
        if not bool((numeric == numeric.astype("int64")).all()):
            raise HTTPException(422, "Integer model input requires integral feature values.")
        limits = __import__("numpy").iinfo(dtype)
        if bool(((numeric < limits.min) | (numeric > limits.max)).any()):
            raise HTTPException(422, "Feature values exceed the selected model input dtype.")
        numeric = numeric.astype(dtype)
    if len(frame) > MAX_ROWS:
        raise HTTPException(422, f"Evaluation is limited to {MAX_ROWS} selected rows.")

    batch_size = config.get("batch_size", 128)
    if type(batch_size) is not int or not 1 <= batch_size <= MAX_BATCH:
        raise HTTPException(422, f"Batch size must be between 1 and {MAX_BATCH}.")
    # Each bounded batch is one isolated-container invocation in the current
    # worker contract; never let a small configured batch fan out per-row.
    batch_size = max(batch_size, math.ceil(len(frame) / MAX_WORKER_BATCHES))
    if batch_size * len(features) > MAX_ELEMENTS:
        raise HTTPException(422, "Batch tensor exceeds the worker element limit.")

    try:
        signature = DockerWorker().discover(
            model_bytes, model_hash, artifact.format, config.get("architecture")
        )["signature"]
    except WorkerError as exc:
        raise HTTPException(503, f"Isolated model signature is unavailable ({exc.code}).") from None
    input_specs = signature.get("inputs", [])
    if len(input_specs) != 1 or input_specs[0].get("name") != config["input_name"]:
        raise HTTPException(422, "This evaluation path requires one named model input matching the selected input.")
    model_shape = input_specs[0].get("shape")
    model_type = input_specs[0].get("type")
    model_dtype = {
        "tensor(float)": "float32", "tensor(double)": "float64",
        "tensor(int32)": "int32", "tensor(int64)": "int64",
    }.get(model_type, model_type)
    if model_dtype in SUPPORTED_DTYPES and dtype != model_dtype:
        raise HTTPException(422, f"Model signature requires {model_dtype}; selected dtype is {dtype}.")
    has_fixed_batch = False
    if isinstance(model_shape, list):
        if len(model_shape) != 2:
            raise HTTPException(422, "Tabular mapping supports rank-2 [batch, features] inputs only.")
        fixed_batch = model_shape[0]
        fixed_features = model_shape[-1]
        if type(fixed_features) is int and fixed_features != len(features):
            raise HTTPException(422, f"Model expects {fixed_features} features; selected mapping has {len(features)}.")
        if type(fixed_batch) is int:
            has_fixed_batch = True
            batch_size = fixed_batch
            if batch_size <= 0 or batch_size > MAX_BATCH:
                raise HTTPException(422, "Model fixed batch dimension exceeds supported execution limits.")
    if batch_size * len(features) > MAX_ELEMENTS:
        raise HTTPException(422, "Model batch shape exceeds the worker element limit.")
    if has_fixed_batch and len(frame) % batch_size:
        raise HTTPException(422, "Selected row count must be divisible by the model's fixed batch size.")
    if math.ceil(len(frame) / batch_size) > MAX_WORKER_BATCHES:
        raise HTTPException(422, "This model requires more than 64 isolated batch executions; evaluation scope is too large.")
    output_specs = signature.get("outputs", [])
    named_outputs = [spec.get("name") for spec in output_specs if isinstance(spec, dict) and spec.get("name")]
    if len(named_outputs) > 1 and config.get("output_name") not in named_outputs:
        raise HTTPException(422, "Select one of the discovered named model outputs.")
    if config.get("output_name") and named_outputs and config["output_name"] not in named_outputs:
        raise HTTPException(422, "Selected model output is not present in the current artifact signature.")
    selected_spec = next((spec for spec in output_specs
                          if isinstance(spec, dict) and spec.get("name") == config.get("output_name")), None)
    if selected_spec is None and len(output_specs) == 1 and isinstance(output_specs[0], dict):
        selected_spec = output_specs[0]
    output_shape = selected_spec.get("shape") if selected_spec else None
    if isinstance(output_shape, list) and len(output_shape) in (1, 2):
        width = output_shape[-1] if len(output_shape) == 2 else 1
        if type(width) is int:
            if task == "regression" and width != 1:
                raise HTTPException(422, "Regression evaluation requires one output value per row.")
            if interpretation in {"direct_class_labels", "binary_probability", "binary_logit"} and width != 1:
                raise HTTPException(422, "Selected interpretation requires one scalar output per row.")
            if interpretation in {"multiclass_logits", "multiclass_probabilities"} and width != len(labels):
                raise HTTPException(422, "Model output width must match the explicit class-label mapping.")

    predictions: list[float] = []
    worker_runs = []
    for offset in range(0, len(frame), batch_size):
        batch = numeric[offset:offset + batch_size]
        vector = {"id": f"evaluation-{offset}", "inputs": {
            config["input_name"]: {"dtype": dtype, "shape": [len(batch), len(features)],
                                   "values": batch.reshape(-1).tolist()}
        }}
        result = DockerWorker().predict(model_bytes, model_hash, artifact.format,
                                        [vector], config.get("architecture"))
        worker_runs.append(result.get("execution", {}))
        entry = result["vectors"][0]
        if entry["status"] != "PASS":
            raise HTTPException(422, "Model worker rejected the configured input or failed execution.")
        tensor = _tensor_output(entry["output"], config.get("output_name"))
        shape, values = tensor["shape"], tensor["values"]
        rows = len(batch)
        if len(shape) == 1 and shape[0] == rows:
            predictions.extend(float(value) for value in values)
        elif len(shape) == 2 and shape[0] == rows and shape[1] == 1:
            predictions.extend(float(value) for value in values)
        elif len(shape) == 2 and shape[0] == rows and shape[1] > 1:
            # Preserve per-row score vectors for explicit class-score modes.
            width = shape[1]
            predictions.extend(values[i:i + width] for i in range(0, len(values), width))
        else:
            raise HTTPException(422, "Model output shape does not align with the selected evaluation rows.")

    if task == "regression":
        if interpretation != "regression_scalar" or any(isinstance(p, list) for p in predictions):
            raise HTTPException(422, "Regression requires one scalar prediction per row.")
        actual = actual_targets
        predicted = [float(value) for value in predictions]
        if not all(math.isfinite(value) for value in predicted):
            raise HTTPException(422, "Regression predictions must be finite.")
        metrics = _regression_metrics(actual, predicted)
    else:
        actual = actual_targets
        if interpretation == "direct_class_labels":
            predicted = [str(int(value)) if isinstance(value, (int, float)) and float(value).is_integer()
                         else str(value) for value in predictions]
        elif interpretation in {"binary_probability", "binary_logit"}:
            if len(labels) != 2 or any(isinstance(p, list) for p in predictions):
                raise HTTPException(422, "Binary score interpretation requires two labels and scalar outputs.")
            positive = str(config["positive_class"])
            threshold = config.get("decision_threshold", 0.5)
            scores = []
            for raw in predictions:
                score = float(raw)
                if interpretation == "binary_logit":
                    if not math.isfinite(score):
                        raise HTTPException(422, "Binary logits must be finite.")
                    score = 1 / (1 + math.exp(-max(-80, min(80, score))))
                if not math.isfinite(score) or not 0 <= score <= 1:
                    raise HTTPException(422, "Binary scores must resolve to finite probabilities in [0, 1].")
                scores.append(score)
            predicted = [positive if score >= threshold else next(label for label in labels if label != positive)
                         for score in scores]
        else:
            if any(not isinstance(p, list) or len(p) != len(labels) for p in predictions):
                raise HTTPException(422, "Multiclass output width must match the configured class mapping.")
            scores_matrix = []
            for row in predictions:
                scores = [float(value) for value in row]
                if interpretation == "multiclass_logits":
                    if not all(math.isfinite(value) for value in scores):
                        raise HTTPException(422, "Multiclass logits must be finite.")
                    maximum = max(scores)
                    exps = [math.exp(max(-80, min(0, value - maximum))) for value in scores]
                    denom = sum(exps)
                    scores = [value / denom for value in exps]
                if not all(math.isfinite(value) and 0 <= value <= 1 for value in scores):
                    raise HTTPException(422, "Multiclass scores must be finite probabilities in [0, 1].")
                if abs(sum(scores) - 1.0) > 1e-3:
                    raise HTTPException(422, "Multiclass probability outputs must sum to one.")
                scores_matrix.append(scores)
            predicted = [labels[max(range(len(row)), key=row.__getitem__)] for row in scores_matrix]
        metrics = _classification_metrics(actual, predicted, labels)
    metrics["evidence_origin"] = "locally_executed_evaluation"
    record_ids, identity_scope = evaluated_record_ids(
        db,
        dataset,
        source_operation_id,
        source_hash,
        source_frame,
        selected_source_positions,
    )
    prediction_reference = persist_prediction_evidence(
        evaluation_id=evaluation.id,
        owner_id=user_id,
        dataset_id=dataset.id,
        model_id=artifact.id,
        model_sha256=model_hash,
        source=source_identity,
        original_sha256=str(dataset.file_sha256),
        record_ids=record_ids,
        identity_scope=identity_scope,
        targets=actual,
        predictions=predicted,
        protocol={
            "task_type": task,
            "target_column": evaluation.target_column,
            "partition_column": partition_column,
            "evaluation_label": str(partition_label),
            "class_labels": labels if task != "regression" else None,
            "positive_class": config.get("positive_class"),
            "decision_threshold": config.get("decision_threshold", 0.5),
            "output_interpretation": interpretation,
            "metric_definitions": metrics.get("metric_definitions"),
            "training_run_id": (
                training_contract.get("training_run_id")
                if isinstance(training_contract, dict) else None
            ),
            "feature_columns": features,
            "preprocessing": (
                training_contract.get("preprocessing") if isinstance(training_contract, dict)
                else "none; only explicitly model-ready numeric values accepted"
            ),
        },
    )
    metrics["evaluation_evidence"] = {
        "evidence_origin": "locally_executed_evaluation",
        "evaluated_samples": len(actual),
        "model_id": artifact.id, "model_sha256": model_hash, "dataset_id": dataset.id,
        "source": source_identity, "feature_columns": features, "target_column": evaluation.target_column,
        "partition_column": partition_column, "evaluation_label": partition_label,
        "task_type": task, "output_interpretation": interpretation,
        "class_labels": labels if task != "regression" else None,
        "positive_class": config.get("positive_class"),
        "decision_threshold": config.get("decision_threshold", 0.5),
        "metric_definitions": metrics.get("metric_definitions"),
        "batch_size": batch_size, "preprocessing": (
            training_contract.get("preprocessing") if isinstance(training_contract, dict)
            else "none; only explicitly model-ready numeric values accepted"
        ),
        "prediction_alignment": "input row order; every selected row evaluated",
        "training_provenance": (
            training_contract.get("training_provenance")
            if isinstance(training_contract, dict)
            else "unknown for the registered fixed model"
        ),
        "training_run_id": (
            training_contract.get("training_run_id")
            if isinstance(training_contract, dict) else None
        ),
        "worker_runs": worker_runs,
        "prediction_evidence": prediction_reference,
    }
    return metrics


def train_controlled_linear(db: Session, user_id: str, request) -> models.ModelArtifact:
    """Train an allowlisted Linear/Logistic model inside the trusted worker."""
    if os.environ.get("MODEL_WORKER_TRAINING_ENABLED", "").lower() != "true":
        raise HTTPException(503, "Controlled training is disabled until the reviewed immutable worker image is rebuilt and explicitly enabled.")
    if request.train_label == request.test_label:
        raise HTTPException(422, "Training and held-out partition labels must be different.")
    features = request.feature_columns
    if len(set(features)) != len(features) or request.target_column in features:
        raise HTTPException(422, "Features must be unique and must not include the target.")
    expected_estimator = "logistic_regression" if request.task_type != "regression" else "linear_regression"
    if request.estimator != expected_estimator:
        raise HTTPException(422, f"Task requires the allowlisted {expected_estimator} estimator.")
    if request.task_type != "regression" and (
        not request.class_labels or len(set(request.class_labels)) != len(request.class_labels)
    ):
        raise HTTPException(422, "Classification training requires an explicit unique class-label mapping.")
    dataset = db.query(models.Dataset).filter_by(
        id=request.dataset_id, owner_user_id=user_id
    ).first()
    if dataset is None:
        raise HTTPException(404, "Dataset not found.")
    if request.source_operation_id:
        repair = db.query(models.RepairRecord).filter_by(id=request.source_operation_id).first()
        if repair is None or repair.dataset_id != dataset.id:
            raise HTTPException(404, "Selected repair artifact does not belong to this dataset.")
        path, _, _ = resolve_remediation_artifact(
            db=db, operation_id=request.source_operation_id, owner_user_id=user_id, artifact="dataset"
        )
        source_hash = compute_file_sha256(path)
        source = {"kind": "repair_artifact", "operation_id": request.source_operation_id, "sha256": source_hash}
    else:
        if not verify_dataset_integrity(dataset):
            raise HTTPException(409, "Original dataset failed integrity verification.")
        path = Path(get_dataset_file_path(dataset))
        source_hash = dataset.file_sha256
        source = {"kind": "original_dataset", "dataset_id": dataset.id, "sha256": source_hash}
    frame = _load_frame(path)
    required = features + [request.target_column, request.partition_column]
    if any(column not in frame.columns for column in required):
        raise HTTPException(422, "Target, partition or selected feature is missing from the chosen source.")
    if frame[required].isna().any().any():
        raise HTTPException(422, "Training and held-out columns contain missing values; supported preprocessing does not impute.")
    train_mask = frame[request.partition_column].astype(str) == request.train_label
    test_mask = frame[request.partition_column].astype(str) == request.test_label
    train, heldout = frame.loc[train_mask], frame.loc[test_mask]
    if train.empty or heldout.empty:
        raise HTTPException(422, "Both configured training and held-out partitions must contain rows.")
    if len(train) > 1000 or len(heldout) > 1000:
        raise HTTPException(422, "Controlled training is limited to 1,000 rows per partition.")
    if any(not pd.api.types.is_numeric_dtype(frame[column]) for column in features):
        raise HTTPException(422, "Controlled estimators currently require numeric features; categorical encoding is unsupported.")
    try:
        x_train = train[features].to_numpy(dtype="float64")
        x_test = heldout[features].to_numpy(dtype="float64")
    except (TypeError, ValueError):
        raise HTTPException(422, "Selected features cannot be converted to finite numeric tensors.") from None
    if not all(math.isfinite(float(v)) for matrix in (x_train, x_test) for row in matrix for v in row):
        raise HTTPException(422, "Training or held-out features contain non-finite values.")
    if request.task_type == "regression":
        try:
            y_train = [float(value) for value in train[request.target_column]]
            y_heldout = [float(value) for value in heldout[request.target_column]]
        except (ValueError, TypeError):
            raise HTTPException(422, "Training and held-out regression targets must be numeric.") from None
        if not all(math.isfinite(value) for value in y_train + y_heldout):
            raise HTTPException(422, "Training and held-out regression targets must be finite.")
        labels = None
    else:
        labels = request.class_labels
        y_train = [str(value) for value in train[request.target_column]]
        y_heldout = [str(value) for value in heldout[request.target_column]]
        if any(value not in labels for value in y_train + y_heldout):
            raise HTTPException(422, "Training and held-out labels must match the explicit class mapping.")
        if set(y_train) != set(labels):
            raise HTTPException(422, "Every configured class must occur in the training partition.")
    if request.preprocessing == "standardize":
        means = x_train.mean(axis=0)
        scales = x_train.std(axis=0)
        scales[scales == 0] = 1.0
        x_train = (x_train - means) / scales
        preprocessing = {"method": "standardize", "fit_scope": "training_partition_only",
                         "mean": means.tolist(), "scale": scales.tolist()}
    else:
        preprocessing = {"method": "none", "fit_scope": "none"}
    payload = {
        "task": "regression" if request.task_type == "regression" else "classification",
        "features": x_train.tolist(), "targets": y_train,
        "seed": request.seed, "iterations": request.iterations,
        "learning_rate": request.learning_rate,
    }
    if labels is not None:
        payload["class_labels"] = labels
    if len(json.dumps(payload, allow_nan=False, separators=(",", ":")).encode("utf-8")) > 1_800_000:
        raise HTTPException(413, "Training data exceeds the bounded worker request limit.")
    try:
        model_bytes, runtime = DockerWorker().fit_linear(payload)
    except WorkerError as exc:
        raise HTTPException(503, f"Controlled training is unavailable in the configured worker ({exc.code}).") from None
    import hashlib as _hashlib
    digest = _hashlib.sha256(model_bytes).hexdigest()
    storage_name, stored_hash, size = save_model_artifact(model_bytes, f"controlled-{digest[:12]}.pt")
    if stored_hash != digest:
        raise HTTPException(500, "Trained artifact integrity check failed.")
    metadata = {
        "architecture": "linear-f32-v1",
        "dlcv_training": {
            "training_run_id": str(uuid.uuid4()),
            "experiment_type": "controlled_retraining",
            "estimator": request.estimator,
            "task_type": request.task_type,
            "dataset_id": dataset.id,
            "dataset_source": source,
            "feature_columns": features,
            "target_column": request.target_column,
            "partition_column": request.partition_column,
            "train_label": request.train_label,
            "heldout_label": request.test_label,
            "preprocessing": preprocessing,
            "configuration": {"seed": request.seed, "iterations": request.iterations,
                              "learning_rate": request.learning_rate, "class_labels": labels},
            "worker_runtime": runtime,
            "training_samples": len(train),
            "heldout_samples": len(heldout),
            "training_provenance": "controlled worker training; no arbitrary scripts",
        },
    }
    model = models.ModelArtifact(
        owner_user_id=user_id, name=f"Controlled {request.estimator}",
        version=f"experiment-{digest[:12]}", storage_filename=storage_name,
        original_filename=f"controlled-{digest[:12]}.pt", format="PyTorch",
        sha256=digest, size_bytes=size, metadata_json=metadata,
    )
    db.add(model)
    db.commit()
    db.refresh(model)
    return model
