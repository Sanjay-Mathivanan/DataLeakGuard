"""Private, integrity-checked prediction evidence for local evaluations."""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import os
import uuid
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from app.services.remediation_service import (
    _load_parent_identity_rows,
    _source_row_identity,
)
from app.utils.file_storage import PROCESSED_DIR, compute_file_sha256

EVIDENCE_VERSION = "1.0"
MAX_EVIDENCE_BYTES = 16 * 1024 * 1024
MAX_EVALUATED_ROWS = 3000


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _evidence_path(evaluation_id: str) -> Path:
    # The caller supplies a database-generated UUID, never a client path.
    if not isinstance(evaluation_id, str) or not evaluation_id or Path(evaluation_id).name != evaluation_id:
        raise HTTPException(409, "Evaluation evidence identity is invalid.")
    root = PROCESSED_DIR.resolve()
    path = (root / f"{evaluation_id}-predictions.json").resolve()
    try:
        path.relative_to(root)
    except ValueError:
        raise HTTPException(409, "Evaluation evidence path is invalid.") from None
    return path


def evaluated_record_ids(db, dataset, source_operation_id, source_hash, frame, selected_positions):
    """Resolve identities in exact source row order, or use snapshot-local IDs.

    A repaired artifact only receives original-snapshot identities when its
    existing verified identity sidecar is present and valid. Historical
    artifacts without that mapping receive identities scoped to the exact
    source hash and are never joined across different artifact hashes.
    """
    if source_operation_id is None:
        if not dataset.file_sha256 or not hmac.compare_digest(dataset.file_sha256, source_hash):
            raise HTTPException(409, "Original dataset identity is unavailable.")
        source_rows = [
            {"identity": _source_row_identity(source_hash, ordinal), "original_ordinal": ordinal}
            for ordinal in range(len(frame))
        ]
        scope = "original_dataset"
    else:
        source_rows, reason, _, _ = _load_parent_identity_rows(
            db=db,
            dataset=dataset,
            source_operation_id=source_operation_id,
            source_hash=source_hash,
            row_count=len(frame),
        )
        if source_rows is None:
            source_rows = [
                {
                    "identity": _digest({
                        "scope": "artifact_snapshot_v1",
                        "source_sha256": source_hash,
                        "row_ordinal": ordinal,
                    }),
                    "original_ordinal": None,
                }
                for ordinal in range(len(frame))
            ]
            scope = "artifact_snapshot"
        else:
            scope = "original_dataset"
    try:
        ids = [source_rows[int(position)]["identity"] for position in selected_positions]
    except (IndexError, TypeError, ValueError, KeyError):
        raise HTTPException(409, "Evaluation record identity mapping is inconsistent.") from None
    if len(ids) != len(set(ids)):
        raise HTTPException(409, "Evaluation record identities are ambiguous.")
    return ids, scope


