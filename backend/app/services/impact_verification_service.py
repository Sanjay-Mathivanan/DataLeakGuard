"""Bounded, isolated leakage verification for a selected repair artifact."""

from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.dataset_service import get_dataset_file_path, verify_dataset_integrity
from app.db import models
from app.db.base import Base
from app.services.leakage_detection_service import (
    detect_composite_entity_overlap,
    detect_entity_overlap,
    detect_exact_duplicates,
    detect_target_leakage,
    detect_temporal_leakage,
    detect_train_test_contamination,
)
from app.services.remediation_service import (
    _load_parent_identity_rows,
    _source_row_identity,
)
from app.utils.file_storage import PROCESSED_DIR, compute_file_sha256

MAX_ARTIFACT_BYTES = 32 * 1024 * 1024
MAX_ARTIFACT_ROWS = 500_000


def _canonical_digest(value: Any) -> str:
    encoded = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _finding_identity(
    finding: dict[str, Any],
    detector_configuration: str,
    record_ids: list[str] | None,
) -> str | None:
    """Build evidence-semantic identities; never use database IDs or row offsets."""
    detector = finding.get("finding_type")
    evidence = finding.get("evidence")
    if not isinstance(evidence, dict):
        return None

    def mapped_positions(raw_positions: Any) -> list[str] | None:
        if (
            record_ids is None
            or not isinstance(raw_positions, list)
            or not raw_positions
            or any(type(position) is not int or not 0 <= position < len(record_ids)
                   for position in raw_positions)
        ):
            return None
        identities = [record_ids[position] for position in raw_positions]
        return sorted(set(identities)) if len(set(identities)) == len(identities) else None

    semantic: dict[str, Any]
    if detector == "exact_duplicate":
        identities = mapped_positions(evidence.get("row_indices"))
        if identities is None or len(identities) < 2:
            return None
        semantic = {"kind": "duplicate_record_group", "record_ids": identities}
    elif detector == "entity_overlap":
        columns = evidence.get("entity_columns")
        values = evidence.get("entity_values")
        if not isinstance(columns, list) or not columns or not isinstance(values, dict):
            column = evidence.get("entity_column")
            value = evidence.get("entity_value")
            columns = [column] if isinstance(column, str) else None
            values = {column: value} if isinstance(column, str) else None
        if (
            not isinstance(columns, list) or not columns
            or not isinstance(values, dict)
            or any(not isinstance(column, str) for column in columns)
            or set(columns) != set(values)
        ):
            return None
        semantic = {
            "kind": "configured_entity",
            "entity_key": _canonical_digest({
                "columns": columns,
                "values": [values[column] for column in columns],
            }),
        }
    elif detector == "train_test_contamination":
        row_map = evidence.get("row_indices")
        if not isinstance(row_map, dict) or not row_map:
            return None
        partitioned_ids = {}
        for partition, positions in row_map.items():
            identities = mapped_positions(positions)
            if identities is None:
                return None
            partitioned_ids[str(partition)] = identities
        semantic = {
            "kind": "cross_partition_record_group",
            "partitioned_record_ids": partitioned_ids,
            "matching_fields": evidence.get("matching_fields"),
            "detection": evidence.get("detection"),
        }
    elif detector == "temporal_leakage":
        identities = mapped_positions(evidence.get("affected_row_indices"))
        if identities is None:
            return None
        semantic = {
            "kind": "temporal_violation",
            "record_ids": identities,
            "earlier_split": evidence.get("earlier_split"),
            "later_split": evidence.get("later_split"),
            "time_column": evidence.get("time_column"),
            "split_column": evidence.get("split_column"),
        }
    elif detector == "target_leakage":
        feature = evidence.get("feature_column")
        target = evidence.get("target_column")
        detection = evidence.get("detection")
        classification = evidence.get("classification")
        if not all(isinstance(value, str) and value for value in (feature, target, detection)):
            return None
        semantic = {
            "kind": "target_feature_relationship",
            "feature_column": feature,
            "target_column": target,
            "detection": detection,
            "classification": classification,
        }
        mismatch_positions = evidence.get("mismatch_row_indices")
        if mismatch_positions is not None:
            identities = mapped_positions(mismatch_positions)
            if identities is None:
                return None
            semantic["mismatch_record_ids"] = identities
    else:
        return None
    return _canonical_digest({
        "schema_version": "detector_finding_identity_v1",
        "detector": detector,
        "configuration_sha256": detector_configuration,
        "semantic_evidence": semantic,
    })


