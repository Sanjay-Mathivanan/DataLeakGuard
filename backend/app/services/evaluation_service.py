"""Persistence and lifecycle for fixed-model evaluation workflows.

Model bytes are never loaded here; actual inference is delegated to the
separately constrained Docker worker via ``evaluation_execution``.
"""
import hashlib
import json
import math
import uuid
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.db import models, leakage_models
from app.utils.artifact_storage import get_model_path
from app.utils.file_storage import get_file_path, compute_file_sha256
from app.core.dataset_service import verify_dataset_integrity
from app.services.activity_service import record_user_event
from app.services.docker_model_worker import WorkerError


def validate_evaluation_prerequisites(
    db: Session,
    model_artifact_id: str,
    dataset_id: str,
    target_column: Optional[Dict[str, Any]] = None,
    user_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Validate that all prerequisites for model evaluation are met.

    Args:
        db: Database session
        model_artifact_id: ID of the model artifact to evaluate
        dataset_id: ID of the dataset to evaluate on
        target_column: Optional target column specification (name, type, etc.)
        user_id: Optional user ID to validate ownership

    Returns:
        Dict with 'valid' (bool) and 'errors' (list of strings)
    """
    errors = []

    # 1. Validate model artifact exists and owned by user
    model_artifact = db.query(models.ModelArtifact).filter(
        models.ModelArtifact.id == model_artifact_id
    ).first()
    if not model_artifact:
        errors.append(f"Model artifact not found: {model_artifact_id}")
    else:
        # Check ownership if user_id provided
        if user_id and model_artifact.owner_user_id != user_id:
            errors.append(f"Model artifact {model_artifact_id} not owned by user {user_id}")
        else:
            # Verify model file exists and SHA-256 matches
            try:
                model_path = get_model_path(model_artifact.storage_filename)
                if not model_path.exists():
                    errors.append(f"Model artifact file not found on disk: {model_artifact.storage_filename}")
                else:
                    actual_sha256 = compute_file_sha256(model_path)
                    if actual_sha256 != model_artifact.sha256:
                        errors.append(
                            f"Model artifact SHA-256 mismatch: expected {model_artifact.sha256}, "
                            f"got {actual_sha256}. File may be corrupted."
                        )
            except ValueError as e:
                errors.append(f"Invalid model artifact path: {str(e)}")

        # Validate model artifact format is supported for external execution
        supported_formats = {"ONNX", "PyTorch", "TorchScript"}
        if model_artifact.format:
            if model_artifact.format not in supported_formats:
                errors.append(
                    f"Model artifact format '{model_artifact.format}' is not in the list of "
                    f"commonly supported formats for external evaluation: {supported_formats}. "
                    f"External execution may require conversion."
                )
        else:
            # Format not detected - warn but don't fail (external execution may still work)
            errors.append(
                "Model artifact format could not be detected from file extension. "
                "Supported formats for external evaluation: ONNX (.onnx), PyTorch (.pt/.pth), TorchScript (.torchscript)."
            )

    # 2. Validate dataset exists and owned by user
    dataset = db.query(models.Dataset).filter(
        models.Dataset.id == dataset_id
    ).first()
    if not dataset:
        errors.append(f"Dataset not found: {dataset_id}")
    else:
        # Check ownership if user_id provided
        if user_id and dataset.owner_user_id != user_id:
            errors.append(f"Dataset {dataset_id} not owned by user {user_id}")
        else:
            # Verify dataset integrity using the utility function
            if not verify_dataset_integrity(dataset):
                errors.append(
                    f"Dataset integrity check failed: file missing or SHA-256 mismatch "
                    f"(expected {dataset.file_sha256})"
                )

            # 3. Validate target column exists in dataset (if provided)
            if target_column and isinstance(target_column, dict):
                column_name = target_column.get("name")
                if column_name:
                    # Check dataset columns metadata
                    dataset_columns = dataset.columns
                    if isinstance(dataset_columns, list):
                        column_names = [c.get("name") for c in dataset_columns if isinstance(c, dict)]
                        if column_name not in column_names:
                            errors.append(
                                f"Target column '{column_name}' not found in dataset columns: {column_names}"
                            )
                    elif dataset_columns is None:
                        # Can't validate without column metadata - warn but don't fail
                        pass
                else:
                    errors.append("Target column specification missing 'name' field")

    return {
        "valid": len(errors) == 0,
        "errors": errors
    }


def create_evaluation_config(
    db: Session,
    owner_id: str,
    model_artifact_id: str,
    dataset_id: str,
    evaluation_type: str,
    split_strategy: str,
    split_config: Optional[Dict[str, Any]] = None,
    target_column: Optional[Dict[str, Any]] = None
) -> models.ModelEvaluation:
    """
    Create a new evaluation configuration record with status='pending'.

    This records a validated evaluation request as pending. Actual execution
    occurs only when the owner invokes ``execute_evaluation``.

    Args:
        db: Database session
        owner_id: User ID who owns this evaluation
        model_artifact_id: ID of the model artifact
        dataset_id: ID of the dataset
        evaluation_type: 'baseline', 'post_remediation', or 'comparison'
        split_strategy: Name of split strategy used (e.g., 'random', 'temporal', 'stratified')
        split_config: Configuration for the split strategy
        target_column: Target column specification

    Returns:
        Created ModelEvaluation record
    """
    # Validate evaluation_type
    valid_types = {"baseline", "post_remediation", "comparison"}
    if evaluation_type not in valid_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid evaluation_type. Must be one of: {valid_types}"
        )

    # Validate prerequisites first (including ownership check via owner_id)
    validation = validate_evaluation_prerequisites(
        db, model_artifact_id, dataset_id, target_column, user_id=owner_id
    )
    if not validation["valid"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Evaluation prerequisites not met", "errors": validation["errors"]}
        )

    # Create evaluation record
    evaluation = models.ModelEvaluation(
        owner_user_id=owner_id,
        model_artifact_id=model_artifact_id,
        dataset_id=dataset_id,
        evaluation_type=evaluation_type,
        split_strategy=split_strategy,
        split_config=split_config,
        target_column=target_column,
        metrics_json=None,  # Will be populated when external results are provided
        raw_predictions_path=None,
        status="pending",
        error_info=None,
    )
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)

    # Record audit event
    record_user_event(
        db,
        user_id=owner_id,
        event_type="evaluation_config_created",
        outcome="success",
        title="Model Evaluation Configuration Created",
        message=f"Created evaluation config for model {model_artifact_id} on dataset {dataset_id}",
        dataset_id=dataset_id,
        operation_id=evaluation.id,
        details={
            "evaluation_type": evaluation_type,
            "split_strategy": split_strategy,
            "split_config": split_config,
            "target_column": target_column,
        },
        deduplication_key=f"eval_config:{evaluation.id}",
    )

    return evaluation


def execute_evaluation(
    db: Session,
    evaluation_id: str,
    user_id: str
) -> models.ModelEvaluation:
    """Run the explicitly configured fixed-model evaluation in the isolated worker."""
    evaluation = db.query(models.ModelEvaluation).filter(
        models.ModelEvaluation.id == evaluation_id
    ).first()
    if not evaluation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evaluation not found: {evaluation_id}"
        )

    # Validate ownership
    if evaluation.owner_user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to execute this evaluation"
        )

    claimed = db.query(models.ModelEvaluation).filter(
        models.ModelEvaluation.id == evaluation_id,
        models.ModelEvaluation.owner_user_id == user_id,
        models.ModelEvaluation.status.in_(["pending", "failed"]),
    ).update({"status": "running", "error_info": None}, synchronize_session=False)
    if not claimed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Evaluation is already completed or running"
        )
    db.commit()
    db.refresh(evaluation)
    try:
        from app.services.evaluation_execution import run_fixed_model_evaluation
        evaluation.metrics_json = run_fixed_model_evaluation(db, evaluation, user_id)
        evaluation.status = "completed"
        evaluation.error_info = None
        outcome = "success"
        event_type = "evaluation_completed"
        message = "Fixed-model evaluation completed using isolated inference."
    except Exception as exc:
        db.rollback()
        evaluation = db.query(models.ModelEvaluation).filter(
            models.ModelEvaluation.id == evaluation_id,
            models.ModelEvaluation.owner_user_id == user_id,
        ).first()
        if evaluation is None:
            raise HTTPException(status_code=404, detail="Evaluation not found")
        evaluation.status = "failed"
        evaluation.metrics_json = None
        detail = getattr(exc, "detail", None)
        code = (detail.get("code") if isinstance(detail, dict) else None)
        message = detail if isinstance(detail, str) else (
            "Evaluation configuration or source data is invalid." if isinstance(exc, HTTPException)
            else "Isolated model execution failed."
        )
        if isinstance(exc, WorkerError):
            code = exc.code
        evaluation.error_info = {"error": code or "EVALUATION_FAILED", "message": message}
        outcome = "failed"
        event_type = "evaluation_failed"
    evaluation.completed_at = datetime.now(timezone.utc)
    record_user_event(
        db, user_id=user_id, event_type=event_type, outcome=outcome,
        title="Model Evaluation " + ("Completed" if outcome == "success" else "Failed"),
        message=message, dataset_id=evaluation.dataset_id, operation_id=evaluation_id,
        details={"status": evaluation.status, "error": evaluation.error_info},
        deduplication_key=f"eval_run:{evaluation_id}:{uuid.uuid4()}",
    )
    db.commit()
    db.refresh(evaluation)
    return evaluation


def compare_evaluations(
    db: Session,
    baseline_id: str,
    corrected_id: str,
    user_id: str,
    comparison_mode: str = "strict_identical_population",
) -> models.ModelEvaluationComparison:
    """
    Compare two completed evaluations.

    Only works if BOTH evaluations have actual metrics (status='completed' with metrics_json).

    Args:
        db: Database session
        baseline_id: ID of the baseline evaluation (e.g., before remediation)
        corrected_id: ID of the corrected evaluation (e.g., after remediation)
        user_id: User ID for ownership validation

    Returns:
        ModelEvaluationComparison record with metric deltas and conclusion
    """
    # Fetch both evaluations
    baseline = db.query(models.ModelEvaluation).filter(
        models.ModelEvaluation.id == baseline_id
    ).first()
    corrected = db.query(models.ModelEvaluation).filter(
        models.ModelEvaluation.id == corrected_id
    ).first()

    if not baseline:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Baseline evaluation not found: {baseline_id}"
        )
    if not corrected:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Corrected evaluation not found: {corrected_id}"
        )
    if baseline_id == corrected_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Baseline and corrected evaluations must be different records.",
        )

    # Validate ownership
    if baseline.owner_user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access baseline evaluation"
        )
    if corrected.owner_user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access corrected evaluation"
        )

    # Both must be completed with metrics
    for eval_obj, name in [(baseline, "baseline"), (corrected, "corrected")]:
        if eval_obj.status != "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{name.capitalize()} evaluation is not completed (status: {eval_obj.status})"
            )
        if not eval_obj.metrics_json:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{name.capitalize()} evaluation has no metrics"
            )

    # Both must be on the same dataset
    if baseline.dataset_id != corrected.dataset_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both evaluations must be on the same dataset"
        )

    # Compute comparison
    comparison_json = _compute_metric_comparison(baseline.metrics_json, corrected.metrics_json)
    compatibility = assess_evaluation_compatibility(
        baseline.metrics_json, corrected.metrics_json, comparison_mode
    )
    matched_evidence = None
    evidence_invalid = False
    try:
        from app.services.evaluation_evidence import (
            load_prediction_evidence,
            matched_metrics,
        )

        left_evidence = load_prediction_evidence(baseline, db, user_id)
        right_evidence = load_prediction_evidence(corrected, db, user_id)
        if left_evidence is not None and right_evidence is not None:
            matched_evidence = matched_metrics(left_evidence, right_evidence)
    except HTTPException:
        # Corrupt or stale evidence must fail closed, not turn into an aggregate
        # comparison. Keep the comparison record descriptive with the reason.
        matched_evidence = {
            "status": "invalid",
            "reason": "Prediction evidence integrity or artifact verification failed.",
        }
        evidence_invalid = True
    if evidence_invalid:
        compatibility = {
            "status": "DESCRIPTIVE_ONLY",
            "comparison_mode": comparison_mode,
            "reasons": ["Prediction evidence integrity or source/model verification failed; metric deltas are withheld."],
            "verified_conditions": [],
            "failed_conditions": ["prediction_evidence_integrity"],
            "permitted_calculations": ["show_each_evaluation_independently"],
            "causal_claim_supported": False,
        }

    if matched_evidence and matched_evidence.get("status") == "verified":
        compatibility = _assess_verified_comparison_purpose(
            comparison_mode,
            baseline,
            corrected,
            left_evidence,
            right_evidence,
            matched_evidence,
        )
        if compatibility["status"] == "COMPARABLE":
            comparison_json = _compute_metric_comparison(
                matched_evidence["baseline_metrics"],
                matched_evidence["corrected_metrics"],
            )
            matched_evidence["metric_differences"] = comparison_json["metric_deltas"]
            matched_evidence["percentage_point_differences"] = comparison_json[
                "percentage_point_differences"
            ]
            matched_evidence["metric_directions"] = comparison_json["metric_directions"]
            tolerance = 1e-9
            metric_performance = {}
            for metric, value in comparison_json["metric_deltas"].items():
                if not isinstance(value, (int, float)) or not math.isfinite(value):
                    metric_performance[metric] = {
                        "status": "unavailable",
                        "direction": comparison_json["metric_directions"].get(metric),
                    }
                    continue
                oriented_value = value * (
                    -1 if comparison_json["metric_directions"].get(metric) == "lower_is_better"
                    else 1
                )
                metric_performance[metric] = {
                    "status": (
                        "observed_improvement" if oriented_value > tolerance
                        else "observed_degradation" if oriented_value < -tolerance
                        else "no_observed_change"
                    ),
                    "direction": comparison_json["metric_directions"].get(metric),
                    "raw_delta": value,
                    "absolute_tolerance": tolerance,
                }
            matched_evidence["metric_performance"] = metric_performance
            oriented_changes = [
                value * (-1 if comparison_json["metric_directions"].get(key) == "lower_is_better" else 1)
                for key, value in comparison_json["metric_deltas"].items()
                if isinstance(value, (int, float)) and math.isfinite(value)
            ]
            improved = any(value > tolerance for value in oriented_changes)
            degraded = any(value < -tolerance for value in oriented_changes)
            matched_evidence["performance_assessment"] = (
                "mixed" if improved and degraded
                else "observed_improvement" if improved
                else "observed_degradation" if degraded
                else "no_observed_change" if oriented_changes
                else "inconclusive"
            )
            matched_evidence["classification_tolerance"] = {
                "absolute_metric_delta": tolerance,
                "method": "deterministic numerical tolerance; not a statistical test",
            }
        elif comparison_mode == "verified_matched_record":
            compatibility = {
                "status": "MATCHED_COMPARISON_UNAVAILABLE",
                "comparison_mode": comparison_mode,
                "reasons": compatibility.get("reasons") or [
                    "Verified evidence did not satisfy the selected comparison purpose."
                ],
                "failed_conditions": compatibility.get("failed_conditions") or [
                    "scientific_compatibility"
                ],
                "verified_conditions": [],
                "permitted_calculations": ["show_each_evaluation_independently"],
                "causal_claim_supported": False,
            }
    elif comparison_mode == "verified_matched_record":
        compatibility = {
            "status": "MATCHED_COMPARISON_UNAVAILABLE",
            "comparison_mode": comparison_mode,
            "reasons": [
                (matched_evidence or {}).get(
                    "reason",
                    "Both evaluations need complete, verified prediction-level evidence.",
                )
            ],
            "failed_conditions": ["prediction_level_evidence"],
            "verified_conditions": [],
            "permitted_calculations": ["show_each_evaluation_independently"],
            "causal_claim_supported": False,
        }
    if matched_evidence is not None:
        comparison_json["matched_record_comparison"] = matched_evidence
    comparison_json["comparison_mode"] = comparison_mode
    comparison_json["compatibility"] = compatibility
    if compatibility["status"] != "COMPARABLE":
        # Preserve recorded source metrics for inspection, but do not calculate
        # deltas across incompatible populations, model scopes, or evidence origins.
        comparison_json["metric_deltas"] = {key: None for key in comparison_json["metric_deltas"]}
        comparison_json["percentage_changes"] = {key: None for key in comparison_json["percentage_changes"]}
        comparison_json["percentage_point_differences"] = {}
        comparison_json["metric_directions"] = {}
        comparison_json["confusion_matrix_comparison"] = None

    # Determine conclusion
    if (
        compatibility["status"] == "COMPARABLE"
        and isinstance(matched_evidence, dict)
        and matched_evidence.get("status") == "verified"
    ):
        conclusion = {
            "observed_improvement": "improved",
            "observed_degradation": "degraded",
            "no_observed_change": "no_change",
        }.get(matched_evidence.get("performance_assessment"), "inconclusive")
    else:
        conclusion = _determine_conclusion(comparison_json) if compatibility["status"] == "COMPARABLE" else "inconclusive"

    # Create comparison record
    comparison = models.ModelEvaluationComparison(
        owner_user_id=user_id,
        baseline_evaluation_id=baseline_id,
        corrected_evaluation_id=corrected_id,
        dataset_id=baseline.dataset_id,
        comparison_json=comparison_json,
        conclusion=conclusion,
    )
    db.add(comparison)
    db.commit()
    db.refresh(comparison)

    # Record audit event
    record_user_event(
        db,
        user_id=user_id,
        event_type="evaluation_comparison_created",
        outcome="success",
        title="Model Evaluation Comparison Created",
        message=f"Compared evaluations {baseline_id} (baseline) vs {corrected_id} (corrected)",
        dataset_id=baseline.dataset_id,
        operation_id=comparison.id,
        details={
            "conclusion": conclusion,
            "metric_deltas": comparison_json.get("metric_deltas", {}),
        },
        deduplication_key=f"eval_compare:{comparison.id}",
    )

    return comparison


def assess_evaluation_compatibility(
    baseline_metrics: Dict[str, Any],
    corrected_metrics: Dict[str, Any],
    comparison_mode: str = "strict_identical_population",
) -> Dict[str, Any]:
    """Purpose-aware comparison that never infers population identity from counts.

    Model/retraining comparisons may vary model identity, but still require the
    persisted evaluation protocol and exact source artifact to agree. Modes
    requiring row-level population matching remain unavailable because current
    local evaluation persistence does not retain bounded prediction identities.
    """
    supported_modes = {
        "descriptive",
        "strict_identical_population",
        "verified_matched_record",
        "remediation_impact",
        "retraining_impact",
        "model_versus_model",
        "partition_impact",
    }
    if comparison_mode not in supported_modes:
        return {
            "status": "DESCRIPTIVE_ONLY",
            "comparison_mode": comparison_mode,
            "reasons": ["Unsupported comparison purpose."],
            "verified_conditions": [],
            "failed_conditions": ["comparison_mode"],
            "permitted_calculations": ["show_each_evaluation_independently"],
            "causal_claim_supported": False,
        }
    before_value = baseline_metrics.get("evaluation_evidence")
    after_value = corrected_metrics.get("evaluation_evidence")
    before = before_value if isinstance(before_value, dict) else {}
    after = after_value if isinstance(after_value, dict) else {}
    if comparison_mode == "descriptive":
        return {
            "status": "DESCRIPTIVE_ONLY",
            "comparison_mode": comparison_mode,
            "reasons": ["Descriptive mode does not authorize cross-evaluation metric deltas."],
            "verified_conditions": [],
            "failed_conditions": [],
            "permitted_calculations": ["show_each_evaluation_independently"],
            "causal_claim_supported": False,
        }
    if comparison_mode == "verified_matched_record":
        return {
            "status": "MATCHED_COMPARISON_UNAVAILABLE",
            "comparison_mode": comparison_mode,
            "reasons": ["Prediction-level record identities and aligned targets are not persisted for local evaluations."],
            "verified_conditions": [],
            "failed_conditions": ["prediction_record_identity"],
            "permitted_calculations": ["show_each_evaluation_independently"],
            "causal_claim_supported": False,
        }

    model_comparison = comparison_mode in {"model_versus_model", "retraining_impact"}
    keys = [
        "model_id", "model_sha256", "dataset_id", "evaluated_samples", "target_column", "partition_column", "evaluation_label",
        "feature_columns", "task_type", "output_interpretation", "preprocessing",
        "class_labels", "positive_class", "decision_threshold", "metric_definitions",
        "evidence_origin",
    ]
    if model_comparison:
        keys = [key for key in keys if key not in {"model_id", "model_sha256"}]
    reasons = []
    verified_conditions = []
    if not before or not after:
        reasons.append("One or both evaluations are legacy/external records without execution-scope evidence.")
    for key in keys:
        if before.get(key) != after.get(key):
            reasons.append(f"{key} differs or is unavailable.")
        elif before.get(key) is not None:
            verified_conditions.append(key)
    before_source_value = before.get("source")
    after_source_value = after.get("source")
    before_source = before_source_value if isinstance(before_source_value, dict) else {}
    after_source = after_source_value if isinstance(after_source_value, dict) else {}
    if before_source.get("kind") != after_source.get("kind"):
        reasons.append("Evaluation evidence originates from different source types.")
    if before_source.get("operation_id") != after_source.get("operation_id"):
        reasons.append("Evaluation evidence references different source artifacts.")
    if before_source.get("sha256") != after_source.get("sha256"):
        reasons.append("Evaluation source hashes differ; the evaluated populations are not established as identical.")
    elif before_source.get("sha256"):
        verified_conditions.append("source_sha256")
    if comparison_mode in {"remediation_impact", "partition_impact"} and not before.get("evaluated_record_ids"):
        reasons.append(
            "This purpose requires verified evaluated-record identity; current evaluation evidence contains no record identity mapping."
        )
    if comparison_mode in {
        "strict_identical_population", "remediation_impact", "retraining_impact",
        "model_versus_model", "partition_impact",
    }:
        # Aggregate evaluation metadata cannot prove record identity, distinct
        # model lineage, a retraining event, or partition membership.
        reasons.append(
            "Purpose-specific verified prediction and provenance evidence is required; aggregate metadata alone is insufficient."
        )
    comparable = False
    return {
        "status": "COMPARABLE" if comparable else "DESCRIPTIVE_ONLY",
        "comparison_mode": comparison_mode,
        "reasons": reasons,
        "verified_conditions": sorted(set(verified_conditions)),
        "failed_conditions": sorted(set(
            [
                key for key in keys
                if before.get(key) != after.get(key)
            ]
            + (
                ["purpose_specific_verified_evidence"]
                if comparison_mode in {
                    "strict_identical_population", "remediation_impact",
                    "retraining_impact", "model_versus_model", "partition_impact",
                }
                else []
            )
        )),
        "permitted_calculations": (
            ["metric_deltas", "percentage_point_differences", "metric_direction"]
            if comparable else ["show_each_evaluation_independently"]
        ),
        "warnings": (
            ["Different model artifacts are allowed; results are observed differences, not causal retraining effects."]
            if model_comparison else []
        ),
        "causal_claim_supported": False,
    }


def _assess_verified_comparison_purpose(
    comparison_mode: str,
    baseline: models.ModelEvaluation,
    corrected: models.ModelEvaluation,
    left: dict[str, Any],
    right: dict[str, Any],
    matched: dict[str, Any],
) -> dict[str, Any]:
    """Apply purpose-specific prerequisites after prediction evidence is verified."""
    left_protocol = left.get("protocol") if isinstance(left.get("protocol"), dict) else {}
    right_protocol = right.get("protocol") if isinstance(right.get("protocol"), dict) else {}
    reasons: list[str] = []
    verified: list[str] = [
        "integrity_verified_prediction_evidence",
        "identity_matched_records",
        "target_alignment",
    ]
    failed: list[str] = []

    required_protocol = (
        "task_type", "target_column", "output_interpretation",
        "metric_definitions",
    )
    if left_protocol.get("task_type") in {
        "classification", "binary_classification", "multiclass_classification",
    }:
        required_protocol += ("class_labels", "positive_class", "decision_threshold")
    for key in required_protocol:
        if left_protocol.get(key) is None or right_protocol.get(key) is None:
            reasons.append(f"Required evaluation protocol field '{key}' is unavailable.")
            failed.append(key)
        elif left_protocol.get(key) != right_protocol.get(key):
            reasons.append(f"Evaluation protocol field '{key}' differs.")
            failed.append(key)
        else:
            verified.append(key)

    relationship = matched.get("population_relationship")
    same_model = (
        left.get("model_id") == right.get("model_id")
        and left.get("model_sha256") == right.get("model_sha256")
    )
    distinct_model = (
        isinstance(left.get("model_sha256"), str)
        and isinstance(right.get("model_sha256"), str)
        and bool(left.get("model_sha256"))
        and left.get("model_sha256") != right.get("model_sha256")
    )
    same_features = (
        left_protocol.get("feature_columns") == right_protocol.get("feature_columns")
        and left_protocol.get("preprocessing") == right_protocol.get("preprocessing")
    )
    if not left.get("model_id") or not right.get("model_id") or not left.get("model_sha256") or not right.get("model_sha256"):
        reasons.append("Verified model identity and artifact hashes are required.")
        failed.append("model_provenance")
    if relationship not in {"identical", "partially_overlapping"}:
        reasons.append("A verified evaluated-record population relationship is unavailable.")
        failed.append("record_population")

    if comparison_mode == "descriptive":
        reasons.append("Descriptive-only mode does not permit cross-evaluation differences.")
        failed.append("comparison_purpose")
    elif comparison_mode == "strict_identical_population":
        if not same_model:
            reasons.append("Strict identical-population comparison requires the same verified model artifact.")
            failed.append("model_identity")
        if relationship != "identical":
            reasons.append("Strict comparison requires identical verified record identities.")
            failed.append("identical_population")
        if not same_features:
            reasons.append("Strict comparison requires identical ordered features and preprocessing.")
            failed.append("feature_preprocessing_protocol")
    elif comparison_mode == "verified_matched_record":
        if not matched.get("matched_record_count"):
            reasons.append("No verified records are shared by the selected evaluations.")
            failed.append("matched_records")
    elif comparison_mode == "model_versus_model":
        if not distinct_model:
            reasons.append("Model-versus-model comparison requires distinct verified model identities or artifact hashes.")
            failed.append("distinct_model_provenance")
        if relationship != "identical":
            reasons.append("Model-versus-model comparison requires identical verified evaluation populations.")
            failed.append("identical_population")
    elif comparison_mode == "retraining_impact":
        left_run = left_protocol.get("training_run_id")
        right_run = right_protocol.get("training_run_id")
        if not distinct_model:
            reasons.append("Retraining comparison requires distinct verified model artifacts.")
            failed.append("distinct_model_provenance")
        if not isinstance(left_run, str) or not left_run or not isinstance(right_run, str) or not right_run or left_run == right_run:
            reasons.append("Distinct verified training-run identities are required for retraining comparison.")
            failed.append("training_run_provenance")
        if relationship != "identical":
            reasons.append("Retraining comparison requires identical verified evaluation populations.")
            failed.append("identical_population")
    elif comparison_mode == "remediation_impact":
        left_source = left.get("source") if isinstance(left.get("source"), dict) else {}
        right_source = right.get("source") if isinstance(right.get("source"), dict) else {}
        kinds = {left_source.get("kind"), right_source.get("kind")}
        if not same_model:
            reasons.append("Remediation comparison requires the same verified model artifact.")
            failed.append("model_identity")
        if (
            left_source.get("kind") != "original_dataset"
            or right_source.get("kind") != "repair_artifact"
        ):
            reasons.append("Remediation comparison requires the baseline to use the original and the corrected evaluation to use a verified repaired artifact.")
            failed.append("repair_lineage")
        if left_source.get("sha256") == right_source.get("sha256"):
            reasons.append("Remediation comparison requires distinct original and repaired artifact hashes.")
            failed.append("distinct_artifact_lineage")
        if left.get("original_sha256") != right.get("original_sha256"):
            reasons.append("Evaluations do not share a verified original dataset lineage.")
            failed.append("original_dataset_lineage")
        if left.get("identity_scope") != "original_dataset" or right.get("identity_scope") != "original_dataset":
            reasons.append("Cross-artifact remediation comparison requires verified original-record identities.")
            failed.append("original_record_identity")
        if not left_source.get("operation_id") and not right_source.get("operation_id"):
            reasons.append("A verified repair operation reference is required.")
            failed.append("repair_operation")
    elif comparison_mode == "partition_impact":
        left_label = left_protocol.get("evaluation_label")
        right_label = right_protocol.get("evaluation_label")
        left_partition = left_protocol.get("partition_column")
        right_partition = right_protocol.get("partition_column")
        # Partition-specific evaluation populations are not interchangeable.
        # Until explicit membership/provenance supports a controlled estimand,
        # retain the independent measurements without comparative deltas.
        reasons.append(
            "Partition-specific metrics are descriptive until partition membership and comparison estimand are explicitly qualified."
        )
        failed.append("partition_membership_semantics")
        if not left_partition or left_partition != right_partition or left_label == right_label:
            failed.append("partition_identity")

    comparable = not reasons and not failed
    status_value = "COMPARABLE" if comparable else "DESCRIPTIVE_ONLY"
    if comparison_mode == "verified_matched_record" and not comparable:
        status_value = "MATCHED_COMPARISON_UNAVAILABLE"
    return {
        "status": status_value,
        "comparison_mode": comparison_mode,
        "reasons": reasons,
        "verified_conditions": sorted(set(verified)),
        "failed_conditions": sorted(set(failed)),
        "population_relationship": relationship,
        "permitted_calculations": (
            ["verified_matched_subset_metrics", "metric_deltas", "percentage_point_differences"]
            if comparable else ["show_each_evaluation_independently"]
        ),
        "prohibited_calculations": (
            [] if comparable else [
                "metric_deltas", "percentage_point_differences",
                "confusion_matrix_differences", "performance_ranking",
            ]
        ),
        "warnings": [
            "Observed differences are not causal or statistical-significance claims."
        ] if comparable else [],
        "causal_claim_supported": False,
    }


def get_evaluation(db: Session, evaluation_id: str, user_id: str) -> Optional[models.ModelEvaluation]:
    """
    Get an evaluation by ID with ownership validation.

    Args:
        db: Database session
        evaluation_id: ID of the evaluation
        user_id: User ID for ownership validation

    Returns:
        ModelEvaluation record or None if not found or not owned by user
    """
    evaluation = db.query(models.ModelEvaluation).filter(
        models.ModelEvaluation.id == evaluation_id
    ).first()
    if evaluation and evaluation.owner_user_id == user_id:
        return evaluation
    return None


def list_evaluations(
    db: Session,
    owner_id: str,
    model_artifact_id: Optional[str] = None,
    dataset_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 25
) -> List[models.ModelEvaluation]:
    """
    List evaluations for a user, optionally filtered.

    Args:
        db: Database session
        owner_id: User ID
        model_artifact_id: Optional filter by model artifact
        dataset_id: Optional filter by dataset
        skip: Number of records to skip (default 0)
        limit: Maximum number of records to return (default 25)

    Returns:
        List of ModelEvaluation records ordered by created_at desc
    """
    query = db.query(models.ModelEvaluation).filter(
        models.ModelEvaluation.owner_user_id == owner_id
    )

    if model_artifact_id:
        query = query.filter(models.ModelEvaluation.model_artifact_id == model_artifact_id)
    if dataset_id:
        query = query.filter(models.ModelEvaluation.dataset_id == dataset_id)

    return query.order_by(models.ModelEvaluation.created_at.desc()).offset(skip).limit(limit).all()


def _compute_metric_comparison(
    baseline_metrics: Dict[str, Any],
    corrected_metrics: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Compute comparison between two metric dictionaries.

    Args:
        baseline_metrics: Metrics from baseline evaluation
        corrected_metrics: Metrics from corrected evaluation

    Returns:
        Comparison dictionary with metric_deltas, percentage_changes, and significance
    """
    task = baseline_metrics.get("task_type")
    if task in {"classification", "binary_classification", "multiclass_classification"}:
        standard_metrics = [
            "accuracy", "balanced_accuracy", "roc_auc",
            "precision_macro", "recall_macro", "f1_macro",
            "precision_micro", "recall_micro", "f1_micro",
            "precision_weighted", "recall_weighted", "f1_weighted",
        ]
        # Generic aliases are meaningful only when the evidence explicitly
        # declares their averaging/class semantics identically on both sides.
        left_definitions = baseline_metrics.get("metric_definitions")
        right_definitions = corrected_metrics.get("metric_definitions")
        if isinstance(left_definitions, dict) and left_definitions == right_definitions:
            for alias in ("precision", "recall", "f1"):
                definition = left_definitions.get(alias)
                if (
                    isinstance(definition, dict)
                    and definition.get("average") in {"binary", "macro", "micro", "weighted"}
                ):
                    standard_metrics.append(alias)
    elif task == "regression":
        standard_metrics = ["mae", "mse", "rmse", "r2"]
    else:
        # Unknown task semantics do not authorize cross-task metric aliases.
        standard_metrics = []
    metric_deltas = {}
    percentage_changes = {}
    percentage_point_differences = {}
    lower_is_better = {"mae", "mse", "rmse"}
    percentage_metrics = {
        "accuracy", "balanced_accuracy", "precision", "recall", "f1", "roc_auc",
        "precision_macro", "recall_macro", "f1_macro",
        "precision_weighted", "recall_weighted", "f1_weighted",
    }

    for metric in standard_metrics:
        baseline_val = baseline_metrics.get(metric)
        corrected_val = corrected_metrics.get(metric)

        if baseline_val is not None and corrected_val is not None:
            try:
                baseline_f = float(baseline_val)
                corrected_f = float(corrected_val)
                if not math.isfinite(baseline_f) or not math.isfinite(corrected_f):
                    raise ValueError("non-finite metric")
                delta = corrected_f - baseline_f
                if not math.isfinite(delta):
                    raise ValueError("non-finite metric difference")
                metric_deltas[metric] = round(delta, 6)
                if metric in percentage_metrics:
                    percentage_point_differences[metric] = round(delta * 100, 4)
                if metric in percentage_metrics:
                    percentage_changes[metric] = None
                elif baseline_f != 0:
                    pct_change = (delta / baseline_f) * 100
                    percentage_changes[metric] = round(pct_change, 2)
                else:
                    percentage_changes[metric] = None
            except (ValueError, TypeError):
                metric_deltas[metric] = None
                percentage_changes[metric] = None
        else:
            metric_deltas[metric] = None
            percentage_changes[metric] = None

    # Handle confusion matrix comparison
    cm_comparison = {}
    baseline_cm = baseline_metrics.get("confusion_matrix")
    corrected_cm = corrected_metrics.get("confusion_matrix")
    if baseline_cm and corrected_cm:
        # Simple element-wise comparison if both are 2D arrays of same shape
        try:
            import numpy as np
            baseline_arr = np.array(baseline_cm)
            corrected_arr = np.array(corrected_cm)
            if baseline_arr.shape == corrected_arr.shape:
                cm_comparison["delta"] = (corrected_arr - baseline_arr).tolist()
                cm_comparison["baseline_shape"] = baseline_arr.shape
            else:
                cm_comparison["error"] = "Shape mismatch"
        except Exception:
            cm_comparison["error"] = "Could not compare confusion matrices"

    return {
        "metric_deltas": metric_deltas,
        "percentage_changes": percentage_changes,
        "confusion_matrix_comparison": cm_comparison if cm_comparison else None,
        "percentage_point_differences": percentage_point_differences,
        "metric_directions": {key: ("lower_is_better" if key in lower_is_better else "higher_is_better")
                              for key in metric_deltas if metric_deltas[key] is not None},
        "task_type": baseline_metrics.get("task_type"),
        "baseline_metrics": {k: v for k, v in baseline_metrics.items() if k in standard_metrics + ["confusion_matrix"]},
        "corrected_metrics": {k: v for k, v in corrected_metrics.items() if k in standard_metrics + ["confusion_matrix"]},
        "compared_at": datetime.now(timezone.utc).isoformat(),
    }


def _determine_conclusion(comparison_json: Dict[str, Any]) -> str:
    """
    Determine overall conclusion from metric comparison.

    Args:
        comparison_json: Output from _compute_metric_comparison

    Returns:
        'improved', 'degraded', 'no_change', or 'inconclusive'
    """
    metric_deltas = comparison_json.get("metric_deltas", {})
    directions = comparison_json.get("metric_directions", {})

    # Filter out None values
    valid_deltas = {k: v for k, v in metric_deltas.items() if v is not None}

    if not valid_deltas:
        return "inconclusive"

    # A descriptive direction is surfaced only when all available metrics agree.
    threshold = 0.01  # 1%
    oriented = {
        key: (value * (-1 if directions.get(key) == "lower_is_better" else 1))
        for key, value in valid_deltas.items()
    }
    improved_count = sum(1 for v in oriented.values() if v > threshold)
    degraded_count = sum(1 for v in oriented.values() if v < -threshold)
    negligible_count = sum(1 for v in valid_deltas.values() if -threshold <= v <= threshold)
    total_count = len(valid_deltas)

    if improved_count == total_count:
        return "improved"
    elif degraded_count == total_count:
        return "degraded"
    elif improved_count > 0 and degraded_count == 0 and negligible_count == 0:
        return "improved"
    elif degraded_count > 0 and improved_count == 0 and negligible_count == 0:
        return "degraded"
    elif negligible_count == total_count:
        # All changes are within 1%
        return "no_change"
    elif improved_count > 0 and degraded_count > 0:
        return "inconclusive"
    else:
        # Some improved, some negligible, none degraded
        if improved_count > 0:
            return "improved"
        # Some degraded, some negligible, none improved
        elif degraded_count > 0:
            return "degraded"
        else:
            return "inconclusive"
