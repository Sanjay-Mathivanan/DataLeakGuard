"""
Model Evaluation Service - Phase 6

Implements the evaluation ENGINE for model evaluation workflows.
Since NO ML framework/runtime exists in the project, this service:
1. Validates prerequisites (model artifact SHA-256, dataset integrity, target column)
2. Persists evaluation configuration as 'pending' records
3. Returns clear error when execute_evaluation is called without ML runtime
4. Supports comparison of two evaluations with actual metrics from external runs
"""
import hashlib
import json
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

    This records WHAT would be evaluated without executing anything.
    The actual evaluation must be run externally (with ML runtime) and
    results can be stored via execute_evaluation with external results.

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
    """
    Execute (or record results for) a model evaluation.

    Since NO ML runtime exists in this deployment, this function:
    - Always marks as 'failed' with clear error about missing ML runtime

    Args:
        db: Database session
        evaluation_id: ID of the evaluation to execute
        user_id: User ID for ownership validation

    Returns:
        Updated ModelEvaluation record
    """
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

    if evaluation.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Evaluation already completed"
        )

    # No ML runtime available - mark as failed with clear message
    error_msg = (
        "Model evaluation execution requires an ML runtime (ONNX Runtime, PyTorch, TensorFlow, or scikit-learn) "
        "which is not configured in this deployment. "
        "Evaluation configuration has been persisted. "
        "To execute: export the model artifact and dataset, run evaluation externally, "
        "then import results via the API."
    )
    evaluation.status = "failed"
    evaluation.completed_at = datetime.now(timezone.utc)
    evaluation.error_info = {
        "error": "ML_RUNTIME_NOT_CONFIGURED",
        "message": error_msg,
        "requires_external_execution": True,
    }

    # Record audit event
    record_user_event(
        db,
        user_id=user_id,
        event_type="evaluation_failed",
        outcome="failed",
        title="Model Evaluation Failed - No ML Runtime",
        message=error_msg,
        dataset_id=evaluation.dataset_id,
        operation_id=evaluation_id,
        details={"error": "ML_RUNTIME_NOT_CONFIGURED"},
        deduplication_key=f"eval_failed:{evaluation_id}",
    )

    db.commit()
    db.refresh(evaluation)
    return evaluation


def compare_evaluations(
    db: Session,
    baseline_id: str,
    corrected_id: str,
    user_id: str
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

    # Determine conclusion
    conclusion = _determine_conclusion(comparison_json)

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
    # Standard classification metrics to compare
    standard_metrics = ["accuracy", "f1", "precision", "recall", "roc_auc"]
    metric_deltas = {}
    percentage_changes = {}

    for metric in standard_metrics:
        baseline_val = baseline_metrics.get(metric)
        corrected_val = corrected_metrics.get(metric)

        if baseline_val is not None and corrected_val is not None:
            try:
                baseline_f = float(baseline_val)
                corrected_f = float(corrected_val)
                delta = corrected_f - baseline_f
                metric_deltas[metric] = round(delta, 6)
                if baseline_f != 0:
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

    # Filter out None values
    valid_deltas = {k: v for k, v in metric_deltas.items() if v is not None}

    if not valid_deltas:
        return "inconclusive"

    # Check if all metrics improved (positive delta for accuracy, f1, precision, recall, roc_auc)
    # All these metrics are "higher is better"
    # Use 1% threshold for "no_change" as specified
    threshold = 0.01  # 1%
    improved_count = sum(1 for v in valid_deltas.values() if v > threshold)
    degraded_count = sum(1 for v in valid_deltas.values() if v < -threshold)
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
        # Mixed results - check if primary metrics (accuracy, f1) improved
        primary_metrics = ["accuracy", "f1"]
        primary_improved = sum(1 for k, v in valid_deltas.items()
                               if k in primary_metrics and v > threshold)
        primary_degraded = sum(1 for k, v in valid_deltas.items()
                               if k in primary_metrics and v < -threshold)

        if primary_improved > primary_degraded:
            return "improved"
        elif primary_degraded > primary_improved:
            return "degraded"
        else:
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