def _read_artifact(path: Path, file_format: str) -> pd.DataFrame:
    if not path.is_file():
        raise HTTPException(status_code=409, detail="Selected verification artifact is unavailable.")
    if path.stat().st_size > MAX_ARTIFACT_BYTES:
        raise HTTPException(status_code=413, detail="Verification artifact exceeds the 32 MiB limit.")
    try:
        if file_format.upper() == "CSV":
            frame = pd.read_csv(path, nrows=MAX_ARTIFACT_ROWS + 1)
        elif file_format.upper() == "XLSX":
            frame = pd.read_excel(path, nrows=MAX_ARTIFACT_ROWS + 1)
        else:
            raise HTTPException(status_code=409, detail="Leakage verification supports CSV/XLSX only.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=409, detail="Verification artifact could not be parsed.") from None
    if len(frame) > MAX_ARTIFACT_ROWS:
        raise HTTPException(status_code=413, detail="Verification artifact exceeds the 500,000-row limit.")
    return frame


def _scan_in_isolated_store(
    dataset: models.Dataset,
    frame: pd.DataFrame,
    configuration: dict[str, Any],
    record_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Run the production detector implementations without writing user findings."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    session = Session()
    try:
        # Detector services intentionally query a Dataset row. Seed only the
        # minimal FK principal in this private in-memory database; no user or
        # finding data is copied from the application database.
        isolated_owner = None
        if dataset.owner_user_id:
            isolated_owner = models.User(
                id=dataset.owner_user_id,
                email=f"isolated-{dataset.id}@verification.invalid",
                display_name="Isolated verification owner",
                password_hash="not-authenticatable",
            )
            session.add(isolated_owner)
            session.flush()
        isolated_dataset = models.Dataset(
            id=dataset.id,
            name="isolated verification",
            type=dataset.type or "tabular",
            format=dataset.format,
            sample_count=len(frame),
            feature_count=len(frame.columns),
            status="verification",
            storage_filename="isolated.csv",
            file_sha256=dataset.file_sha256,
            profile=dataset.profile if isinstance(dataset.profile, dict) else {},
        )
        session.add(isolated_dataset)
        session.commit()

        findings: list[dict[str, Any]] = []
        applicability: dict[str, str] = {"exact_duplicate": "applicable"}
        split_column = configuration.get("split_column")
        target_column = configuration.get("target_column")
        time_column = configuration.get("time_column")
        temporal_objective = configuration.get("temporal_objective")
        entity_columns = configuration.get("entity_columns")
        if not isinstance(entity_columns, list):
            entity = configuration.get("entity_column")
            entity_columns = [entity] if isinstance(entity, str) and entity else []
        entity_columns = [
            value for value in entity_columns
            if isinstance(value, str) and value in frame.columns
        ]
        exclusions = configuration.get("duplicate_exclusion_columns")
        exclusions = exclusions if isinstance(exclusions, list) else []
        exclusions = [value for value in exclusions if isinstance(value, str)]
        if isinstance(split_column, str) and split_column in frame.columns:
            exclusions.append(split_column)
        duplicate_columns = [
            str(column) for column in frame.columns
            if column not in set(exclusions)
        ]
        detector_configurations: dict[str, Any] = {
            "exact_duplicate": {"columns": duplicate_columns},
        }
        findings.extend(
            detect_exact_duplicates(
                dataset.id, session, exclude_columns=list(dict.fromkeys(exclusions)),
                analysis_frame=frame,
            )["findings"]
        )
        if isinstance(target_column, str) and target_column in frame.columns:
            findings.extend(
                detect_target_leakage(dataset.id, session, target_column, analysis_frame=frame)
            )
            applicability["target_leakage"] = "applicable"
        elif target_column:
            applicability["target_leakage"] = "target_column_absent"
        if isinstance(target_column, str) and target_column in frame.columns:
            detector_configurations["target_leakage"] = {"target_column": target_column}
        if (
            isinstance(time_column, str) and isinstance(split_column, str)
            and temporal_objective == "future_prediction"
            and time_column in frame.columns and split_column in frame.columns
        ):
            findings.extend(
                detect_temporal_leakage(
                    dataset.id, session, time_column, split_column, analysis_frame=frame
                )
            )
            applicability["temporal_leakage"] = "applicable"
            detector_configurations["temporal_leakage"] = {
                "time_column": time_column,
                "split_column": split_column,
                "objective": temporal_objective,
            }
        elif time_column or temporal_objective == "future_prediction":
            applicability["temporal_leakage"] = "required_configuration_or_columns_unavailable"
        if entity_columns and isinstance(split_column, str) and split_column in frame.columns:
            findings.extend(
                (
                    detect_entity_overlap(
                        dataset.id, session, entity_columns[0], split_column,
                        analysis_frame=frame,
                    )
                    if len(entity_columns) == 1
                    else detect_composite_entity_overlap(
                        dataset.id, session, entity_columns, split_column,
                        analysis_frame=frame,
                    )
                )
            )
            applicability["entity_overlap"] = "applicable"
            detector_configurations["entity_overlap"] = {
                "entity_columns": entity_columns,
                "split_column": split_column,
            }
        elif entity_columns or split_column:
            applicability["entity_overlap"] = "entity_or_partition_column_unavailable"
        matching_columns = configuration.get("contamination_key_columns")
        matching_columns = matching_columns if isinstance(matching_columns, list) else []
        if isinstance(split_column, str) and split_column in frame.columns:
            effective_matching_columns = (
                list(matching_columns)
                if matching_columns
                else [str(column) for column in frame.columns if column != split_column]
            )
            detector_configurations["train_test_contamination"] = {
                "split_column": split_column,
                "matching_columns": effective_matching_columns,
            }
            findings.extend(
                detect_train_test_contamination(
                    dataset.id, session, split_column, analysis_frame=frame,
                    matching_columns=matching_columns,
                )
            )
            applicability["train_test_contamination"] = "applicable"
        elif split_column:
            applicability["train_test_contamination"] = "partition_column_absent"
        by_detector: dict[str, int] = {}
        by_severity: dict[str, int] = {}
        for finding in findings:
            detector = str(finding.get("finding_type", "unknown"))
            severity = str(finding.get("severity", "unknown")).lower()
            by_detector[detector] = by_detector.get(detector, 0) + 1
            by_severity[severity] = by_severity.get(severity, 0) + 1
        identities_by_detector: dict[str, list[str]] = {}
        unmatched_identity_count: dict[str, int] = {}
        for finding in findings:
            detector = str(finding.get("finding_type", "unknown"))
            configuration_digest = detector_configurations.get(detector)
            if configuration_digest is None:
                unmatched_identity_count[detector] = unmatched_identity_count.get(detector, 0) + 1
                continue
            identity = _finding_identity(finding, hashlib.sha256(json.dumps(
                configuration_digest,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")).hexdigest(), record_ids)
            if identity is None:
                unmatched_identity_count[detector] = unmatched_identity_count.get(detector, 0) + 1
            else:
                identities_by_detector.setdefault(detector, []).append(identity)
        return {
            "total": len(findings),
            "high_severity": by_severity.get("high", 0),
            "by_detector": dict(sorted(by_detector.items())),
            "by_severity": dict(sorted(by_severity.items())),
            "applicability": applicability,
            "identity_mapping_available": record_ids is not None,
            "finding_identities": {
                detector: sorted(values)
                for detector, values in sorted(identities_by_detector.items())
            },
            "unmatched_finding_identity_count": dict(sorted(unmatched_identity_count.items())),
            "configuration_identity": {
                name: hashlib.sha256(json.dumps(
                    value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                ).encode("utf-8")).hexdigest()
                for name, value in detector_configurations.items()
            },
        }
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


def verify_selected_artifact(
    db,
    dataset: models.Dataset,
    operation: models.RepairRecord,
) -> dict[str, Any]:
    """Verify the exact selected output and persist aggregate evidence separately."""
    if operation.dataset_id != dataset.id or str(operation.status).lower() != "completed":
        raise HTTPException(status_code=404, detail="Selected repair operation was not found.")
    if not verify_dataset_integrity(dataset):
        raise HTTPException(status_code=409, detail="Registered original artifact integrity verification failed.")
    if not operation.output_filename or not operation.output_file_sha256:
        raise HTTPException(status_code=409, detail="Selected repaired artifact identity is incomplete.")

    # impact_analysis is the authoritative bounded lineage validator. It rejects
    # cycles, missing ancestors, invalid hashes, and cross-branch substitution.
    from app.services.workflow_service import impact_analysis, impact_metrics

    analysis = impact_analysis(db, dataset.id, repair_operation_id=operation.id)
    if analysis["selected_repaired_artifact"].get("status") != "verified":
        raise HTTPException(status_code=409, detail="Selected repair lineage was not verified.")

    root = PROCESSED_DIR.resolve()
    output_path = (root / operation.output_filename).resolve()
    try:
        output_path.relative_to(root)
    except ValueError:
        raise HTTPException(status_code=409, detail="Selected artifact reference is invalid.") from None
    if not output_path.is_file() or not hmac_compare(
        compute_file_sha256(output_path), operation.output_file_sha256
    ):
        raise HTTPException(status_code=409, detail="Selected repaired artifact hash verification failed.")
    original_path = Path(get_dataset_file_path(dataset)).resolve()
    before = _read_artifact(original_path, dataset.format)
    after = _read_artifact(output_path, dataset.format)
    profile = dataset.profile if isinstance(dataset.profile, dict) else {}
    configuration = profile.get("analysis_columns")
    if not isinstance(configuration, dict) or configuration.get("configuration_confirmed") is not True:
        raise HTTPException(
            status_code=409,
            detail="A confirmed persisted detector configuration is required for comparable verification.",
        )
    config_bytes = json.dumps(
        configuration, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    configuration_digest = hashlib.sha256(config_bytes).hexdigest()

    before_ids = [
        _source_row_identity(str(dataset.file_sha256), ordinal)
        for ordinal in range(len(before))
    ]
    after_ids, identity_reason, _, _ = _load_parent_identity_rows(
        db=db,
        dataset=dataset,
        source_operation_id=operation.id,
        source_hash=str(operation.output_file_sha256),
        row_count=len(after),
    )
    before_counts = _scan_in_isolated_store(
        dataset, before, configuration, record_ids=before_ids
    )
    after_counts = _scan_in_isolated_store(
        dataset, after, configuration, record_ids=after_ids
    )
    comparable_detectors = sorted(
        detector
        for detector in set(before_counts["applicability"]) & set(after_counts["applicability"])
        if before_counts["applicability"][detector] == "applicable"
        and after_counts["applicability"][detector] == "applicable"
        and before_counts["configuration_identity"].get(detector)
        == after_counts["configuration_identity"].get(detector)
    )
    detector_changes = {
        detector: {
            "before": int(before_counts["by_detector"].get(detector, 0)),
            "after": int(after_counts["by_detector"].get(detector, 0)),
            "change": int(after_counts["by_detector"].get(detector, 0))
            - int(before_counts["by_detector"].get(detector, 0)),
        }
        for detector in comparable_detectors
    }
    detector_finding_matches: dict[str, dict[str, Any]] = {}
    total_resolved = total_residual_matched = total_new = 0
    total_unmatched_before = total_unmatched_after = 0
    complete_identity_detectors = 0
    all_detectors = sorted(
        set(before_counts["applicability"])
        | set(after_counts["applicability"])
        | set(before_counts["by_detector"])
        | set(after_counts["by_detector"])
    )
    for detector in comparable_detectors:
        before_identities = before_counts["finding_identities"].get(detector, [])
        after_identities = after_counts["finding_identities"].get(detector, [])
        before_unmatched = int(before_counts["unmatched_finding_identity_count"].get(detector, 0))
        after_unmatched = int(after_counts["unmatched_finding_identity_count"].get(detector, 0))
        duplicate_identity = (
            len(set(before_identities)) != len(before_identities)
            or len(set(after_identities)) != len(after_identities)
        )
        identity_complete = (
            before_counts["identity_mapping_available"]
            and after_counts["identity_mapping_available"]
            and before_unmatched == 0
            and after_unmatched == 0
            and not duplicate_identity
            and len(before_identities) == int(before_counts["by_detector"].get(detector, 0))
            and len(after_identities) == int(after_counts["by_detector"].get(detector, 0))
        )
        if identity_complete:
            before_set, after_set = set(before_identities), set(after_identities)
            resolved = len(before_set - after_set)
            residual = len(before_set & after_set)
            introduced = len(after_set - before_set)
            total_resolved += resolved
            total_residual_matched += residual
            total_new += introduced
            complete_identity_detectors += 1
        else:
            resolved = residual = introduced = None
        total_unmatched_before += before_unmatched
        total_unmatched_after += after_unmatched
        detector_finding_matches[detector] = {
            "status": "measured" if identity_complete else "partially_available",
            "initial_findings": int(before_counts["by_detector"].get(detector, 0)),
            "residual_scan_findings": int(after_counts["by_detector"].get(detector, 0)),
            "verified_resolved_findings": resolved,
            "residual_matched_findings": residual,
            "newly_introduced_findings": introduced,
            "unmatched_initial_findings": before_unmatched,
            "unmatched_after_findings": after_unmatched,
            "identity_scheme": "detector_semantics_plus_original_record_identity_v1",
            "reason": None if identity_complete else (
                "At least one detector finding lacks a unique supported semantic identity."
                if after_ids is not None else identity_reason
            ),
        }
    detector_evidence = {}
    for detector in all_detectors:
        before_applicability = before_counts["applicability"].get(detector, "unavailable")
        after_applicability = after_counts["applicability"].get(detector, "unavailable")
        scan_before_measured = before_applicability == "applicable"
        scan_after_measured = after_applicability == "applicable"
        matching = detector_finding_matches.get(detector)
        if detector in comparable_detectors:
            comparison_status = "comparable"
            comparison_reason = None
        elif not scan_before_measured or not scan_after_measured:
            comparison_status = "not_applicable"
            comparison_reason = (
                f"Original applicability: {before_applicability}; "
                f"repaired applicability: {after_applicability}."
            )
        else:
            comparison_status = "not_compared"
            comparison_reason = (
                "Effective detector configuration differs between the verified artifacts."
            )
        detector_evidence[detector] = {
            "detector": detector,
            "execution_status": "completed",
            "applicability": {
                "original": before_applicability,
                "repaired": after_applicability,
            },
            "original_scan_count": {
                "value": int(before_counts["by_detector"].get(detector, 0))
                if scan_before_measured else None,
                "status": "measured" if scan_before_measured else (
                    "not_applicable" if before_applicability not in {"unavailable", "applicable"}
                    else "unavailable"
                ),
                "reason": None if scan_before_measured else before_applicability,
            },
            "repaired_scan_count": {
                "value": int(after_counts["by_detector"].get(detector, 0))
                if scan_after_measured else None,
                "status": "measured" if scan_after_measured else (
                    "not_applicable" if after_applicability not in {"unavailable", "applicable"}
                    else "unavailable"
                ),
                "reason": None if scan_after_measured else after_applicability,
            },
            "comparison": {
                "status": comparison_status,
                "reason": comparison_reason,
            },
            "identity_matching": {
                "status": matching.get("status", "unavailable")
                if isinstance(matching, dict) else "unavailable",
                "verified_resolved_findings": (
                    matching.get("verified_resolved_findings")
                    if isinstance(matching, dict) else None
                ),
                "matched_residual_findings": (
                    matching.get("residual_matched_findings")
                    if isinstance(matching, dict) else None
                ),
                "newly_introduced_findings": (
                    matching.get("newly_introduced_findings")
                    if isinstance(matching, dict) else None
                ),
                "unmatched_original_findings": (
                    matching.get("unmatched_initial_findings")
                    if isinstance(matching, dict) else None
                ),
                "unmatched_repaired_findings": (
                    matching.get("unmatched_after_findings")
                    if isinstance(matching, dict) else None
                ),
                "reason": matching.get("reason") if isinstance(matching, dict) else (
                    "Finding identities were not compared for this detector."
                ),
            },
        }
    comparable_before = sum(before_counts["by_detector"].get(name, 0) for name in comparable_detectors)
    comparable_after = sum(after_counts["by_detector"].get(name, 0) for name in comparable_detectors)
    reduction_rate = (
        (comparable_before - comparable_after) / comparable_before
        if comparable_before else None
    )
    all_comparable_identities_complete = (
        bool(comparable_detectors)
        and complete_identity_detectors == len(comparable_detectors)
    )
    evidence = {
        "schema_version": "1.0",
        "kind": "artifact_leakage_verification",
        "dataset_id": dataset.id,
        "original_sha256": dataset.file_sha256,
        "repair_operation_id": operation.id,
        "repaired_sha256": operation.output_file_sha256,
        "lineage_operation_ids": analysis["repair_lineage"]["operation_ids"],
        "configuration_sha256": configuration_digest,
        "execution_status": "completed",
        "before": before_counts,
        "after": after_counts,
        "detector_changes": detector_changes,
        "comparable_detector_types": comparable_detectors,
        "comparable_findings_before": comparable_before,
        "comparable_findings_after": comparable_after,
        "detector_applicability_before": before_counts["applicability"],
        "detector_applicability_after": after_counts["applicability"],
        "comparable_net_finding_reduction_rate": reduction_rate,
        "detector_finding_matches": detector_finding_matches,
        "detectors": detector_evidence,
        "verified_resolved_findings": {
            "value": total_resolved if complete_identity_detectors else None,
            "status": (
                "measured" if all_comparable_identities_complete
                else "partially_measured" if complete_identity_detectors
                else "unavailable"
            ),
            "identity_complete_detector_count": complete_identity_detectors,
            "comparable_detector_count": len(comparable_detectors),
            "reason": (
                None if all_comparable_identities_complete
                else "No detector has a complete comparable identity match."
                if not complete_identity_detectors
                else "Only detector findings with unique supported semantic identities are included."
            ),
        },
        "residual_matched_findings": {
            "value": total_residual_matched if complete_identity_detectors else None,
            "status": (
                "measured" if all_comparable_identities_complete
                else "partially_measured" if complete_identity_detectors
                else "unavailable"
            ),
            "unmatched_after_scan_findings": total_unmatched_after,
        },
        "residual_findings": after_counts["total"],
        "newly_introduced_findings": {
            "value": total_new if complete_identity_detectors else None,
            "status": (
                "measured" if all_comparable_identities_complete
                else "partially_measured" if complete_identity_detectors
                else "unavailable"
            ),
            "unmatched_after_scan_findings": total_unmatched_after,
            "reason": (
                None if all_comparable_identities_complete
                else "No detector has a complete comparable identity match."
                if not complete_identity_detectors
                else "Only detector findings with unique supported semantic identities are included."
            ),
        },
        "completed_at": pd.Timestamp.now(tz="UTC").isoformat(),
    }
    record = models.ImpactMetric(
        owner_user_id=dataset.owner_user_id,
        dataset_id=dataset.id,
        metrics_json={
            **impact_metrics(db, dataset.id),
            "analysis_verification": evidence,
        },
    )
    db.add(record)
    db.commit()
    return evidence


def hmac_compare(left: str, right: str) -> bool:
    import hmac

    return hmac.compare_digest(str(left), str(right))
