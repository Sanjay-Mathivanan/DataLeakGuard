from __future__ import annotations

import html
import hashlib
import hmac
import json
import math
import csv
import io
import textwrap
import unicodedata
from pathlib import Path
from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy import case, func
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.db import leakage_models, models
from app.core.dataset_service import get_dataset_file_path, verify_dataset_integrity
from app.services.distribution_statistics import (
    population_stability_index,
    total_variation_distance,
)
from app.services.partition_distribution_service import partition_configuration_sha256
from app.services.profiling_service import read_tabular_frame
from app.utils.file_storage import PROCESSED_DIR, compute_file_sha256


def _frame(dataset: models.Dataset) -> pd.DataFrame:
    return read_tabular_frame(get_dataset_file_path(dataset))


def _missing_ratio(s: pd.Series) -> float:
    """Calculate missing value ratio, treating empty series as 100% missing."""
    if len(s) == 0:
        return float("nan")
    return float(s.isna().mean())


def _profiled_column_kind(dataset: models.Dataset, column: Any, series: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(series.dtype):
        return "categorical"
    profile = dataset.profile if isinstance(dataset.profile, dict) else {}
    profiles = profile.get("column_profiles")
    if isinstance(profiles, list):
        for item in profiles:
            if isinstance(item, dict) and item.get("name") == str(column):
                kind = item.get("kind")
                if kind in {"numeric", "categorical", "datetime"}:
                    return kind
    if pd.api.types.is_numeric_dtype(series.dtype):
        return "numeric"
    if pd.api.types.is_datetime64_any_dtype(series.dtype):
        return "datetime"
    return "categorical"


def _unavailable_distribution_metric(
    *,
    status: str,
    reason: str,
    reference_kind: str | None = None,
    comparison_kind: str | None = None,
    reference_count: int | None = None,
    comparison_count: int | None = None,
) -> dict[str, Any]:
    return {
        "kind": "unavailable",
        "status": status,
        "reason": reason,
        "reference_kind": reference_kind,
        "comparison_kind": comparison_kind,
        "reference_count": reference_count,
        "comparison_count": comparison_count,
        "psi": None,
        "distribution_delta": None,
        "missing_delta": None,
    }


def _compare_distribution_feature(
    reference_dataset: models.Dataset,
    comparison_dataset: models.Dataset,
    column: Any,
    reference_frame: pd.DataFrame,
    comparison_frame: pd.DataFrame,
) -> dict[str, Any]:
    reference_present = column in reference_frame.columns
    comparison_present = column in comparison_frame.columns
    reference_series = reference_frame[column] if reference_present else None
    comparison_series = comparison_frame[column] if comparison_present else None
    reference_kind = (
        _profiled_column_kind(reference_dataset, column, reference_series)
        if reference_series is not None else None
    )
    comparison_kind = (
        _profiled_column_kind(comparison_dataset, column, comparison_series)
        if comparison_series is not None else None
    )
    reference_count = len(reference_series) if reference_series is not None else 0
    comparison_count = len(comparison_series) if comparison_series is not None else 0

    if not reference_present or not comparison_present:
        absent_from = "reference" if not reference_present else "comparison"
        return _unavailable_distribution_metric(
            status="not_comparable",
            reason=f"Feature is absent from the {absent_from} dataset; no cross-population metric was calculated.",
            reference_kind=reference_kind,
            comparison_kind=comparison_kind,
            reference_count=reference_count,
            comparison_count=comparison_count,
        )
    if reference_kind != comparison_kind:
        return _unavailable_distribution_metric(
            status="incompatible_types",
            reason="Feature semantic types differ between datasets; no cross-type metric was calculated.",
            reference_kind=reference_kind,
            comparison_kind=comparison_kind,
            reference_count=reference_count,
            comparison_count=comparison_count,
        )
    if reference_kind == "datetime":
        return _unavailable_distribution_metric(
            status="unsupported",
            reason="Datetime distribution metrics are not implemented for cross-dataset comparisons.",
            reference_kind=reference_kind,
            comparison_kind=comparison_kind,
            reference_count=reference_count,
            comparison_count=comparison_count,
        )

    assert reference_series is not None and comparison_series is not None
    reference_missing = _missing_ratio(reference_series)
    comparison_missing = _missing_ratio(comparison_series)
    missing_delta = (
        reference_missing - comparison_missing
        if math.isfinite(reference_missing) and math.isfinite(comparison_missing)
        else None
    )
    common = {
        "status": "measured",
        "reference_count": reference_count,
        "comparison_count": comparison_count,
        "reference_non_missing_count": None,
        "comparison_non_missing_count": None,
        "reference_missing_rate": reference_missing if math.isfinite(reference_missing) else None,
        "comparison_missing_rate": comparison_missing if math.isfinite(comparison_missing) else None,
        "missing_delta": missing_delta,
        "reference_kind": reference_kind,
        "comparison_kind": comparison_kind,
    }

    if reference_kind == "numeric":
        left = pd.to_numeric(reference_series, errors="coerce").to_numpy(dtype=float)
        right = pd.to_numeric(comparison_series, errors="coerce").to_numpy(dtype=float)
        left = left[np.isfinite(left)]
        right = right[np.isfinite(right)]
        left_invalid_rate = (
            float((reference_count - len(left)) / reference_count)
            if reference_count else None
        )
        right_invalid_rate = (
            float((comparison_count - len(right)) / comparison_count)
            if comparison_count else None
        )
        common["reference_missing_rate"] = left_invalid_rate
        common["comparison_missing_rate"] = right_invalid_rate
        common["missing_delta"] = (
            left_invalid_rate - right_invalid_rate
            if left_invalid_rate is not None and right_invalid_rate is not None
            else None
        )
        common["reference_non_missing_count"] = int(len(left))
        common["comparison_non_missing_count"] = int(len(right))
        if len(left) == 0 or len(right) == 0:
            return {
                **common,
                "kind": "numeric",
                "status": "insufficient_data",
                "psi": None,
                "reason": "At least one finite numeric observation in each dataset is required for PSI.",
            }
        psi = population_stability_index(left, right, bins=5, smoothing=1e-6)
        if psi is None:
            return {
                **common,
                "kind": "numeric",
                "status": "insufficient_data",
                "psi": None,
                "reason": "PSI could not be computed as a finite non-negative value.",
            }
        return {
            **common,
            "kind": "numeric",
            "psi": psi,
            "method": "population stability index using five pooled empirical-quantile bins",
            "smoothing": "1e-6 added to each bin proportion followed by renormalization",
        }

    left_counts = reference_series.dropna().astype(str).value_counts()
    right_counts = comparison_series.dropna().astype(str).value_counts()
    common["reference_non_missing_count"] = int(left_counts.sum())
    common["comparison_non_missing_count"] = int(right_counts.sum())
    if left_counts.sum() == 0 or right_counts.sum() == 0:
        return {
            **common,
            "kind": "categorical",
            "status": "insufficient_data",
            "distribution_delta": None,
            "reason": "At least one non-missing category in each dataset is required for total variation distance.",
        }
    delta = total_variation_distance(
        left_counts.to_dict(),
        right_counts.to_dict(),
    )
    if delta is None:
        return {
            **common,
            "kind": "categorical",
            "status": "insufficient_data",
            "distribution_delta": None,
            "reason": "Total variation distance could not be computed from finite category counts.",
        }
    return {
        **common,
        "kind": "categorical",
        "distribution_delta": float(delta),
        "method": "total variation distance over the union of observed categories",
    }


def distribution_comparison_evidence(
    reference: models.Dataset,
    comparison: models.Dataset,
) -> dict[str, Any]:
    """Build comparable feature metrics and explicit population/schema evidence."""
    left, right = _frame(reference), _frame(comparison)
    if not left.columns.is_unique or not right.columns.is_unique:
        raise ValueError("Duplicate column names make feature alignment ambiguous.")
    left_names = [str(name) for name in left.columns]
    right_names = [str(name) for name in right.columns]
    if len(set(left_names)) != len(left_names) or len(set(right_names)) != len(right_names):
        raise ValueError("Column names are ambiguous after schema normalization.")
    columns = sorted(set(left.columns) | set(right.columns), key=lambda value: str(value))
    features = {
        str(column): _compare_distribution_feature(
            reference, comparison, column, left, right
        )
        for column in columns
    }
    return {
        "features": features,
        "reference_population_size": int(len(left)),
        "comparison_population_size": int(len(right)),
        "reference_schema": {
            str(column): _profiled_column_kind(reference, column, left[column])
            for column in left.columns
        },
        "comparison_schema": {
            str(column): _profiled_column_kind(comparison, column, right[column])
            for column in right.columns
        },
    }


def distribution_metrics(reference: models.Dataset, comparison: models.Dataset) -> dict[str, Any]:
    """Backward-compatible feature-metrics projection for existing callers."""
    return distribution_comparison_evidence(reference, comparison)["features"]


def impact_metrics(db: Session, dataset_id: str) -> dict[str, int]:
    finding_status = func.lower(leakage_models.LeakageFinding.status)
    severity = func.lower(leakage_models.LeakageFinding.severity)
    finding_row = db.query(
        func.count(leakage_models.LeakageFinding.id).label("total"),
        func.sum(case((finding_status == "open", 1), else_=0)).label("open_count"),
        func.sum(case((severity == "high", 1), else_=0)).label("high_count"),
    ).filter(leakage_models.LeakageFinding.dataset_id == dataset_id).one()
    operation_row = db.query(
        func.count(models.RepairRecord.id).label("total"),
        func.sum(
            case(
                (func.lower(models.RepairRecord.status) == "completed", 1),
                else_=0,
            )
        ).label("completed"),
        func.coalesce(func.sum(models.RepairRecord.affected_rows), 0).label("affected"),
    ).filter(models.RepairRecord.dataset_id == dataset_id).one()
    return {
        "findings_total": int(finding_row.total or 0),
        "findings_open": int(finding_row.open_count or 0),
        "findings_high_severity": int(finding_row.high_count or 0),
        "operations_total": int(operation_row.total or 0),
        "operations_completed": int(operation_row.completed or 0),
        "affected_rows": int(operation_row.affected or 0),
    }


def impact_analysis(
    db: Session,
    dataset_id: str,
    analysis_id: str | None = None,
    created_at: str | None = None,
    repair_operation_id: str | None = None,
) -> dict[str, Any]:
    """Build an evidence-qualified, dataset-scoped impact summary.

    Historical operation row totals are retained as recorded. Unique identity
    counts are reported only when every completed operation has verifiable
    source-hash/position evidence from the same source snapshot.
    """
    finding_types = db.query(
        leakage_models.LeakageFinding.finding_type,
        func.count(leakage_models.LeakageFinding.id),
    ).filter(
        leakage_models.LeakageFinding.dataset_id == dataset_id
    ).group_by(leakage_models.LeakageFinding.finding_type).all()
    severity_rows = db.query(
        leakage_models.LeakageFinding.severity,
        func.count(leakage_models.LeakageFinding.id),
    ).filter(
        leakage_models.LeakageFinding.dataset_id == dataset_id
    ).group_by(leakage_models.LeakageFinding.severity).all()
    status_counts = dict(db.query(
        func.lower(leakage_models.LeakageFinding.status),
        func.count(leakage_models.LeakageFinding.id),
    ).filter(
        leakage_models.LeakageFinding.dataset_id == dataset_id
    ).group_by(func.lower(leakage_models.LeakageFinding.status)).all())
    operations_query = db.query(models.RepairRecord).filter(
        models.RepairRecord.dataset_id == dataset_id
    )
    operation_total = operations_query.count()
    completed_total = operations_query.filter(
        func.lower(models.RepairRecord.status) == "completed"
    ).count()
    operations = operations_query.filter(
        func.lower(models.RepairRecord.status) == "completed"
    ).order_by(models.RepairRecord.id.asc()).limit(500).all()

    by_type = {str(key or "unknown").lower(): int(value) for key, value in finding_types}
    by_severity = {str(key or "unknown").lower(): int(value) for key, value in severity_rows}

    identities: set[tuple[str, int]] = set()
    source_hashes: set[str] = set()
    unavailable_identity_operations = 0
    for operation in operations:
        metadata = operation.operation_metadata
        if not isinstance(metadata, dict):
            unavailable_identity_operations += 1
            continue
        positions = metadata.get("affected_source_row_positions")
        source_hash = operation.input_file_sha256
        recorded_digest = metadata.get("affected_source_row_positions_sha256")
        verification = metadata.get("verification")
        verified = (
            isinstance(verification, dict)
            and verification.get("all_checks_passed") is True
            and metadata.get("execution_status") == "fully_remediated_for_selected_rules"
        )
        if (
            metadata.get("row_identity_scheme") != "source_sha256_plus_zero_based_position_v1"
            or not isinstance(source_hash, str)
            or not source_hash
            or not isinstance(positions, list)
            or len(positions) > 100_000
            or any(type(position) is not int or position < 0 for position in positions)
            or len(set(positions)) != len(positions)
            or not verified
        ):
            unavailable_identity_operations += 1
            continue
        digest = hashlib.sha256(
            json.dumps(positions, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        if not recorded_digest or not hmac.compare_digest(digest, str(recorded_digest)):
            unavailable_identity_operations += 1
            continue
        source_hashes.add(source_hash)
        identities.update((source_hash, position) for position in positions)

    uninspected_operations = max(0, completed_total - len(operations))
    unavailable_identity_operations += uninspected_operations
    identity_complete = (
        completed_total <= 500
        and unavailable_identity_operations == 0
        and len(source_hashes) <= 1
    )
    unique_affected_rows = len(identities) if identity_complete else None
    row_identity_reason = None
    if not identity_complete:
        row_identity_reason = (
            "Completed operations lack verified row identity evidence or span multiple source snapshots "
            "without a validated cross-artifact identity map."
        )

    def unavailable(reason: str) -> dict[str, Any]:
        return {"value": None, "status": "unavailable", "reason": reason}

    max_inspection_bytes = 32 * 1024 * 1024
    row_impact: dict[str, Any] = {
        "original_count": unavailable("No selected original artifact inspection was performed."),
        "selected_source_count": unavailable("No repair source artifact was selected for this summary."),
        "retained_count": unavailable("No selected output artifact was independently inspected."),
        "removed_count": unavailable("Historical operation counts do not establish distinct removals."),
        "quarantined_count": unavailable("Quarantine identities are not included in this summary contract."),
        "retention_rate": unavailable("Verified source and retained row counts are unavailable."),
        "net_row_count_change": unavailable("No verified original/repaired artifact pair was selected."),
        "verified_retained_count": unavailable("No validated persistent record-identity mapping is available."),
        "identity_evidence": unavailable("No selected operation identity evidence is available."),
        "removal_rate": unavailable("Exact removed-record identities are unavailable."),
        "quarantine_rate": unavailable("Exact quarantined-record identities are unavailable."),
        "identity_coverage": unavailable("No complete selected-lineage record-identity mapping is available."),
        "unique_affected_entities": unavailable("Verified entity identity evidence is unavailable."),
    }
    artifact_quality: dict[str, Any] = {
        "status": "not_assessed",
        "reason": "A verified original/repaired artifact pair was not selected.",
    }
    lineage_result: dict[str, Any] = {
        "status": "not_resolved",
        "operation_ids": [],
        "reason": "A selected repair branch is required to resolve an exact lineage.",
    }
    selected_artifact: dict[str, Any] = {
        "operation_id": repair_operation_id,
        "status": "not_selected" if repair_operation_id is None else "unavailable",
        "reason": "No repair operation was selected for this summary."
        if repair_operation_id is None else "Selected artifact verification did not complete.",
    }
    original_artifact: dict[str, Any] = {
        "status": "unavailable",
        "reason": "The original artifact was not inspected.",
    }
    selected_lineage_operation_sum: int | None = None
    partition_impact: dict[str, Any] = {
        "status": "not_assessed",
        "reason": "No selected original/repaired partition artifact pair was inspected.",
    }

    if repair_operation_id is not None:
        dataset = db.query(models.Dataset).filter_by(id=dataset_id).first()
        selected = db.query(models.RepairRecord).filter_by(
            id=repair_operation_id, dataset_id=dataset_id, status="completed"
        ).first()
        if dataset is None or selected is None:
            raise HTTPException(status_code=404, detail="Verified repair artifact not found")
        if not selected.output_filename or not selected.output_file_sha256:
            raise HTTPException(status_code=409, detail="Selected repair artifact lineage is incomplete")

        # Resolve only an explicit, hash-bound parent chain. Never infer a
        # parent from a matching row count or substitute the original artifact.
        chain: list[models.RepairRecord] = []
        seen: set[str] = set()
        current = selected
        while True:
            if current.id in seen or len(chain) >= 100:
                raise HTTPException(status_code=409, detail="Repair lineage is cyclic or exceeds the supported bound")
            seen.add(current.id)
            chain.append(current)
            metadata = current.operation_metadata
            lineage = metadata.get("artifact_lineage") if isinstance(metadata, dict) else None
            verification = metadata.get("verification") if isinstance(metadata, dict) else None
            if (
                not isinstance(lineage, dict)
                or not (
                    isinstance(verification, dict)
                    and verification.get("all_checks_passed") is True
                    or isinstance(lineage.get("verification"), dict)
                    and lineage["verification"].get("all_checks_passed") is True
                )
            ):
                raise HTTPException(status_code=409, detail="Selected repair lineage is unavailable")
            if (
                lineage.get("output_sha256") != current.output_file_sha256
                or lineage.get("parent_sha256") != current.input_file_sha256
            ):
                raise HTTPException(status_code=409, detail="Repair lineage hash binding is invalid")
            parent_id = lineage.get("parent_operation_id")
            if parent_id is None:
                if current.input_file_sha256 != dataset.file_sha256:
                    raise HTTPException(status_code=409, detail="Repair lineage does not terminate at the registered original")
                break
            parent = db.query(models.RepairRecord).filter_by(
                id=parent_id, dataset_id=dataset_id, status="completed"
            ).first()
            if parent is None or parent.output_file_sha256 != current.input_file_sha256:
                raise HTTPException(status_code=409, detail="Repair lineage parent is missing or inconsistent")
            current = parent

        original_path = Path(get_dataset_file_path(dataset))
        if not verify_dataset_integrity(dataset):
            raise HTTPException(status_code=409, detail="Registered original artifact integrity verification failed")
        root = PROCESSED_DIR.resolve()
        artifact_paths: dict[str, Any] = {}
        for item in chain:
            if not item.output_filename or Path(item.output_filename).name != item.output_filename:
                raise HTTPException(status_code=409, detail="Repair artifact identity is invalid")
            item_path = (root / item.output_filename).resolve()
            try:
                item_path.relative_to(root)
            except ValueError:
                raise HTTPException(status_code=409, detail="Repair artifact path is invalid") from None
            if not item_path.is_file() or not hmac.compare_digest(
                compute_file_sha256(item_path), str(item.output_file_sha256 or "")
            ):
                raise HTTPException(status_code=409, detail="Repair artifact is missing or corrupted")
            if item_path.stat().st_size > max_inspection_bytes:
                raise HTTPException(status_code=413, detail="Repair artifact exceeds the bounded impact-inspection size")
            artifact_paths[item.id] = item_path
        output_path = artifact_paths[selected.id]

        def read_tabular(path: Any) -> pd.DataFrame:
            if path.stat().st_size > max_inspection_bytes:
                raise HTTPException(status_code=413, detail="Artifact exceeds the bounded impact-inspection size")
            suffix = path.suffix.lower()
            if suffix == ".csv":
                frame = pd.read_csv(path, nrows=500_001)
                if len(frame) > 500_000:
                    raise HTTPException(status_code=413, detail="Repair artifact exceeds the bounded impact-inspection row limit")
                return frame
            if suffix == ".xlsx":
                frame = pd.read_excel(path, nrows=500_001)
                if len(frame) > 500_000:
                    raise HTTPException(status_code=413, detail="Repair artifact exceeds the bounded impact-inspection row limit")
                return frame
            raise HTTPException(status_code=409, detail="Impact inspection supports verified CSV/XLSX artifacts only")

        before_frame = read_tabular(original_path)
        after_frame = read_tabular(output_path)
        parent_id = (
            selected.operation_metadata.get("artifact_lineage", {}).get("parent_operation_id")
            if isinstance(selected.operation_metadata, dict) else None
        )
        source_frame = read_tabular(artifact_paths[parent_id]) if parent_id else before_frame
        before_rows, after_rows = len(before_frame), len(after_frame)
        row_impact.update({
            "original_count": {"value": before_rows, "status": "measured", "evidence_source": "verified_original_artifact"},
            "selected_source_count": {
                "value": len(source_frame),
                "status": "measured",
                "evidence_source": "verified_selected_lineage_source",
            },
            "retained_count": {"value": after_rows, "status": "measured", "evidence_source": "verified_selected_repair_artifact"},
            "net_row_count_change": {"value": after_rows - before_rows, "status": "measured"},
            "retention_rate": {
                "value": (after_rows / before_rows) if before_rows else None,
                "status": "measured" if before_rows else "unavailable",
                "reason": None if before_rows else "Retention rate is undefined for an empty original dataset.",
            },
        })
        artifact_quality = {
            "status": "measured",
            "evidence_source": "verified_original_and_selected_artifacts",
            "columns_before": len(before_frame.columns),
            "columns_after": len(after_frame.columns),
            "missing_values_before": int(before_frame.isna().sum().sum()),
            "missing_values_after": int(after_frame.isna().sum().sum()),
            "missing_value_rate_before": (
                float(before_frame.isna().to_numpy().mean()) if before_frame.size else None
            ),
            "missing_value_rate_after": (
                float(after_frame.isna().to_numpy().mean()) if after_frame.size else None
            ),
            "duplicate_rows_before": int(before_frame.duplicated().sum()),
            "duplicate_rows_after": int(after_frame.duplicated().sum()),
            "interpretation": "Descriptive artifact changes; not a causal or universal quality score.",
        }
        profile = dataset.profile if isinstance(dataset.profile, dict) else {}
        analysis_columns = profile.get("analysis_columns")
        analysis_columns = analysis_columns if isinstance(analysis_columns, dict) else {}
        partition_column = analysis_columns.get("split_column")
        target_column = analysis_columns.get("target_column")
        if isinstance(partition_column, str) and partition_column in before_frame.columns and partition_column in after_frame.columns:
            def partition_label(value: Any) -> str | None:
                if pd.isna(value):
                    return None
                normalized = str(value).strip().lower()
                return normalized or None

            def summarize_partitions(frame: pd.DataFrame) -> dict[str, Any]:
                labels = frame[partition_column].map(partition_label)
                present = labels.dropna()
                counts = present.value_counts().sort_index()
                class_distribution: dict[str, dict[str, int]] = {}
                if isinstance(target_column, str) and target_column in frame.columns:
                    for label in sorted(present.unique()):
                        values = frame.loc[labels == label, target_column]
                        class_distribution[label] = {
                            str(key): int(value)
                            for key, value in values.dropna().astype(str).value_counts().sort_index().items()
                        }
                return {
                    "record_count": int(len(frame)),
                    "missing_partition_labels": int(labels.isna().sum()),
                    "partition_counts": {str(key): int(value) for key, value in counts.items()},
                    "partition_proportions": {
                        str(key): float(value / len(frame)) if len(frame) else None
                        for key, value in counts.items()
                    },
                    "class_distribution": (
                        class_distribution
                        if isinstance(target_column, str) and target_column in frame.columns
                        else {}
                    ),
                }

            partition_impact = {
                "status": "measured",
                "evidence_source": "verified_original_and_selected_artifacts",
                "partition_column": partition_column,
                "before": summarize_partitions(before_frame),
                "after": summarize_partitions(after_frame),
                "record_transitions": unavailable(
                    "Record-level partition transitions require complete identity evidence and are not inferred from aggregate counts."
                ),
                "integrity_assessment": {
                    "status": "not_assessed",
                    "reason": "Partition composition is descriptive; integrity requires applicable detector evidence.",
                },
            }
        original_artifact = {"status": "verified", "sha256": dataset.file_sha256}
        selected_artifact = {
            "operation_id": selected.id,
            "status": "verified",
            "sha256": selected.output_file_sha256,
        }
        lineage_result = {
            "status": "verified",
            "operation_ids": [item.id for item in reversed(chain)],
            "depth": len(chain),
        }

        # New consolidated repairs persist a private, hash-bound mapping. Walk
        # only this selected branch and validate each transformation against
        # its parent identity population; historical operations without this
        # evidence retain artifact row counts but do not get guessed IDs.
        identity_issue = None
        original_hash = str(dataset.file_sha256)
        current_records = [
            {
                "identity": hashlib.sha256(json.dumps(
                    {"source_sha256": original_hash, "source_row_position": ordinal},
                    sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                ).encode("utf-8")).hexdigest(),
                "original_ordinal": ordinal,
            }
            for ordinal in range(before_rows)
        ]
        affected_ids: set[str] = set()
        removed_ids: set[str] = set()
        quarantined_ids: set[str] = set()
        affected_entity_ids: set[str] = set()
        entity_columns: list[str] | None = None
        entity_identity_complete = True
        inspected_identity_rows = 0
        for operation in reversed(chain):
            metadata = operation.operation_metadata if isinstance(operation.operation_metadata, dict) else {}
            reference = metadata.get("record_identity_evidence")
            if not isinstance(reference, dict) or reference.get("status") != "verified":
                identity_issue = (
                    reference.get("reason", "historical_identity_mapping_unavailable")
                    if isinstance(reference, dict)
                    else "historical_identity_mapping_unavailable"
                )
                break
            filename = reference.get("filename")
            if not isinstance(filename, str) or Path(filename).name != filename:
                raise HTTPException(status_code=409, detail="Repair identity evidence reference is invalid")
            evidence_path = (root / filename).resolve()
            try:
                evidence_path.relative_to(root)
            except ValueError:
                raise HTTPException(status_code=409, detail="Repair identity evidence path is invalid") from None
            if not evidence_path.is_file() or evidence_path.stat().st_size > 64 * 1024 * 1024:
                raise HTTPException(status_code=409, detail="Repair identity evidence is missing or oversized")
            if not hmac.compare_digest(
                compute_file_sha256(evidence_path), str(reference.get("artifact_sha256", ""))
            ):
                raise HTTPException(status_code=409, detail="Repair identity evidence integrity check failed")
            try:
                envelope = json.loads(evidence_path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError):
                raise HTTPException(status_code=409, detail="Repair identity evidence is unreadable") from None
            if not isinstance(envelope, dict):
                raise HTTPException(status_code=409, detail="Repair identity evidence is malformed")
            envelope_digest = envelope.pop("evidence_sha256", None)
            canonical = json.dumps(envelope, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            if (
                envelope_digest != hashlib.sha256(canonical.encode("utf-8")).hexdigest()
                or envelope_digest != reference.get("evidence_sha256")
                or envelope.get("schema_version") != "1.0"
                or envelope.get("dataset_id") != dataset.id
                or envelope.get("operation_id") != operation.id
                or envelope.get("parent_operation_id") != (
                    operation.operation_metadata.get("artifact_lineage", {}).get("parent_operation_id")
                    if isinstance(operation.operation_metadata, dict) else None
                )
                or envelope.get("parent_sha256") != operation.input_file_sha256
                or envelope.get("output_sha256") != operation.output_file_sha256
                or envelope.get("original_sha256") != original_hash
                or envelope.get("source_row_count") != len(current_records)
            ):
                raise HTTPException(status_code=409, detail="Repair identity evidence binding or digest is invalid")
            retained_records = envelope.get("retained_records")
            if not isinstance(retained_records, list) or len(retained_records) != envelope.get("row_count"):
                raise HTTPException(status_code=409, detail="Repair identity mapping cardinality is invalid")
            inspected_identity_rows += len(current_records) + len(retained_records)
            if inspected_identity_rows > 1_000_000:
                identity_issue = "selected_lineage_exceeds_identity_inspection_bound"
                break
            source_id_set = {item["identity"] for item in current_records}
            retained_id_list = [item.get("identity") for item in retained_records if isinstance(item, dict)]
            if (
                len(retained_id_list) != len(retained_records)
                or len(set(retained_id_list)) != len(retained_id_list)
                or not set(retained_id_list).issubset(source_id_set)
                or any(
                    type(item.get("original_ordinal")) is not int
                    or item.get("original_ordinal") < 0
                    or item.get("original_ordinal") >= before_rows
                    or item.get("identity") != hashlib.sha256(json.dumps(
                        {"source_sha256": original_hash, "source_row_position": item.get("original_ordinal")},
                        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                    ).encode("utf-8")).hexdigest()
                    for item in retained_records
                )
            ):
                raise HTTPException(status_code=409, detail="Repair identity mapping contains invalid or duplicate identities")
            actual_operation_frame = read_tabular(artifact_paths[operation.id])
            if len(actual_operation_frame) != len(retained_records):
                raise HTTPException(status_code=409, detail="Repair identity mapping does not match its output artifact")
            operation_removed = envelope.get("removed_record_ids")
            operation_affected = envelope.get("affected_record_ids")
            operation_quarantined = envelope.get("quarantined_record_ids")
            if (
                not all(isinstance(value, list) for value in (operation_removed, operation_affected, operation_quarantined))
                or any(
                    any(not isinstance(identity, str) for identity in values)
                    or len(set(values)) != len(values)
                    for values in (operation_removed, operation_affected, operation_quarantined)
                )
            ):
                raise HTTPException(status_code=409, detail="Repair disposition identities are malformed")
            actual_removed = source_id_set - set(retained_id_list)
            if (
                len(set(operation_removed)) != len(operation_removed)
                or set(operation_removed) != actual_removed
                or not set(operation_affected).issubset(source_id_set)
                or not set(operation_quarantined).issubset(set(operation_removed))
            ):
                raise HTTPException(status_code=409, detail="Repair disposition evidence is inconsistent with retained records")
            affected_ids.update(operation_affected)
            removed_ids.update(operation_removed)
            quarantined_ids.update(operation_quarantined)
            raw_entity_columns = envelope.get("entity_columns")
            raw_entity_ids = envelope.get("affected_entity_ids")
            if not operation_affected:
                pass
            elif (
                not isinstance(raw_entity_columns, list)
                or not isinstance(raw_entity_ids, list)
                or not envelope.get("entity_identity_complete")
                or any(not isinstance(value, str) for value in raw_entity_columns + raw_entity_ids)
            ):
                entity_identity_complete = False
            else:
                normalized_columns = list(raw_entity_columns)
                if entity_columns is None:
                    entity_columns = normalized_columns
                elif entity_columns != normalized_columns:
                    entity_identity_complete = False
                affected_entity_ids.update(raw_entity_ids)
            current_records = retained_records
        if identity_issue is None:
            if len(current_records) != after_rows or len({item["identity"] for item in current_records}) != after_rows:
                raise HTTPException(status_code=409, detail="Selected artifact identity population is inconsistent")
            row_impact.update({
                "identity_evidence": {
                    "status": "verified",
                    "schema_version": "1.0",
                    "operations_verified": len(chain),
                    "identity_coverage_scope": "retained rows in selected final artifact",
                },
                "verified_retained_count": {
                    "value": len(current_records), "status": "measured",
                    "evidence_source": "validated_private_record_identity_lineage",
                },
                "unique_affected": {
                    "value": len(affected_ids), "status": "measured",
                    "identity_scheme": "original_sha256_plus_original_ordinal_v1",
                    "lineage_operation_count": len(chain),
                },
                "removed_count": {
                    "value": len(removed_ids), "status": "measured",
                    "evidence_source": "validated_private_record_identity_lineage",
                },
                "quarantined_count": {
                    "value": len(quarantined_ids), "status": "measured",
                    "evidence_source": "validated_private_record_identity_lineage",
                },
                "identity_coverage": {
                    "value": 1.0 if after_rows else 1.0,
                    "status": "measured",
                    "covered_retained_records": len(current_records),
                    "retained_artifact_records": after_rows,
                },
                "removal_rate": {
                    "value": len(removed_ids) / before_rows if before_rows else None,
                    "status": "measured" if before_rows else "unavailable",
                    "reason": None if before_rows else "Removal rate is undefined for an empty original dataset.",
                },
                "quarantine_rate": {
                    "value": len(quarantined_ids) / before_rows if before_rows else None,
                    "status": "measured" if before_rows else "unavailable",
                    "reason": None if before_rows else "Quarantine rate is undefined for an empty original dataset.",
                },
                "removed_quarantined_overlap": {
                    "count": len(removed_ids & quarantined_ids),
                    "categories_overlap": True,
                },
            })
            identity_complete = True
            unique_affected_rows = len(affected_ids)
            if partition_impact.get("status") == "measured":
                split_column = partition_impact.get("partition_column")
                if isinstance(split_column, str) and split_column in before_frame.columns and split_column in after_frame.columns:
                    transitions: dict[str, int] = {}
                    reassigned = 0
                    original_partition_identity: dict[str, str] = {}
                    partition_dispositions: dict[str, dict[str, int]] = {}

                    def normalized_partition(value: Any) -> str:
                        if pd.isna(value):
                            return "<missing>"
                        return str(value).strip().lower() or "<missing>"

                    for ordinal in range(before_rows):
                        identity = hashlib.sha256(json.dumps(
                            {
                                "source_sha256": original_hash,
                                "source_row_position": ordinal,
                            },
                            sort_keys=True,
                            separators=(",", ":"),
                            ensure_ascii=False,
                        ).encode("utf-8")).hexdigest()
                        label = normalized_partition(before_frame.iloc[ordinal][split_column])
                        original_partition_identity[identity] = label
                        bucket = partition_dispositions.setdefault(label, {
                            "original_records": 0,
                            "retained_records": 0,
                            "reassigned_records": 0,
                            "removed_records": 0,
                            "quarantined_records": 0,
                        })
                        bucket["original_records"] += 1

                    retained_ids = {item["identity"] for item in current_records}
                    if not (removed_ids | retained_ids).issubset(original_partition_identity):
                        raise HTTPException(
                            status_code=409,
                            detail="Partition disposition identities are inconsistent with the verified original.",
                        )
                    for identity in removed_ids:
                        partition_dispositions[original_partition_identity[identity]][
                            "removed_records"
                        ] += 1
                    for identity in quarantined_ids:
                        partition_dispositions[original_partition_identity[identity]][
                            "quarantined_records"
                        ] += 1

                    for output_position, item in enumerate(current_records):
                        ordinal = item.get("original_ordinal")
                        if type(ordinal) is not int or ordinal >= len(before_frame) or output_position >= len(after_frame):
                            raise HTTPException(status_code=409, detail="Partition identity mapping is inconsistent with verified artifacts")
                        old_value = before_frame.iloc[ordinal][split_column]
                        new_value = after_frame.iloc[output_position][split_column]
                        old_label = normalized_partition(old_value)
                        new_label = normalized_partition(new_value)
                        partition_dispositions[old_label]["retained_records"] += 1
                        if old_label != new_label:
                            reassigned += 1
                            partition_dispositions[old_label]["reassigned_records"] += 1
                            key = f"{old_label}->{new_label}"
                            transitions[key] = transitions.get(key, 0) + 1
                    partition_impact["record_transitions"] = {
                        "status": "measured",
                        "retained_in_original_partition": len(current_records) - reassigned,
                        "reassigned_records": reassigned,
                        "transition_counts": transitions,
                        "evidence_source": "validated_private_record_identity_lineage",
                        "dispositions_by_original_partition": dict(sorted(
                            partition_dispositions.items()
                        )),
                        "quarantine_is_subset_of_removed": True,
                    }
            row_impact["unique_affected_entities"] = (
                {
                    "value": len(affected_entity_ids), "status": "measured",
                    "identity_columns": entity_columns,
                    "evidence_source": "hashed_configured_entity_identity",
                }
                if entity_identity_complete and entity_columns
                else unavailable("A consistent, complete configured entity identity was not available for every selected lineage operation.")
            )
        else:
            row_impact["identity_evidence"] = unavailable(identity_issue)
            row_impact["identity_coverage"] = unavailable(identity_issue)
            row_impact["verified_retained_count"] = unavailable(identity_issue)
            row_impact["removed_count"] = unavailable(identity_issue)
            row_impact["quarantined_count"] = unavailable(identity_issue)
            row_impact["unique_affected_entities"] = unavailable(identity_issue)
            row_identity_reason = identity_issue
            identity_complete = False
            unique_affected_rows = None
            row_impact["unique_affected"] = {
                "value": None, "status": "unavailable",
                "identity_scheme": "original_sha256_plus_original_ordinal_v1",
                "reason": identity_issue,
            }
            row_impact["removal_rate"] = unavailable(identity_issue)
            row_impact["quarantine_rate"] = unavailable(identity_issue)
        selected_lineage_operation_sum = sum(int(item.affected_rows or 0) for item in chain)

    metrics = impact_metrics(db, dataset_id)
    recorded_resolved = sum(int(status_counts.get(key, 0)) for key in ("resolved", "fixed"))
    residual_open = int(status_counts.get("open", 0))
    leakage_verification: dict[str, Any] = {
        "status": "not_performed",
        "reason": "No explicit artifact-aware verification is available for this exact artifact lineage and detector configuration.",
    }
    if repair_operation_id is not None and selected_artifact.get("status") == "verified":
        profile = dataset.profile if isinstance(dataset.profile, dict) else {}
        detector_configuration = profile.get("analysis_columns")
        expected_configuration_digest = None
        if (
            isinstance(detector_configuration, dict)
            and detector_configuration.get("configuration_confirmed") is True
        ):
            try:
                expected_configuration_digest = hashlib.sha256(json.dumps(
                    detector_configuration,
                    sort_keys=True,
                    separators=(",", ":"),
                    ensure_ascii=False,
                    allow_nan=False,
                ).encode("utf-8")).hexdigest()
            except (TypeError, ValueError, RecursionError):
                expected_configuration_digest = None
        expected_lineage_ids = lineage_result.get("operation_ids")
        expected_lineage_ids = expected_lineage_ids if isinstance(expected_lineage_ids, list) else []
        verification_rows = db.query(models.ImpactMetric).filter(
            models.ImpactMetric.dataset_id == dataset_id,
            models.ImpactMetric.owner_user_id == dataset.owner_user_id,
        ).order_by(models.ImpactMetric.created_at.desc()).limit(100).all()
        for verification_row in verification_rows:
            stored_metrics = verification_row.metrics_json
            evidence = (
                stored_metrics.get("analysis_verification")
                if isinstance(stored_metrics, dict)
                else None
            )
            completed_at = evidence.get("completed_at") if isinstance(evidence, dict) else None
            timestamp_valid = False
            if isinstance(completed_at, str):
                try:
                    parsed_completed_at = datetime.fromisoformat(
                        completed_at.replace("Z", "+00:00")
                    )
                    timestamp_valid = parsed_completed_at.tzinfo is not None
                except ValueError:
                    timestamp_valid = False
            if (
                isinstance(evidence, dict)
                and evidence.get("kind") == "artifact_leakage_verification"
                and evidence.get("execution_status") == "completed"
                and evidence.get("dataset_id") == dataset_id
                and evidence.get("repair_operation_id") == repair_operation_id
                and isinstance(evidence.get("repaired_sha256"), str)
                and isinstance(selected_artifact.get("sha256"), str)
                and hmac.compare_digest(evidence["repaired_sha256"], selected_artifact["sha256"])
                and isinstance(evidence.get("original_sha256"), str)
                and isinstance(original_artifact.get("sha256"), str)
                and hmac.compare_digest(evidence["original_sha256"], original_artifact["sha256"])
                and evidence.get("lineage_operation_ids") == expected_lineage_ids
                and expected_configuration_digest is not None
                and isinstance(evidence.get("configuration_sha256"), str)
                and hmac.compare_digest(evidence["configuration_sha256"], expected_configuration_digest)
                and timestamp_valid
            ):
                leakage_verification = {
                    **evidence,
                    "verification_id": verification_row.id,
                    "persisted_at": (
                        verification_row.created_at.isoformat()
                        if verification_row.created_at else None
                    ),
                }
                break
    verification_snapshot_id = (
        leakage_verification.get("verification_id")
        if isinstance(leakage_verification, dict)
        and isinstance(leakage_verification.get("verification_id"), str)
        else None
    )
    verification_snapshot_time = (
        leakage_verification.get("persisted_at")
        if isinstance(leakage_verification, dict)
        and isinstance(leakage_verification.get("persisted_at"), str)
        else None
    )
    return {
        "schema_version": "1.0",
        "analysis_id": verification_snapshot_id or analysis_id,
        "created_at": verification_snapshot_time or created_at,
        "scope": {"type": "dataset", "dataset_id": dataset_id},
        "original_artifact": original_artifact,
        "selected_repaired_artifact": selected_artifact,
        "repair_lineage": lineage_result,
        "evidence_source": "owned persisted findings, repair records, and verified operation metadata",
        "findings": {
            "persisted_total": metrics["findings_total"],
            "open": residual_open,
            "recorded_resolved": recorded_resolved,
            "verified_resolved": (
                {
                    **leakage_verification["verified_resolved_findings"],
                    "evidence_source": "scope_qualified_artifact_leakage_verification",
                }
                if isinstance(leakage_verification, dict)
                and leakage_verification.get("execution_status") == "completed"
                and isinstance(leakage_verification.get("verified_resolved_findings"), dict)
                else unavailable(
                    "No successful artifact-aware verification is recorded for this exact dataset, artifact lineage, and detector configuration."
                )
            ),
            "newly_introduced": (
                {
                    **leakage_verification["newly_introduced_findings"],
                    "evidence_source": "scope_qualified_artifact_leakage_verification",
                }
                if isinstance(leakage_verification, dict)
                and leakage_verification.get("execution_status") == "completed"
                and isinstance(leakage_verification.get("newly_introduced_findings"), dict)
                else unavailable(
                    "No comparable pre/post finding identity verification is recorded for this exact scope."
                )
            ),
            "high_severity": metrics["findings_high_severity"],
            "by_detector_type": by_type,
            "by_severity": by_severity,
            "verified_residual_count": (
                {
                    **leakage_verification["residual_matched_findings"],
                    "evidence_source": "scope_qualified_detector_finding_identity_match",
                }
                if isinstance(leakage_verification, dict)
                and leakage_verification.get("execution_status") == "completed"
                and isinstance(leakage_verification.get("residual_matched_findings"), dict)
                else unavailable("No successful artifact-aware verification is recorded for this selected operation.")
            ),
            "residual_scan_findings": (
                {
                    "value": leakage_verification["residual_findings"],
                    "status": "measured",
                    "evidence_source": "selected_repaired_artifact_detector_scan",
                }
                if isinstance(leakage_verification, dict)
                and leakage_verification.get("execution_status") == "completed"
                and type(leakage_verification.get("residual_findings")) is int
                else unavailable("No successful artifact-aware verification is recorded for this selected operation.")
            ),
        },
        "leakage_verification": leakage_verification,
        "operations": {
            "total": operation_total,
            "completed": completed_total,
            "affected_rows_operation_sum": metrics["affected_rows"],
            "selected_lineage_affected_rows_operation_sum": selected_lineage_operation_sum,
        },
        "rows": {
            "unique_affected": {
                "value": unique_affected_rows,
                "status": "measured" if identity_complete else "unavailable",
                "identity_scheme": "source_sha256_plus_zero_based_position_v1",
                "covered_source_snapshots": len(source_hashes),
                "unavailable_operation_count": unavailable_identity_operations,
                "reason": row_identity_reason,
            },
            **row_impact,
        },
        "dataset_quality": artifact_quality,
        "partition_impact": partition_impact,
        "model_performance": {
            "status": "available_as_separate_evidence",
            "reason": "Evaluation evidence is exposed separately; this summary does not infer a causal remediation effect.",
        },
        "warnings": [
            "Operation-level affected-row sum may count the same source record more than once.",
            "Recorded resolved state is not an independent verification of leakage removal.",
        ],
    }


def _latest_event(db: Session, dataset_id: str, owner_id: str, event_type: str):
    return db.query(models.AuditEvent).filter(
        models.AuditEvent.dataset_id == dataset_id,
        models.AuditEvent.user_id == owner_id,
        models.AuditEvent.event_type == event_type,
    ).order_by(models.AuditEvent.created_at.desc(), models.AuditEvent.id.asc()).first()


def _profile_summary(
    dataset: models.Dataset,
    target_columns: set[str] | None = None,
) -> dict[str, Any]:
    profile = dataset.profile if isinstance(dataset.profile, dict) else {}
    targets = set(target_columns or ())
    configuration = profile.get("analysis_columns")
    if isinstance(configuration, dict) and isinstance(configuration.get("target_column"), str):
        targets.add(configuration["target_column"])
    columns = profile.get("column_profiles")
    if not isinstance(columns, list):
        return {
            "status": "not_performed",
            "reason": "No detailed persisted column profile is available.",
        }
    safe_columns = []
    for item in columns[:500]:
        if not isinstance(item, dict):
            continue
        stats = item.get("statistics") if isinstance(item.get("statistics"), dict) else {}
        kind = item.get("kind")
        is_target_column = isinstance(item.get("name"), str) and item["name"] in targets
        if is_target_column:
            safe_statistics = {}
        elif kind == "numeric":
            safe_statistics = {
                key: stats.get(key)
                for key in (
                    "mean", "median", "standard_deviation", "minimum",
                    "maximum", "quantiles", "zero_count", "negative_count",
                )
            }
        elif kind == "categorical":
            safe_statistics = {
                "category_count": stats.get("category_count"),
                "categories_truncated": stats.get("categories_truncated"),
            }
        elif kind == "datetime":
            safe_statistics = {
                key: stats.get(key)
                for key in (
                    "minimum", "maximum", "invalid_or_unparseable_count",
                    "missing_timestamp_count", "time_range_seconds",
                )
            }
        else:
            safe_statistics = {}
        safe_columns.append({
            "name": item.get("name"),
            "dtype": item.get("dtype"),
            "kind": kind,
            "non_null_count": item.get("non_null_count"),
            "missing_count": item.get("missing_count"),
            "missing_percentage": item.get("missing_percentage"),
            "unique_count": item.get("unique_count"),
            "duplicate_value_count": item.get("duplicate_value_count"),
            "statistics": safe_statistics,
            **({"target_value_statistics_omitted": True} if is_target_column else {}),
        })
    return {
        "status": "available",
        "row_count": profile.get("row_count"),
        "column_count": profile.get("column_count"),
        "file_format": profile.get("file_format", dataset.format),
        "file_size_bytes": profile.get("file_size_bytes"),
        "memory_usage_bytes": profile.get("memory_usage_bytes"),
        "duplicate_row_count": profile.get("duplicate_row_count"),
        "total_missing_values": profile.get("total_missing_values"),
        "data_quality": profile.get("data_quality"),
        "profiled_at": profile.get("profiled_at"),
        "columns": safe_columns,
        "omitted_column_count": max(0, len(columns) - len(safe_columns)),
        "categorical_labels_omitted": True,
    }


def _finding_summary(db: Session, dataset_id: str) -> dict[str, Any]:
    query = db.query(leakage_models.LeakageFinding).filter(
        leakage_models.LeakageFinding.dataset_id == dataset_id
    )
    total = query.count()
    statuses = query.with_entities(
        func.lower(leakage_models.LeakageFinding.status),
        func.count(leakage_models.LeakageFinding.id),
    ).group_by(func.lower(leakage_models.LeakageFinding.status)).all()
    types = query.with_entities(
        leakage_models.LeakageFinding.finding_type,
        func.count(leakage_models.LeakageFinding.id),
    ).group_by(leakage_models.LeakageFinding.finding_type).all()
    severities = query.with_entities(
        func.lower(leakage_models.LeakageFinding.severity),
        func.count(leakage_models.LeakageFinding.id),
    ).group_by(func.lower(leakage_models.LeakageFinding.severity)).all()
    rows = query.order_by(
        leakage_models.LeakageFinding.created_at.desc(),
        leakage_models.LeakageFinding.id.asc(),
    ).limit(500).all()
    unresolved = [row for row in rows if str(row.status).lower() not in {"resolved", "false_positive"}]
    return {
        "status": "available" if total else "no_findings",
        "total": int(total),
        "status_counts": {str(key): int(count) for key, count in statuses if key},
        "type_counts": {str(key): int(count) for key, count in types if key},
        "severity_counts": {str(key): int(count) for key, count in severities if key},
        "findings": [
            {
                "id": row.id,
                "type": row.finding_type,
                "severity": row.severity,
                "status": row.status,
                "description": "Free-text finding details are withheld from assurance snapshots.",
                "evidence_available": isinstance(row.evidence, dict) and bool(row.evidence),
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in rows
        ],
        "unresolved": [
            {"id": row.id, "type": row.finding_type, "severity": row.severity, "status": row.status}
            for row in unresolved
        ],
        "omitted_finding_count": max(0, total - len(rows)),
        "unresolved_count": sum(
            int(count)
            for status, count in statuses
            if status and str(status).lower() not in {"resolved", "false_positive"}
        ),
        "unresolved_list_truncated": total > 500,
    }


def _operation_summaries(
    db: Session,
    dataset_id: str,
    operation_ids: list[str] | None = None,
) -> dict[str, Any]:
    query = db.query(models.RepairRecord).filter(
        models.RepairRecord.dataset_id == dataset_id
    )
    if operation_ids is not None:
        query = query.filter(models.RepairRecord.id.in_(operation_ids or [""]))
    total = query.count()
    rows = query.order_by(
        models.RepairRecord.created_at.desc(), models.RepairRecord.id.asc()
    ).limit(100).all()
    operations = []
    verification_results = []
    for row in rows:
        metadata = row.operation_metadata if isinstance(row.operation_metadata, dict) else {}
        verification = metadata.get("verification") or metadata.get("post_remediation_verification")
        if isinstance(verification, dict):
            checks = verification.get("checks")
            if isinstance(checks, list):
                verification_summary = {
                    "status": verification.get("status"),
                    "passed": sum(1 for check in checks if isinstance(check, dict) and check.get("status") == "passed"),
                    "failed": sum(1 for check in checks if isinstance(check, dict) and check.get("status") == "failed"),
                    "skipped": sum(1 for check in checks if isinstance(check, dict) and check.get("status") == "skipped"),
                    "review_required": sum(1 for check in checks if isinstance(check, dict) and check.get("status") == "review_required"),
                }
            else:
                verification_summary = {
                    "status": verification.get("status"),
                    "check_count": len(verification) if isinstance(verification, dict) else 0,
                }
            verification_results.append({"operation_id": row.id, **verification_summary})
        else:
            verification_summary = {"status": "not_available"}
        operations.append({
            "id": row.id,
            "finding_id": row.finding_id,
            "operation_type": row.operation_type,
            "status": row.status,
            "input_file_sha256": row.input_file_sha256,
            "output_file_sha256": row.output_file_sha256,
            "affected_rows": row.affected_rows,
            "affected_columns": row.affected_columns or [],
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "completed_at": row.completed_at.isoformat() if row.completed_at else None,
            "verification": verification_summary,
        })
    return {
        "status": "available" if total else "not_performed",
        "total": int(total),
        "operations": operations,
        "verification_results": verification_results,
        "omitted_operation_count": max(0, int(total) - len(operations)),
    }


def _dataset_report(
    db: Session,
    dataset: models.Dataset,
    owner_id: str,
    selected_operation_ids: list[str] | None = None,
    target_columns: set[str] | None = None,
) -> dict[str, Any]:
    profile = dataset.profile if isinstance(dataset.profile, dict) else {}
    source_integrity_verified = verify_dataset_integrity(dataset)
    analysis_event = _latest_event(db, dataset.id, owner_id, "analysis")
    analysis_details = (
        analysis_event.details if analysis_event and isinstance(analysis_event.details, dict) else {}
    )
    distribution_event = _latest_event(
        db, dataset.id, owner_id, "partition_distribution_analysis"
    )
    distribution_details = (
        distribution_event.details
        if distribution_event and isinstance(distribution_event.details, dict)
        else {}
    )
    applicability = analysis_details.get("detector_applicability", {})
    if not isinstance(applicability, dict):
        applicability = {}
    skipped = [
        {"detector": name, **(value if isinstance(value, dict) else {"status": str(value)})}
        for name, value in applicability.items()
        if isinstance(value, dict) and value.get("status") in {"skipped", "requires_configuration"}
    ]
    leakage = _finding_summary(db, dataset.id)
    if not source_integrity_verified:
        leakage["status"] = "stale"
        leakage["reason"] = (
            "Persisted findings are historical and cannot be attributed to the "
            "current bytes because source-file integrity failed."
        )
    operations = _operation_summaries(db, dataset.id, selected_operation_ids)
    distribution_result = distribution_details.get("result")
    distribution_configuration_matches = (
        isinstance(distribution_result, dict)
        and distribution_result.get("partition_configuration_sha256")
        == partition_configuration_sha256(profile)
    )
    distribution = (
        {"status": "available", **distribution_result}
        if source_integrity_verified
        and isinstance(distribution_result, dict)
        and distribution_result.get("source_file_sha256") == dataset.file_sha256
        and distribution_configuration_matches
        else {
            "status": (
                "not_performed"
                if source_integrity_verified and distribution_result is None
                else "stale"
            ),
            "reason": (
                "The source file is missing or does not match its registered SHA-256."
                if not source_integrity_verified
                else "A persisted partition comparison is unavailable or stale for the registered source or configuration."
            ),
        }
    )
    configuration = (
        profile.get("analysis_columns")
        if isinstance(profile.get("analysis_columns"), dict)
        else analysis_details.get("columns", {})
    )
    return {
        "dataset": {
            "id": dataset.id,
            "name": dataset.name,
            "format": dataset.format,
            "source_sha256": dataset.file_sha256,
            "row_count": dataset.sample_count,
            "column_count": dataset.feature_count,
        },
        "source_integrity": {
            "status": "verified" if source_integrity_verified else "failed",
            "registered_sha256": dataset.file_sha256,
        },
        "profiling": (
            _profile_summary(dataset, target_columns)
            if source_integrity_verified
            else {
                "status": "stale",
                "reason": "The source file is missing or does not match its registered SHA-256.",
            }
        ),
        "analysis": {
            "status": (
                "not_performed"
                if analysis_event is None
                else "available"
                if source_integrity_verified
                else "stale"
            ),
            "generated_at": analysis_event.created_at.isoformat() if analysis_event and analysis_event.created_at else None,
            "configuration": configuration,
            "detector_applicability": applicability,
        },
        "leakage": leakage,
        "distribution_analysis": distribution,
        "remediation": operations,
        "post_remediation_verification": operations["verification_results"],
        "remaining_unresolved_findings": {
            "count": leakage["unresolved_count"],
            "items": leakage["unresolved"],
            "truncated": leakage["unresolved_list_truncated"],
        },
        "skipped_analyses": skipped,
        "limitations_and_recommendations": [
            "Distribution differences are not proof of leakage or causation.",
            "Report generation does not execute training or inference; available previously persisted evaluation evidence is summarized separately.",
            "Only persisted analyses and operations are included; absent sections are explicitly marked not performed.",
        ],
    }


def _report_verification_evidence(value: Any) -> dict[str, Any] | None:
    """Project persisted detector evidence to aggregate-only report fields."""
    if not isinstance(value, dict):
        return None
    if value.get("kind") != "artifact_leakage_verification":
        return {
            key: value[key]
            for key in ("status", "reason")
            if key in value
        }

    def scan_summary(scan: Any) -> dict[str, Any] | None:
        if not isinstance(scan, dict):
            return None
        return {
            key: scan[key]
            for key in ("total", "high_severity", "by_detector", "by_severity", "applicability")
            if key in scan
        }

    return {
        key: value[key]
        for key in (
            "schema_version", "kind", "dataset_id", "original_sha256",
            "repair_operation_id", "repaired_sha256", "lineage_operation_ids",
            "configuration_sha256", "execution_status", "detector_changes",
            "detectors",
            "comparable_detector_types", "comparable_findings_before",
            "comparable_findings_after", "detector_applicability_before",
            "detector_applicability_after", "comparable_net_finding_reduction_rate",
            "detector_finding_matches", "verified_resolved_findings",
            "residual_matched_findings", "residual_findings",
            "newly_introduced_findings", "completed_at", "verification_id",
            "persisted_at",
        )
        if key in value
    } | {
        "before_scan": scan_summary(value.get("before")),
        "after_scan": scan_summary(value.get("after")),
        "private_identity_evidence_omitted": True,
    }


def _report_evaluation_reference(
    evaluation: models.ModelEvaluation,
    artifact: models.ModelArtifact | None,
) -> dict[str, Any]:
    metrics_json = evaluation.metrics_json if isinstance(evaluation.metrics_json, dict) else {}
    evidence = metrics_json.get("evaluation_evidence")
    evidence = evidence if isinstance(evidence, dict) else {}
    metadata = artifact.metadata_json if artifact and isinstance(artifact.metadata_json, dict) else {}
    numeric_keys = (
        "accuracy", "balanced_accuracy", "precision_macro", "recall_macro", "f1_macro",
        "precision_weighted", "recall_weighted", "f1_weighted", "correct_predictions",
        "incorrect_predictions", "mae", "mse", "rmse", "r2",
    )
    metrics = {
        key: metrics_json[key]
        for key in numeric_keys
        if isinstance(metrics_json.get(key), (int, float))
        and math.isfinite(float(metrics_json[key]))
    }
    per_class = metrics_json.get("per_class_metrics")
    safe_per_class = None
    if isinstance(per_class, dict):
        safe_per_class = {
            str(label): {
                str(name): float(value)
                for name, value in values.items()
                if isinstance(value, (int, float)) and math.isfinite(float(value))
            }
            for label, values in list(per_class.items())[:50]
            if isinstance(values, dict)
        }
    confusion = metrics_json.get("confusion_matrix")
    safe_confusion = None
    if (
        isinstance(confusion, list)
        and len(confusion) <= 50
        and all(isinstance(row, list) and len(row) <= 50 for row in confusion)
        and all(type(value) is int and value >= 0 for row in confusion for value in row)
    ):
        safe_confusion = confusion
    source = evidence.get("source") if isinstance(evidence.get("source"), dict) else {}
    protocol = evidence.get("protocol") if isinstance(evidence.get("protocol"), dict) else {}
    features = (
        metrics_json.get("feature_columns")
        or evidence.get("feature_columns")
        or protocol.get("feature_columns")
    )
    split_config = evaluation.split_config if isinstance(evaluation.split_config, dict) else {}
    prediction_reference = evidence.get("prediction_evidence")
    prediction_reference = prediction_reference if isinstance(prediction_reference, dict) else {}
    training = metadata.get("dlcv_training")
    return {
        "evaluation_id": evaluation.id,
        "dataset_id": evaluation.dataset_id,
        "model_artifact_id": evaluation.model_artifact_id,
        "model_sha256": artifact.sha256 if artifact else None,
        "model_display_name": metadata.get("display_name") if isinstance(metadata.get("display_name"), str) else None,
        "model_version": metadata.get("version") if isinstance(metadata.get("version"), str) else None,
        "model_format": artifact.format if artifact else None,
        "evaluation_type": evaluation.evaluation_type,
        "evaluation_origin": metrics_json.get("evidence_origin")
        or evidence.get("evidence_origin")
        or "legacy_or_local_origin_unspecified",
        "task_type": metrics_json.get("task_type"),
        "target_column": (
            evaluation.target_column if isinstance(evaluation.target_column, str)
            else evidence.get("target_column")
        ),
        "feature_columns": features[:64] if isinstance(features, list) else None,
        "split_protocol": {
            key: split_config[key]
            for key in ("partition_column", "split_column", "train_label", "test_label")
            if key in split_config
        } | {
            key: evidence[key]
            for key in ("partition_column", "evaluation_label")
            if key in evidence
        },
        "prediction_interpretation": evidence.get("output_interpretation"),
        "class_labels": evidence.get("class_labels"),
        "positive_class": evidence.get("positive_class"),
        "decision_threshold": evidence.get("decision_threshold"),
        "metric_definitions": evidence.get("metric_definitions"),
        "created_at": evaluation.created_at.isoformat() if evaluation.created_at else None,
        "evaluated_samples": metrics_json.get("evaluated_samples"),
        "metrics": metrics,
        "per_class_metrics": safe_per_class,
        "confusion_matrix": safe_confusion,
        "source_scope": {
            key: source[key]
            for key in ("kind", "dataset_id", "operation_id", "sha256")
            if key in source
        } | ({
            "original_sha256": evidence["original_sha256"]
        } if isinstance(evidence.get("original_sha256"), str) else {}),
        "training_configuration": {
            key: training[key]
            for key in ("estimator", "task_type", "seed", "iterations", "learning_rate", "training_samples", "heldout_samples", "feature_columns", "preprocessing")
            if isinstance(training, dict) and key in training
        } if isinstance(training, dict) else None,
        "prediction_level_evidence_status": (
            prediction_reference.get("status", "unavailable")
        ),
    }


def report_payload(
    db: Session,
    owner_id: str,
    dataset_id: str | None,
    *,
    report_id: str | None = None,
    repair_operation_id: str | None = None,
    comparison: models.ModelEvaluationComparison | None = None,
) -> dict[str, Any]:
    datasets = db.query(models.Dataset).filter(models.Dataset.owner_user_id == owner_id)
    if dataset_id:
        datasets = datasets.filter(models.Dataset.id == dataset_id)
    total_datasets = datasets.count()
    rows = datasets.order_by(
        models.Dataset.uploaded_at.asc(), models.Dataset.id.asc()
    ).limit(100).all()
    generated_at = datetime.now(timezone.utc).isoformat()
    dataset_reports = []
    impact_snapshots = []
    evaluation_comparison = None
    for dataset in rows:
        latest_impact = db.query(models.ImpactMetric).filter_by(
            owner_user_id=owner_id, dataset_id=dataset.id
        ).order_by(models.ImpactMetric.created_at.desc()).first()
        analysis = impact_analysis(
            db,
            dataset.id,
            latest_impact.id if latest_impact else None,
            latest_impact.created_at.isoformat() if latest_impact and latest_impact.created_at else None,
            repair_operation_id if dataset_id == dataset.id else None,
        )
        lineage_ids = (
            analysis.get("repair_lineage", {}).get("operation_ids")
            if repair_operation_id and dataset_id == dataset.id
            else None
        )
        lineage_ids = lineage_ids if isinstance(lineage_ids, list) else None
        target_columns = set()
        profile = dataset.profile if isinstance(dataset.profile, dict) else {}
        configuration = profile.get("analysis_columns")
        if isinstance(configuration, dict) and isinstance(configuration.get("target_column"), str):
            target_columns.add(configuration["target_column"])
        target_evaluations = db.query(models.ModelEvaluation.target_column).filter_by(
            owner_user_id=owner_id,
            dataset_id=dataset.id,
            status="completed",
        ).order_by(models.ModelEvaluation.created_at.desc()).limit(50).all()
        target_columns.update(
            item.target_column for item in target_evaluations
            if isinstance(item.target_column, str)
        )
        dataset_report = _dataset_report(
            db, dataset, owner_id, lineage_ids, target_columns
        )
        safe_analysis = {
            **analysis,
            "leakage_verification": _report_verification_evidence(
                analysis.get("leakage_verification")
            ),
        }
        dataset_report["phase7_evidence"] = {
            "schema_version": "1.0",
            "scope": {
                "dataset_id": dataset.id,
                "original_artifact": safe_analysis.get("original_artifact"),
                "selected_repaired_artifact": safe_analysis.get("selected_repaired_artifact"),
                "repair_operation_id": repair_operation_id if dataset_id == dataset.id else None,
                "repair_lineage": safe_analysis.get("repair_lineage"),
            },
            "impact_analysis_reference": {
                "analysis_id": safe_analysis.get("analysis_id"),
                "created_at": safe_analysis.get("created_at"),
                "evidence_source": safe_analysis.get("evidence_source"),
            },
            "impact_analysis": safe_analysis,
            "leakage_verification": safe_analysis["leakage_verification"],
        }
        dataset_reports.append(dataset_report)
        impact_snapshots.append({
            "dataset_id": dataset.id,
            "metrics": impact_metrics(db, dataset.id),
        })

    evaluation_references = []
    if comparison is not None:
        selected_evaluations = db.query(models.ModelEvaluation).filter(
            models.ModelEvaluation.owner_user_id == owner_id,
            models.ModelEvaluation.dataset_id == comparison.dataset_id,
            models.ModelEvaluation.id.in_([
                comparison.baseline_evaluation_id,
                comparison.corrected_evaluation_id,
            ]),
        ).all()
        artifacts = {
            item.id: item
            for item in db.query(models.ModelArtifact).filter(
                models.ModelArtifact.owner_user_id == owner_id,
                models.ModelArtifact.id.in_([item.model_artifact_id for item in selected_evaluations] or [""]),
            ).all()
        }
        by_id = {item.id: item for item in selected_evaluations}
        evaluation_references = [
            _report_evaluation_reference(
                by_id[evaluation_id],
                artifacts.get(by_id[evaluation_id].model_artifact_id),
            )
            for evaluation_id in (
                comparison.baseline_evaluation_id,
                comparison.corrected_evaluation_id,
            )
            if evaluation_id in by_id
        ]
        comparison_json = (
            comparison.comparison_json
            if isinstance(comparison.comparison_json, dict)
            else {}
        )
        evaluation_comparison = {
            "comparison_id": comparison.id,
            "dataset_id": comparison.dataset_id,
            "baseline_evaluation_id": comparison.baseline_evaluation_id,
            "corrected_evaluation_id": comparison.corrected_evaluation_id,
            "created_at": comparison.created_at.isoformat() if comparison.created_at else None,
            "conclusion": comparison.conclusion,
            "comparison": comparison_json,
            "compatibility": comparison_json.get("compatibility"),
            "matched_record_comparison": comparison_json.get("matched_record_comparison"),
            "scientific_warnings": (
                comparison_json.get("compatibility", {}).get("warnings", [])
                if isinstance(comparison_json.get("compatibility"), dict)
                else []
            ),
        }
    return {
        "schema_version": "2.0",
        "report_id": report_id,
        "generated_at": generated_at,
        "report_status": "generated",
        "evidence_status": (
            "available" if dataset_reports and all(
                item["phase7_evidence"]["impact_analysis"].get("scope", {}).get("dataset_id")
                for item in dataset_reports
            ) else "unavailable"
        ),
        "assurance_conclusion": {
            "status": "not_assessed",
            "reason": "Report generation snapshots evidence; it does not certify compliance, prove absence of leakage, or establish causal model improvement.",
        },
        "resource_limits": {
            "snapshot_max_bytes": 16 * 1024 * 1024,
            "export_max_bytes": 32 * 1024 * 1024,
            "dataset_scope_max_count": 100,
            "historical_evaluation_summaries_max_per_dataset": 50,
            "historical_report_section_limits": {
                "finding_summaries": 500,
                "repair_summaries": 100,
                "profiled_columns": 500,
            },
        },
        "scope": {
            "dataset_id": dataset_id,
            "repair_operation_id": repair_operation_id,
            "baseline_evaluation_id": (
                comparison.baseline_evaluation_id if comparison is not None else None
            ),
            "corrected_evaluation_id": (
                comparison.corrected_evaluation_id if comparison is not None else None
            ),
            "comparison_id": comparison.id if comparison is not None else None,
            "comparison_mode": (
                comparison.comparison_json.get("comparison_mode")
                if comparison is not None and isinstance(comparison.comparison_json, dict)
                else None
            ),
        },
        "datasets": [{"id": d.id, "name": d.name, "format": d.format, "sha256": d.file_sha256} for d in rows],
        "omitted_dataset_count": max(0, total_datasets - len(rows)),
        "impact": [item["metrics"] for item in impact_snapshots],
        "model_evaluation_evidence": [
            _model_evaluation_evidence(db, owner_id, d.id) for d in rows
        ],
        "selected_evaluations": evaluation_references,
        "evaluation_comparison": evaluation_comparison or {
            "status": "unavailable",
            "reason": "No baseline/corrected evaluation comparison was selected for this report.",
        },
        "dataset_reports": dataset_reports,
    }


def _model_evaluation_evidence(db: Session, owner_id: str, dataset_id: str) -> dict[str, Any]:
    """Return a compact immutable snapshot of persisted evaluation evidence for reports."""
    from app.services.evaluation_service import (
        _compute_metric_comparison,
        assess_evaluation_compatibility,
    )

    rows = db.query(models.ModelEvaluation).filter_by(
        owner_user_id=owner_id, dataset_id=dataset_id, status="completed"
    ).order_by(models.ModelEvaluation.created_at.desc()).limit(50).all()
    artifact_ids = {row.model_artifact_id for row in rows}
    artifacts = {
        item.id: item for item in db.query(models.ModelArtifact).filter(
            models.ModelArtifact.owner_user_id == owner_id,
            models.ModelArtifact.id.in_(artifact_ids or [""]),
        ).all()
    }
    summaries = []
    for row in rows:
        metrics = row.metrics_json if isinstance(row.metrics_json, dict) else {}
        evidence = metrics.get("evaluation_evidence", {})
        artifact = artifacts.get(row.model_artifact_id)
        metadata = artifact.metadata_json if artifact and isinstance(artifact.metadata_json, dict) else {}
        training = metadata.get("dlcv_training")
        training_summary = None
        if isinstance(training, dict):
            training_summary = {
                key: training.get(key) for key in (
                    "estimator", "task_type", "seed", "iterations", "learning_rate",
                    "training_samples", "heldout_samples", "feature_columns", "preprocessing",
                    "dataset_source",
                ) if key in training
            }
        summaries.append({
            "evaluation_id": row.id,
            "model_artifact_id": row.model_artifact_id,
            "model_sha256": artifact.sha256 if artifact else None,
            "dataset_id": row.dataset_id,
            "evaluation_type": row.evaluation_type,
            "evidence_origin": metrics.get("evidence_origin")
                or (evidence.get("evidence_origin") if isinstance(evidence, dict) else None)
                or "legacy_or_local_origin_unspecified",
            "task_type": metrics.get("task_type"),
            "evaluated_samples": metrics.get("evaluated_samples"),
            "metrics": {key: metrics.get(key) for key in (
                "accuracy", "balanced_accuracy", "precision_macro", "recall_macro", "f1_macro",
                "mae", "mse", "rmse", "r2",
            ) if isinstance(metrics.get(key), (int, float)) and math.isfinite(float(metrics[key]))},
            "source": {
                key: evidence["source"][key]
                for key in ("kind", "dataset_id", "operation_id", "sha256")
                if isinstance(evidence, dict)
                and isinstance(evidence.get("source"), dict)
                and key in evidence["source"]
            },
            "training_configuration": training_summary,
        })
    pairs = []
    baselines = [row for row in rows if row.evaluation_type == "baseline"]
    post = [row for row in rows if row.evaluation_type == "post_remediation"]
    for before in baselines[:10]:
        for after in post[:10]:
            left = before.metrics_json if isinstance(before.metrics_json, dict) else {}
            right = after.metrics_json if isinstance(after.metrics_json, dict) else {}
            compatibility = assess_evaluation_compatibility(left, right)
            computed = (
                _compute_metric_comparison(left, right)
                if compatibility["status"] == "COMPARABLE"
                else None
            )
            pairs.append({
                "baseline_evaluation_id": before.id,
                "post_remediation_evaluation_id": after.id,
                "compatibility": compatibility,
                "metric_differences": computed["metric_deltas"] if computed is not None else None,
                "percentage_point_differences": (
                    computed["percentage_point_differences"] if computed is not None else None
                ),
                "metric_directions": computed["metric_directions"] if computed is not None else None,
                "confusion_matrix_comparison": (
                    computed["confusion_matrix_comparison"] if computed is not None else None
                ),
                "causal_claim_supported": False,
            })
    return {"status": "available" if summaries else "not_performed", "evaluations": summaries, "pairs": pairs}


_PRIVATE_REPORT_KEYS = {
    "accesstoken",
    "actual",
    "actualsample",
    "actualsamples",
    "actualvalue",
    "actualvalues",
    "apikey",
    "authorization",
    "category",
    "credential",
    "credentials",
    "customerid",
    "customerids",
    "customeridentifier",
    "customeridentifiers",
    "entityidentifier",
    "entityidentifiers",
    "evidence",
    "entityid",
    "entityids",
    "entityvalue",
    "entityvalues",
    "filepath",
    "groundtruth",
    "groundtruthvalue",
    "groundtruthvalues",
    "labelvalue",
    "labelvalues",
    "originalordinal",
    "owneruserid",
    "password",
    "passwordhash",
    "patientid",
    "patientids",
    "patientidentifier",
    "patientidentifiers",
    "personid",
    "personids",
    "personidentifier",
    "personidentifiers",
    "predictedvalue",
    "predictedsample",
    "predictedsamples",
    "prediction",
    "predictionrecords",
    "predictions",
    "privateidentityevidence",
    "privatepath",
    "rawprediction",
    "rawpredictions",
    "residualsample",
    "residualsamples",
    "rawpredictionspath",
    "rawtarget",
    "rawtargets",
    "recordidentity",
    "recordidentities",
    "recordid",
    "recordidentifier",
    "recordidentifiers",
    "recordids",
    "refreshtoken",
    "rowid",
    "rowids",
    "sidecar",
    "secret",
    "secrets",
    "sensitivefeaturevalue",
    "sensitivefeaturevalues",
    "signingkey",
    "privatekey",
    "sourceposition",
    "sourcerowposition",
    "storagepath",
    "storagefilename",
    "subjectid",
    "subjectids",
    "subjectidentifier",
    "subjectidentifiers",
    "target",
    "rawtarget",
    "rawtargetvalue",
    "rawtargetvalues",
    "targetvalue",
    "targetvalues",
    "token",
    "userid",
    "useridentifier",
    "useridentifiers",
    "unseeninreference",
    "unseenincomparison",
    "featurevalue",
    "featurevalues",
    "rawfeaturevalue",
    "rawfeaturevalues",
}
_REPORT_RATIO_KEYS = {
    "comparable_net_finding_reduction_rate",
    "retention_rate",
    "removal_rate",
    "quarantine_rate",
    "identity_coverage",
    "baseline_population_coverage",
    "corrected_population_coverage",
}


_REPORT_COMPARISON_DIFFERENCE_KEYS = {
    "metricdeltas",
    "metricdifferences",
    "percentagechanges",
    "percentagepointdifferences",
    "perclassdifferences",
    "perclassmetricdifferences",
    "classmetricdifferences",
    "confusionmatrixcomparison",
    "confusionmatrixdifferences",
    "confusionmatrixdelta",
    "metricdirections",
    "metricperformance",
    "performanceassessment",
    "performancedegradationassessment",
}
_REPORT_COMPARISON_MAP_KEYS = {
    "metricdeltas",
    "metricdifferences",
    "percentagechanges",
    "percentagepointdifferences",
    "perclassdifferences",
    "perclassmetricdifferences",
    "classmetricdifferences",
}


def _suppress_unqualified_report_differences(
    value: Any,
    *,
    comparison_context: bool = False,
    compatibility_status: str | None = None,
) -> Any:
    """Project comparison snapshots without deltas lacking COMPARABLE evidence."""
    if isinstance(value, dict):
        compatibility = value.get("compatibility")
        own_status = (
            compatibility.get("status")
            if isinstance(compatibility, dict)
            else None if "compatibility" in value
            else compatibility_status
        )
        nested_comparison = value.get("comparison")
        if (
            own_status is None
            and "compatibility" not in value
            and isinstance(nested_comparison, dict)
            and isinstance(nested_comparison.get("compatibility"), dict)
        ):
            own_status = nested_comparison["compatibility"].get("status")

        current_context = (
            comparison_context
            or "compatibility" in value
            or "comparison_mode" in value
            or "comparisonMode" in value
        )
        projected: dict[str, Any] = {}
        for key, child in value.items():
            normalized = str(key).casefold().replace("_", "").replace("-", "")
            if (
                current_context
                and own_status != "COMPARABLE"
                and normalized in _REPORT_COMPARISON_DIFFERENCE_KEYS
            ):
                if normalized in _REPORT_COMPARISON_MAP_KEYS and isinstance(child, dict):
                    projected[str(key)] = {str(metric): None for metric in child}
                elif normalized == "metricdirections" and isinstance(child, dict):
                    projected[str(key)] = {}
                else:
                    projected[str(key)] = None
                continue

            child_context = current_context or normalized in {
                "comparison",
                "evaluationcomparison",
                "matchedrecordcomparison",
            }
            child_status = own_status if current_context else compatibility_status
            projected[str(key)] = _suppress_unqualified_report_differences(
                child,
                comparison_context=child_context,
                compatibility_status=child_status,
            )

        if (
            current_context
            and own_status != "COMPARABLE"
            and "comparison" in projected
            and "conclusion" in projected
        ):
            projected["conclusion"] = "inconclusive"
        return projected
    if isinstance(value, (list, tuple)):
        return [
            _suppress_unqualified_report_differences(
                child,
                comparison_context=comparison_context,
                compatibility_status=compatibility_status,
            )
            for child in value
        ]
    return value


def privacy_safe_report_copy(value: Any) -> Any:
    """Return an aggregate-only view without changing the immutable stored value.

    Historical report records may contain older free-text descriptions or
    record-level material. This projection is applied at creation, retrieval,
    and export boundaries; it never rewrites an existing snapshot in storage.
    """
    comparison_safe_value = _suppress_unqualified_report_differences(value)

    def project_private_fields(current: Any) -> Any:
        if isinstance(current, dict):
            safe: dict[str, Any] = {}
            for key, child in current.items():
                normalized = str(key).casefold().replace("_", "").replace("-", "")
                if (
                    normalized in _PRIVATE_REPORT_KEYS
                    or normalized.endswith(("sidecar", "path", "filename"))
                ):
                    continue
                if normalized == "description":
                    safe[str(key)] = "Free-text details are withheld from assurance views."
                else:
                    safe[str(key)] = project_private_fields(child)
            return safe
        if isinstance(current, (list, tuple)):
            return [project_private_fields(child) for child in current]
        if isinstance(current, float) and not math.isfinite(current):
            return None
        return current

    return project_private_fields(comparison_safe_value)


def _report_label(value: Any) -> str:
    return str(value).replace("_", " ").replace("-", " ").replace(".", " ").strip().capitalize()


def _report_ratio_field(field: str) -> bool:
    parts = {
        part.casefold().replace("-", "_")
        for part in field.split(".")
    }
    return bool(parts & _REPORT_RATIO_KEYS)


def _report_scalar_text(field: str, value: Any) -> str:
    if value is None:
        return "Unavailable"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, (int, float)):
        if not math.isfinite(float(value)):
            return "Unavailable"
        if _report_ratio_field(field) and 0 <= float(value) <= 1:
            return f"{float(value) * 100:.1f}%"
        return f"{value:,}" if isinstance(value, int) else f"{value:,.6g}"
    if isinstance(value, str):
        return value or "Unavailable"
    return str(value)


def _render_report_html_value(value: Any, field: str, depth: int = 0, budget: list[int] | None = None) -> str:
    if budget is None:
        budget = [0]
    budget[0] += 1
    if budget[0] > 6000:
        return "<p class='muted'>Additional bounded evidence omitted.</p>"
    if isinstance(value, dict):
        if depth >= 8:
            return "<span class='muted'>Nested evidence is available in JSON export.</span>"
        entries = list(value.items())
        rows = [
            "<tr><th scope='row'>"
            + html.escape(_report_label(key))
            + "</th><td>"
            + _render_report_html_value(child, f"{field}.{key}", depth + 1, budget)
            + "</td></tr>"
            for key, child in entries[:250]
        ]
        if len(entries) > 250:
            rows.append(
                "<tr><th scope='row'>Additional fields</th><td>"
                + str(len(entries) - 250)
                + " omitted by the display bound</td></tr>"
            )
        return "<table><tbody>" + "".join(rows) + "</tbody></table>"
    if isinstance(value, list):
        children = value[:200]
        rendered = [
            "<li>" + _render_report_html_value(child, f"{field}[{index}]", depth + 1, budget) + "</li>"
            for index, child in enumerate(children)
        ]
        if len(value) > len(children):
            rendered.append(f"<li>{len(value) - len(children)} additional items omitted by the display bound</li>")
        return "<ol>" + "".join(rendered) + "</ol>" if rendered else "<span class='muted'>No recorded items</span>"
    return html.escape(_report_scalar_text(field, value))


def report_presentation_model(title: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Build shared human-readable sections from an authorized evidence snapshot."""
    snapshot = privacy_safe_report_copy(payload if isinstance(payload, dict) else {})
    scope = snapshot.get("scope") if isinstance(snapshot.get("scope"), dict) else {}
    conclusion = (
        snapshot.get("assurance_conclusion")
        if isinstance(snapshot.get("assurance_conclusion"), dict) else {}
    )
    summary = {
        "report_id": snapshot.get("report_id"),
        "generated_at": snapshot.get("generated_at"),
        "report_status": snapshot.get("report_status"),
        "evidence_status": snapshot.get("evidence_status"),
        "conclusion_status": conclusion.get("status"),
        "conclusion_reason": conclusion.get("reason"),
        "dataset_count": (
            len(snapshot["datasets"]) if isinstance(snapshot.get("datasets"), list)
            else len(snapshot.get("dataset_reports", []))
            if isinstance(snapshot.get("dataset_reports"), list) else 0
        ),
        "comparison_purpose": scope.get("comparison_mode"),
        "compatibility_status": (
            snapshot.get("evaluation_comparison", {}).get("compatibility", {}).get("status")
            if isinstance(snapshot.get("evaluation_comparison"), dict)
            and isinstance(snapshot["evaluation_comparison"].get("compatibility"), dict)
            else "unavailable"
        ),
    }
    sections: list[dict[str, Any]] = [
        {
            "id": "scope",
            "title": "Assurance scope and provenance",
            "content": {
                "scope": scope,
                "datasets": snapshot.get("datasets", []),
                "omitted_dataset_count": snapshot.get("omitted_dataset_count", 0),
            },
        }
    ]
    for index, item in enumerate(
        snapshot.get("dataset_reports", [])
        if isinstance(snapshot.get("dataset_reports"), list) else []
    ):
        if not isinstance(item, dict):
            continue
        dataset = item.get("dataset") if isinstance(item.get("dataset"), dict) else {}
        phase = item.get("phase7_evidence") if isinstance(item.get("phase7_evidence"), dict) else {}
        analysis = phase.get("impact_analysis") if isinstance(phase.get("impact_analysis"), dict) else {}
        sections.append({
            "id": f"dataset-{index + 1}",
            "title": f"Dataset evidence: {dataset.get('name') or dataset.get('id') or index + 1}",
            "content": {
                "dataset": dataset,
                "source_integrity": item.get("source_integrity"),
                "profiling": item.get("profiling"),
                "persisted_findings": item.get("leakage"),
            },
        })
        sections.append({
            "id": f"leakage-{index + 1}",
            "title": "Leakage detection and independent verification",
            "content": {
                "persisted_findings": analysis.get("findings"),
                "verification": phase.get("leakage_verification"),
                "analysis_status": item.get("analysis"),
                "limitations": item.get("limitations_and_recommendations"),
            },
        })
        sections.append({
            "id": f"remediation-{index + 1}",
            "title": "Remediation and dataset quality",
            "content": {
                "repair_operations": item.get("remediation"),
                "row_accounting": analysis.get("rows"),
                "dataset_quality": analysis.get("dataset_quality"),
            },
        })
        sections.append({
            "id": f"partition-{index + 1}",
            "title": "Partition impact",
            "content": {
                "partition_impact": analysis.get("partition_impact"),
                "distribution_analysis": item.get("distribution_analysis"),
            },
        })
    comparison = snapshot.get("evaluation_comparison")
    evaluations = snapshot.get("selected_evaluations")
    if isinstance(evaluations, list) or isinstance(comparison, dict):
        sections.append({
            "id": "model-evaluation",
            "title": "Model evaluation and scientific comparison",
            "content": {
                "selected_evaluations": evaluations,
                "comparison": comparison,
                "evaluation_history": snapshot.get("model_evaluation_evidence"),
            },
        })
    sections.append({
        "id": "limitations",
        "title": "Limitations and review actions",
        "content": {
            "warnings": snapshot.get("warnings", []),
            "limitations": snapshot.get("limitations", []),
            "recommendations": snapshot.get("limitations_and_recommendations", []),
            "assurance_conclusion": conclusion,
        },
    })
    sections.append({
        "id": "technical-appendix",
        "title": "Technical evidence appendix",
        "content": snapshot,
        "technical": True,
    })
    return {
        "title": title.strip() if isinstance(title, str) and title.strip()
        else "DataLeakGuard-CV Assurance Report",
        "summary": summary,
        "sections": sections,
        "snapshot": snapshot,
    }


def report_html(title: str, payload: dict[str, Any]) -> str:
    presentation = report_presentation_model(title, payload)
    safe_title = html.escape(presentation["title"])
    summary = presentation["summary"]
    summary_fields = (
        ("Report identifier", summary.get("report_id")),
        ("Generated", summary.get("generated_at")),
        ("Evidence status", summary.get("evidence_status")),
        ("Conclusion status", summary.get("conclusion_status")),
        ("Datasets in scope", summary.get("dataset_count")),
        ("Comparison purpose", summary.get("comparison_purpose")),
        ("Comparison compatibility", summary.get("compatibility_status")),
    )
    summary_html = "".join(
        "<div class='summary-card'><dt>" + html.escape(label)
        + "</dt><dd>" + html.escape(_report_scalar_text(label, value))
        + "</dd></div>"
        for label, value in summary_fields
    )
    nav = "".join(
        "<a href='#" + html.escape(section["id"], quote=True) + "'>"
        + html.escape(section["title"]) + "</a>"
        for section in presentation["sections"]
    )
    section_html = []
    for section in presentation["sections"]:
        rendered = _render_report_html_value(
            section["content"], section["title"]
        )
        if section.get("technical"):
            section_html.append(
                "<details id='" + html.escape(section["id"], quote=True)
                + "'><summary><h2>" + html.escape(section["title"])
                + "</h2></summary>" + rendered + "</details>"
            )
        else:
            section_html.append(
                "<section id='" + html.escape(section["id"], quote=True)
                + "'><h2>" + html.escape(section["title"]) + "</h2>"
                + rendered + "</section>"
            )
    scope_reason = summary.get("conclusion_reason")
    if isinstance(scope_reason, str) and scope_reason:
        conclusion_html = (
            "<p class='qualification'><strong>Evidence qualification:</strong> "
            + html.escape(scope_reason) + "</p>"
        )
    else:
        conclusion_html = ""
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{safe_title}</title><style>"
        ":root{color-scheme:light;--ink:#172033;--muted:#5b6474;--line:#d8deea;--soft:#f5f7fb;--accent:#5145cd;--warning:#fff7df}"
        "*{box-sizing:border-box}body{margin:0;background:var(--soft);color:var(--ink);font:14px/1.5 'Segoe UI',Arial,sans-serif}"
        "main{max-width:1120px;margin:0 auto;padding:32px 24px 56px}header{border-bottom:2px solid var(--accent);padding:8px 0 18px;margin-bottom:24px}"
        "h1{font-size:28px;line-height:1.2;margin:0 0 8px}h2{font-size:18px;margin:0 0 12px;color:var(--accent)}"
        "nav{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 22px}nav a{color:var(--accent);background:#fff;border:1px solid var(--line);border-radius:999px;padding:5px 10px;text-decoration:none;font-size:12px}"
        ".summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px}.summary-card{background:#fff;border:1px solid var(--line);border-radius:8px;padding:12px;overflow-wrap:anywhere}.summary-card dt{color:var(--muted);font-size:10px;text-transform:uppercase;letter-spacing:.06em}.summary-card dd{margin:5px 0 0;font-weight:650}"
        "section,details{background:#fff;border:1px solid var(--line);border-radius:8px;padding:18px;margin:14px 0;break-inside:avoid}details summary{cursor:pointer;list-style-position:inside}details summary h2{display:inline-block}"
        ".qualification{background:var(--warning);border-left:4px solid #c98d18;padding:10px 12px}"
        "table{width:100%;border-collapse:collapse;margin:4px 0 8px}th,td{text-align:left;vertical-align:top;border-bottom:1px solid var(--line);padding:7px 9px;overflow-wrap:anywhere}"
        "th{width:28%;font-weight:600;background:#fafbfe}td table{margin:0}ol{margin:0;padding-left:24px}li{padding:3px 0}.muted{color:var(--muted)}"
        "@media(max-width:640px){main{padding:20px 12px}section,details{padding:12px}th,td{padding:6px;font-size:12px}th{width:36%}}"
        "@media print{body{background:#fff}main{max-width:none;padding:0}nav{display:none}section,details{box-shadow:none;break-inside:auto}details>*{display:block!important}h2{break-after:avoid}table{break-inside:auto}tr{break-inside:avoid}}"
        "</style></head><body><main><header><p class='muted'>DataLeakGuard-CV · Evidence-led ML assurance</p>"
        f"<h1>{safe_title}</h1><p class='muted'>Historical evidence snapshot. This report is not a certification or guarantee of integrity.</p></header>"
        "<section aria-labelledby='executive-summary'><h2 id='executive-summary'>Executive summary</h2>"
        "<dl class='summary'>" + summary_html + "</dl>" + conclusion_html + "</section>"
        "<nav aria-label='Report sections'>" + nav + "</nav>"
        + "".join(section_html)
        + "</main></body></html>"
    )


def _flatten_report(value: Any, path: str = ""):
    if isinstance(value, dict):
        for key in sorted(value):
            child_path = f"{path}.{key}" if path else str(key)
            yield from _flatten_report(value[key], child_path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _flatten_report(child, f"{path}[{index}]")
    else:
        yield path, value


def report_csv(payload: dict[str, Any]) -> bytes:
    """Export the persisted report snapshot as a generic section/path/value CSV."""
    def safe_text_cell(value: str) -> str:
        text = str(value)
        probe = text.lstrip(" \t\r\n")
        if probe.startswith(("=", "+", "-", "@")):
            return "'" + text
        return value

    def csv_value(value: Any) -> Any:
        if value is None:
            return "null"
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            if not math.isfinite(value):
                return "null"
            return value
        if isinstance(value, str):
            return safe_text_cell(value)
        return safe_text_cell(json.dumps(value, ensure_ascii=False, allow_nan=False, default=str))

    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["section", "field", "value"])
    for path, value in _flatten_report(payload):
        section, _, field = path.partition(".")
        writer.writerow([
            safe_text_cell(section),
            safe_text_cell(field or section),
            csv_value(value),
        ])
    return output.getvalue().encode("utf-8")


def report_pdf(title: str, payload: Any) -> bytes:
    """Render a concise, structured assurance PDF from the persisted snapshot."""
    safe_title = title.strip() if isinstance(title, str) else ""
    safe_title = safe_title or "DataLeakGuard-CV Report"
    presentation = report_presentation_model(
        safe_title, payload if isinstance(payload, dict) else {}
    )
    safe_payload = presentation["snapshot"]
    presentation_summary = presentation["summary"]

    def compact(value: Any) -> str:
        if isinstance(value, (dict, list)):
            if isinstance(value, dict):
                return f"{len(value)} evidence fields"
            return f"{len(value)} evidence items"
        return _report_scalar_text("", value)

    def pdf_compatible(value: Any) -> str:
        normalized = str(value).replace("−", "-").replace("–", "-").replace("—", "-")
        compatible = []
        for character in normalized:
            try:
                character.encode("cp1252")
                compatible.append(character)
            except UnicodeEncodeError:
                compatible.append(f"[U+{ord(character):04X}]")
        return "".join(compatible)

    def pdf_string(value: Any) -> str:
        return (
            pdf_compatible(value)
            .replace("\\", "\\\\")
            .replace("(", "\\(")
            .replace(")", "\\)")
        )

    def rows_for(value: Any, path: str, depth: int = 0) -> list[tuple[str, str]]:
        rows: list[tuple[str, str]] = []
        if isinstance(value, dict) and depth < 5:
            metric_detail_keys = {
                "status",
                "reason",
                "definition",
                "denominator",
                "unit",
                "evidence_source",
                "origin",
            }
            if (
                "value" in value
                and metric_detail_keys.intersection(value)
                and not isinstance(value.get("value"), (dict, list, tuple))
            ):
                rendered = _report_scalar_text(f"{path}.value", value.get("value"))
                status = value.get("status")
                if isinstance(status, str) and status.strip():
                    rendered += f" [{_report_label(status)}]"
                for key in (
                    "reason",
                    "definition",
                    "denominator",
                    "unit",
                    "evidence_source",
                    "origin",
                ):
                    detail = value.get(key)
                    if isinstance(detail, (str, int, float)) and detail not in (None, ""):
                        rendered += f"; {_report_label(key)}: {_report_scalar_text(key, detail)}"
                return [(_report_label(path), rendered)]
            for key, child in value.items():
                child_path = f"{path}.{key}" if path else str(key)
                if isinstance(child, (dict, list)):
                    if isinstance(child, list) and len(child) > 40:
                        rows.append((_report_label(child_path), f"{len(child)} items; detailed records remain in the JSON export."))
                    else:
                        rows.extend(rows_for(child, child_path, depth + 1))
                else:
                    rows.append((_report_label(child_path), _report_scalar_text(child_path, child)))
                if len(rows) >= 120:
                    rows.append(("Display limit", "Additional detailed rows are available in the versioned JSON export."))
                    return rows
        elif isinstance(value, list):
            rows.append((_report_label(path), f"{len(value)} items; detailed records remain in the JSON export."))
        else:
            rows.append((_report_label(path), _report_scalar_text(path, value)))
        return rows

    sections: list[tuple[str, list[tuple[str, str]]]] = []
    scope = safe_payload.get("scope") if isinstance(safe_payload.get("scope"), dict) else {}
    conclusion = safe_payload.get("assurance_conclusion") if isinstance(safe_payload.get("assurance_conclusion"), dict) else {}
    sections.append(("Executive summary", [
        ("Report identifier", compact(presentation_summary.get("report_id"))),
        ("Generated", compact(presentation_summary.get("generated_at"))),
        ("Report status", compact(presentation_summary.get("report_status"))),
        ("Evidence status", compact(presentation_summary.get("evidence_status"))),
        ("Assurance conclusion", compact(presentation_summary.get("conclusion_status"))),
        ("Conclusion limitation", compact(presentation_summary.get("conclusion_reason"))),
        ("Dataset count", compact(presentation_summary.get("dataset_count"))),
        ("Comparison purpose", compact(presentation_summary.get("comparison_purpose"))),
        ("Comparison compatibility", compact(presentation_summary.get("compatibility_status"))),
    ]))
    sections.append(("Evidence scope and provenance", rows_for(scope, "scope") or [("Scope", "Unavailable")])
    )
    dataset_manifest = safe_payload.get("datasets")
    if isinstance(dataset_manifest, list):
        manifest_rows: list[tuple[str, str]] = []
        for index, item in enumerate(dataset_manifest[:10]):
            manifest_rows.extend(rows_for(item, f"dataset {index + 1}"))
            if len(manifest_rows) >= 120:
                manifest_rows.append(("Display limit", "Additional dataset manifest fields remain in JSON export."))
                break
        if len(dataset_manifest) > 10:
            manifest_rows.append((
                "Additional datasets",
                f"{len(dataset_manifest) - 10} dataset summaries omitted from this concise PDF; see the versioned JSON export.",
            ))
        sections.append(("Dataset manifest and registered hashes", manifest_rows or [("Datasets", "Unavailable")]))
    legacy_dataset = safe_payload.get("dataset")
    if isinstance(legacy_dataset, dict):
        sections.append((
            "Dataset summary",
            rows_for(legacy_dataset, "dataset") or [("Dataset evidence", "Unavailable")],
        ))
    impact_metrics_snapshot = safe_payload.get("impact")
    if impact_metrics_snapshot is not None:
        sections.append(("Persisted operational impact metrics", rows_for(impact_metrics_snapshot, "impact")))
    dataset_report_list = (
        safe_payload.get("dataset_reports")
        if isinstance(safe_payload.get("dataset_reports"), list)
        else []
    )
    for dataset_report in dataset_report_list[:10]:
        dataset_info = dataset_report.get("dataset") if isinstance(dataset_report.get("dataset"), dict) else {}
        dataset_title = dataset_info.get("name") or dataset_info.get("id") or "Dataset"
        sections.append((f"Dataset scope · {dataset_title}", rows_for(dataset_info, "dataset")))
        phase7 = dataset_report.get("phase7_evidence") if isinstance(dataset_report.get("phase7_evidence"), dict) else {}
        analysis = phase7.get("impact_analysis") if isinstance(phase7.get("impact_analysis"), dict) else {}
        sections.append(("Remediation and dataset quality", rows_for({
            "scope": phase7.get("scope"),
            "rows": analysis.get("rows"),
            "dataset_quality": analysis.get("dataset_quality"),
            "repair_lineage": analysis.get("repair_lineage"),
        }, "remediation")))
        sections.append(("Leakage verification and applicability", rows_for({
            "findings": analysis.get("findings"),
            "verification": phase7.get("leakage_verification"),
            "persisted_findings": {
                key: (dataset_report.get("leakage") or {}).get(key)
                for key in ("status", "total", "status_counts", "type_counts", "severity_counts", "unresolved_count")
            } if isinstance(dataset_report.get("leakage"), dict) else None,
        }, "leakage")))
        sections.append(("Partition impact", rows_for({
            "partition_impact": analysis.get("partition_impact"),
            "distribution_analysis": dataset_report.get("distribution_analysis"),
        }, "partitions")))
        limitations = dataset_report.get("limitations_and_recommendations")
        if isinstance(limitations, list) and limitations:
            sections.append(("Evidence limitations and review actions", rows_for(limitations, "limitations")))
    if len(dataset_report_list) > 10:
        sections.append(("Additional dataset scope", [
            (
                "Omitted summaries",
                f"{len(dataset_report_list) - 10} dataset summaries are available in the versioned JSON export.",
            )
        ]))
    selected_evaluations = safe_payload.get("selected_evaluations")
    if isinstance(selected_evaluations, list):
        selected_rows: list[tuple[str, str]] = []
        for index, item in enumerate(selected_evaluations[:10]):
            selected_rows.extend(rows_for(item, f"evaluation {index + 1}"))
            if len(selected_rows) >= 120:
                selected_rows.append(("Display limit", "Additional evaluation fields remain in JSON export."))
                break
        sections.append(("Selected model evaluation evidence", selected_rows or [("Evaluations", "Unavailable")]))
    evaluation_history = safe_payload.get("model_evaluation_evidence")
    if isinstance(evaluation_history, list):
        history_rows: list[tuple[str, str]] = []
        for index, item in enumerate(evaluation_history[:10]):
            dataset_id = item.get("dataset_id") if isinstance(item, dict) else None
            history_rows.append((f"Dataset {index + 1}", _report_scalar_text("dataset_id", dataset_id)))
            evaluations = item.get("evaluations") if isinstance(item, dict) else None
            if isinstance(evaluations, list):
                for eval_index, evaluation in enumerate(evaluations[:5]):
                    history_rows.extend(rows_for(evaluation, f"evaluation {eval_index + 1}"))
                    if len(history_rows) >= 120:
                        history_rows.append(("Display limit", "Additional evaluation history remains in JSON export."))
                        break
                if len(evaluations) > 5:
                    history_rows.append((
                        "Additional evaluations",
                        f"{len(evaluations) - 5} evaluation summaries for this dataset are available in JSON export.",
                    ))
            if len(history_rows) >= 120:
                break
        if len(evaluation_history) > 10:
            history_rows.append((
                "Additional dataset histories",
                f"{len(evaluation_history) - 10} evaluation-history summaries are available in JSON export.",
            ))
        sections.append(("Previously persisted evaluation evidence", history_rows or [("Evaluations", "Unavailable")]))
    comparison = safe_payload.get("evaluation_comparison")
    if comparison is not None:
        sections.append(("Scientific comparison qualification", rows_for(comparison, "evaluation_comparison")))
    for key in ("limitations_and_recommendations", "warnings", "limitations"):
        value = safe_payload.get(key)
        if isinstance(value, (list, dict)) and value:
            sections.append((_report_label(key), rows_for(value, key)))
    if not safe_payload:
        sections.append(("Evidence unavailable", [("Report content", "No persisted report content is available.")]))

    page_capacity = 44
    page_rows: list[list[tuple[str, str, bool]]] = [[]]
    for heading, section_rows in sections:
        if len(page_rows[-1]) >= page_capacity - 2:
            page_rows.append([])
        page_rows[-1].append((heading, "", True))
        for label, value in section_rows:
            label_lines = textwrap.wrap(pdf_compatible(label), width=34, break_long_words=True) or [""]
            value_lines = textwrap.wrap(pdf_compatible(value), width=69, break_long_words=True) or [""]
            line_count = max(len(label_lines), len(value_lines))
            offset = 0
            while offset < line_count:
                remaining = page_capacity - len(page_rows[-1])
                if remaining <= 1:
                    page_rows.append([])
                    page_rows[-1].append((f"{heading} (continued)", "", True))
                    remaining = page_capacity - 1
                count = min(remaining, line_count - offset)
                for line_index in range(offset, offset + count):
                    label_text = label_lines[line_index] if line_index < len(label_lines) else ""
                    if line_index > 0:
                        label_text = (label_text or label) + " (continued)"
                    value_text = value_lines[line_index] if line_index < len(value_lines) else ""
                    page_rows[-1].append((label_text, value_text, False))
                offset += count
                if offset < line_count:
                    page_rows.append([])
                    page_rows[-1].append((f"{heading} (continued)", "", True))
    pages = page_rows or [[]]

    objects: list[bytes] = []
    page_ids = [3 + index * 2 for index in range(len(pages))]
    content_ids = [page_id + 1 for page_id in page_ids]
    regular_font_id = 3 + len(pages) * 2
    bold_font_id = regular_font_id + 1
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode("ascii"))
    generated_at = _report_scalar_text("generated_at", safe_payload.get("generated_at"))
    for page_number, (page_id, content_id, page_rows_for_page) in enumerate(zip(page_ids, content_ids, pages), start=1):
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {regular_font_id} 0 R /F2 {bold_font_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>".encode("ascii")
        )
        commands = [
            "0.318 0.271 0.804 rg",
            "BT /F2 19 Tf 46 750 Td",
            f"({pdf_string(safe_title)}) Tj ET",
            "0.35 0.38 0.45 rg",
            "BT /F1 8 Tf 46 731 Td",
            f"(DataLeakGuard-CV | Evidence-led ML assurance | Generated: {pdf_string(generated_at)}) Tj ET",
            "0.82 0.84 0.89 RG 46 720 m 566 720 l S",
        ]
        y = 700
        for label, value, is_heading in page_rows_for_page:
            if is_heading:
                commands.extend([
                    "0.318 0.271 0.804 rg",
                    f"BT /F2 11 Tf 46 {y} Td ({pdf_string(label)}) Tj ET",
                ])
                y -= 18
                continue
            commands.extend([
                "0.12 0.15 0.22 rg",
                f"BT /F2 7.5 Tf 48 {y} Td ({label}) Tj ET",
                "0.18 0.21 0.28 rg",
                f"BT /F1 7.5 Tf 222 {y} Td ({value}) Tj ET",
                "0.91 0.92 0.95 RG 46 " + str(y - 4) + " m 566 " + str(y - 4) + " l S",
            ])
            y -= 13
        commands.extend([
            "0.82 0.84 0.89 RG 46 42 m 566 42 l S",
            "0.35 0.38 0.45 rg",
            f"BT /F1 8 Tf 46 27 Td (Historical snapshot; not a certification or guarantee of absence of leakage.) Tj ET",
            f"BT /F1 8 Tf 520 27 Td (Page {page_number} of {len(pages)}) Tj ET",
        ])
        stream = "\n".join(commands).encode("latin-1", "replace")
        objects.append(
            b"<< /Length " + str(len(stream)).encode("ascii")
            + b" >>\nstream\n" + stream + b"\nendstream"
        )
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")

    output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for object_id, obj in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{object_id} 0 obj\n".encode("ascii"))
        output.extend(obj)
        output.extend(b"\nendobj\n")
    xref_offset = len(output)
    output.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    return bytes(output)