def persist_prediction_evidence(
    *,
    evaluation_id: str,
    owner_id: str,
    dataset_id: str,
    model_id: str,
    model_sha256: str,
    source: dict,
    original_sha256: str,
    record_ids: list[str],
    identity_scope: str,
    targets: list,
    predictions: list,
    protocol: dict,
) -> dict:
    if (
        not record_ids
        or len(record_ids) > MAX_EVALUATED_ROWS
        or len(record_ids) != len(targets)
        or len(record_ids) != len(predictions)
        or len(set(record_ids)) != len(record_ids)
    ):
        raise HTTPException(422, "Prediction evidence cardinality or identity validation failed.")
    payload = {
        "schema_version": EVIDENCE_VERSION,
        "evaluation_id": evaluation_id,
        "owner_id": owner_id,
        "dataset_id": dataset_id,
        "model_id": model_id,
        "model_sha256": model_sha256,
        "source": source,
        "original_sha256": original_sha256,
        "identity_scope": identity_scope,
        "record_ids": record_ids,
        "targets": targets,
        "predictions": predictions,
        "protocol": protocol,
        "evaluated_samples": len(record_ids),
    }
    population_rows = sorted(
        zip(record_ids, targets, strict=True),
        key=lambda row: row[0],
    )
    population_digest = _digest({
        "dataset_id": dataset_id,
        "original_sha256": original_sha256 if identity_scope == "original_dataset" else None,
        "source_sha256": source["sha256"] if identity_scope == "artifact_snapshot" else None,
        "identity_scope": identity_scope,
        "records": population_rows,
    })
    payload["population_digest"] = population_digest
    payload["evidence_sha256"] = _digest(payload)
    encoded = _canonical(payload).encode("utf-8")
    if len(encoded) > MAX_EVIDENCE_BYTES:
        raise HTTPException(413, "Prediction evidence exceeds the 16 MiB limit.")
    path = _evidence_path(evaluation_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("xb") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return {
        "status": "verified",
        "schema_version": EVIDENCE_VERSION,
        "artifact_sha256": compute_file_sha256(path),
        "evidence_sha256": payload["evidence_sha256"],
        "population_digest": population_digest,
        "identity_scope": identity_scope,
        "evaluated_samples": len(record_ids),
        "record_identity_coverage": 1.0,
    }


def load_prediction_evidence(evaluation, db=None, user_id: str | None = None) -> dict | None:
    metrics = evaluation.metrics_json if isinstance(evaluation.metrics_json, dict) else {}
    execution = metrics.get("evaluation_evidence")
    reference = execution.get("prediction_evidence") if isinstance(execution, dict) else None
    if not isinstance(reference, dict) or reference.get("status") != "verified":
        return None
    path = _evidence_path(evaluation.id)
    try:
        if not path.is_file() or path.stat().st_size > MAX_EVIDENCE_BYTES:
            raise HTTPException(409, "Prediction evidence is missing or exceeds its integrity limit.")
        actual_file_hash = compute_file_sha256(path)
        if not hmac.compare_digest(actual_file_hash, str(reference.get("artifact_sha256", ""))):
            raise HTTPException(409, "Prediction evidence artifact hash does not match.")
        with path.open("rb") as stream:
            raw = stream.read(MAX_EVIDENCE_BYTES + 1)
        if len(raw) > MAX_EVIDENCE_BYTES:
            raise HTTPException(409, "Prediction evidence exceeds its integrity limit.")
        def unique_object(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("Duplicate evidence key.")
                result[key] = value
            return result

        payload = json.loads(raw, object_pairs_hook=unique_object)
    except HTTPException:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        raise HTTPException(409, "Prediction evidence is unreadable.") from None
    if not isinstance(payload, dict):
        raise HTTPException(409, "Prediction evidence is malformed.")
    evidence_digest = payload.pop("evidence_sha256", None)
    count = payload.get("evaluated_samples")
    ids, targets, predictions = (
        payload.get("record_ids"), payload.get("targets"), payload.get("predictions")
    )
    protocol = payload.get("protocol")
    source = payload.get("source")
    if (
        not isinstance(ids, list)
        or not isinstance(targets, list)
        or not isinstance(predictions, list)
        or not isinstance(source, dict)
        or not isinstance(protocol, dict)
    ):
        raise HTTPException(409, "Prediction evidence structure is invalid.")
    if max(len(ids), len(targets), len(predictions)) > MAX_EVALUATED_ROWS:
        raise HTTPException(409, "Prediction evidence exceeds the evaluated-record limit.")
    if any(not isinstance(identity, str) or len(identity) != 64
           or any(character not in "0123456789abcdef" for character in identity)
           for identity in ids):
        raise HTTPException(409, "Prediction evidence contains invalid record identities.")
    if not isinstance(source.get("sha256"), str) or len(source["sha256"]) != 64:
        raise HTTPException(409, "Prediction evidence source hash is invalid.")
    population_rows = (
        sorted(zip(ids, targets, strict=True), key=lambda row: row[0])
        if len(ids) == len(targets)
        else None
    )
    scope = payload.get("identity_scope")
    expected_population = _digest({
        "dataset_id": payload.get("dataset_id"),
        "original_sha256": payload.get("original_sha256") if scope == "original_dataset" else None,
        "source_sha256": source.get("sha256") if scope == "artifact_snapshot" else None,
        "identity_scope": scope,
        "records": population_rows,
    }) if population_rows is not None else None
    if (
        evidence_digest != _digest(payload)
        or evidence_digest != reference.get("evidence_sha256")
        or payload.get("schema_version") != EVIDENCE_VERSION
        or payload.get("evaluation_id") != evaluation.id
        or payload.get("owner_id") != evaluation.owner_user_id
        or payload.get("dataset_id") != evaluation.dataset_id
        or payload.get("model_id") != evaluation.model_artifact_id
        or type(count) is not int
        or count <= 0 or count > MAX_EVALUATED_ROWS
        or len(ids) != count or len(targets) != count or len(predictions) != count
        or len(set(ids)) != count
        or payload.get("population_digest") != reference.get("population_digest")
        or payload.get("population_digest") != expected_population
        or payload.get("identity_scope") not in {"original_dataset", "artifact_snapshot"}
        or reference.get("evaluated_samples") != count
    ):
        raise HTTPException(409, "Prediction evidence binding, digest, population, or cardinality is invalid.")
    execution_evidence = execution
    recorded_source = execution_evidence.get("source") if isinstance(execution_evidence, dict) else None
    raw_split_config = getattr(evaluation, "split_config", None)
    split_config = raw_split_config if isinstance(raw_split_config, dict) else {}
    configured_source_operation = split_config.get("source_operation_id")
    if (
        not isinstance(recorded_source, dict)
        or recorded_source.get("kind") != payload["source"].get("kind")
        or recorded_source.get("operation_id") != payload["source"].get("operation_id")
        or recorded_source.get("sha256") != source.get("sha256")
        or execution_evidence.get("model_sha256") != payload.get("model_sha256")
        or execution_evidence.get("model_id") != evaluation.model_artifact_id
        or execution_evidence.get("dataset_id") != evaluation.dataset_id
        or payload.get("protocol", {}).get("target_column") != getattr(evaluation, "target_column", None)
        or payload.get("protocol", {}).get("task_type") != split_config.get("task_type")
        or source.get("operation_id") != configured_source_operation
    ):
        raise HTTPException(409, "Prediction evidence does not match its evaluation execution record.")
    if db is not None:
        from app.core.dataset_service import verify_dataset_integrity
        from app.db import models
        from app.services.evaluation_execution import model_snapshot
        from app.services.remediation_service import resolve_remediation_artifact

        dataset = db.query(models.Dataset).filter_by(
            id=evaluation.dataset_id,
            owner_user_id=user_id or evaluation.owner_user_id,
        ).first()
        model = db.query(models.ModelArtifact).filter_by(
            id=evaluation.model_artifact_id,
            owner_user_id=user_id or evaluation.owner_user_id,
        ).first()
        if dataset is None or model is None:
            raise HTTPException(404, "Evaluation asset not found.")
        model_hash = hashlib.sha256(model_snapshot(model)).hexdigest()
        if model_hash != payload.get("model_sha256"):
            raise HTTPException(409, "Evaluation model artifact no longer matches its evidence.")
        model_metadata = model.metadata_json if isinstance(model.metadata_json, dict) else {}
        training_metadata = model_metadata.get("dlcv_training")
        expected_training_run = (
            training_metadata.get("training_run_id")
            if isinstance(training_metadata, dict) else None
        )
        if protocol.get("training_run_id") != expected_training_run:
            raise HTTPException(409, "Evaluation training provenance does not match its registered model metadata.")
        if dataset.file_sha256 != payload.get("original_sha256") or not verify_dataset_integrity(dataset):
            raise HTTPException(409, "Evaluation original dataset no longer matches its evidence.")
        source = payload.get("source") or {}
        if source.get("kind") == "repair_artifact":
            if not source.get("operation_id"):
                raise HTTPException(409, "Evaluation repair artifact binding is incomplete.")
            source_path, _, _ = resolve_remediation_artifact(
                db=db,
                operation_id=source["operation_id"],
                owner_user_id=user_id or evaluation.owner_user_id,
                artifact="dataset",
            )
            if compute_file_sha256(source_path) != source.get("sha256"):
                raise HTTPException(409, "Evaluation repair artifact no longer matches its evidence.")
        elif source.get("kind") != "original_dataset" or source.get("sha256") != dataset.file_sha256:
            raise HTTPException(409, "Evaluation source artifact binding is invalid.")
    if protocol.get("task_type") == "regression":
        if any(type(value) not in (int, float) or not math.isfinite(float(value)) for value in targets + predictions):
            raise HTTPException(409, "Prediction evidence contains invalid regression values.")
    elif any(not isinstance(value, str) for value in targets + predictions):
        raise HTTPException(409, "Prediction evidence contains invalid classification labels.")
    payload["evidence_sha256"] = evidence_digest
    return payload


def matched_metrics(left: dict, right: dict) -> dict:
    """Recompute both metric sets from the verified identity intersection."""
    from app.services.evaluation_execution import _classification_metrics, _regression_metrics

    lp = left["protocol"]
    rp = right["protocol"]
    common_protocol = (
        "task_type", "target_column", "class_labels", "positive_class",
        "decision_threshold", "metric_definitions",
    )
    if any(lp.get(key) != rp.get(key) for key in common_protocol):
        return {"status": "unavailable", "reason": "Evaluation task, target, class mapping, or metric protocol differs."}
    if left["identity_scope"] != right["identity_scope"]:
        return {"status": "unavailable", "reason": "Identity scopes are not compatible."}
    if left["identity_scope"] == "artifact_snapshot" and left["source"].get("sha256") != right["source"].get("sha256"):
        return {"status": "unavailable", "reason": "Snapshot-local identities cannot be joined across artifact hashes."}
    left_rows = dict(zip(left["record_ids"], zip(left["targets"], left["predictions"], strict=True), strict=True))
    right_rows = dict(zip(right["record_ids"], zip(right["targets"], right["predictions"], strict=True), strict=True))
    shared = sorted(set(left_rows) & set(right_rows))
    mismatched = [identity for identity in shared if left_rows[identity][0] != right_rows[identity][0]]
    if mismatched:
        raise HTTPException(409, "Target values disagree for shared evaluated-record identities.")
    if not shared:
        return {
            "status": "unavailable",
            "reason": "The verified evaluated populations have no common records.",
            "baseline_evaluated_records": len(left_rows),
            "corrected_evaluated_records": len(right_rows),
            "matched_record_count": 0,
        }
    task = lp["task_type"]
    if task == "regression":
        actual = [float(left_rows[key][0]) for key in shared]
        baseline_pred = [float(left_rows[key][1]) for key in shared]
        corrected_pred = [float(right_rows[key][1]) for key in shared]
        baseline_metrics = _regression_metrics(actual, baseline_pred)
        corrected_metrics = _regression_metrics(actual, corrected_pred)
    else:
        labels = lp["class_labels"]
        actual = [left_rows[key][0] for key in shared]
        baseline_pred = [left_rows[key][1] for key in shared]
        corrected_pred = [right_rows[key][1] for key in shared]
        baseline_metrics = _classification_metrics(actual, baseline_pred, labels)
        corrected_metrics = _classification_metrics(actual, corrected_pred, labels)
    # The matched-comparison API returns aggregate evidence only. The internal
    # regression metric helper also creates bounded per-record diagnostic
    # samples for the evaluation workspace; those private values must not be
    # copied into comparison responses or report snapshots.
    for metrics in (baseline_metrics, corrected_metrics):
        for private_key in ("actual_sample", "predicted_sample", "residual_sample"):
            metrics.pop(private_key, None)
    return {
        "status": "verified",
        "population_relationship": (
            "identical" if len(shared) == len(left_rows) == len(right_rows)
            else "partially_overlapping"
        ),
        "baseline_evaluated_records": len(left_rows),
        "corrected_evaluated_records": len(right_rows),
        "matched_record_count": len(shared),
        "baseline_only_record_count": len(set(left_rows) - set(right_rows)),
        "corrected_only_record_count": len(set(right_rows) - set(left_rows)),
        "baseline_population_coverage": len(shared) / len(left_rows) if left_rows else None,
        "corrected_population_coverage": len(shared) / len(right_rows) if right_rows else None,
        "baseline_metrics": baseline_metrics,
        "corrected_metrics": corrected_metrics,
        "matched_subset_only": True,
        "causal_claim_supported": False,
    }
