import hashlib
import json
import os
import re
from decimal import Decimal, InvalidOperation
import pandas as pd
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from typing import Optional, List
from app.db import models, leakage_models
from app.utils.file_storage import ORIGINAL_DIR
from app.utils.row_hashing import hash_row
from app.services.partition_utils import normalize_partition_label
from app.services.temporal_analysis_service import evaluate_temporal_partitions


_NEAR_EXACT_TARGET_MATCH_RATE = 0.98
_NEAR_EXACT_TARGET_MIN_ROWS = 20
_NUMERIC_TEXT_PATTERN = re.compile(
    r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$"
)


def _canonical_target_value(value: object) -> str | None:
    """Compare numeric copies consistently while preserving categorical text."""
    if value is None:
        return None
    try:
        if bool(pd.isna(value)):
            return None
    except (TypeError, ValueError):
        pass
    text = str(value).strip()
    if not text:
        return None
    if _NUMERIC_TEXT_PATTERN.fullmatch(text):
        # Preserve zero-padded categorical tokens (for example, "001").
        unsigned = text.lstrip("+-")
        integer_part = re.split(r"[.eE]", unsigned, maxsplit=1)[0]
        if len(integer_part) > 1 and integer_part.startswith("0"):
            return f"text:{text}"
        try:
            number = Decimal(text)
        except InvalidOperation:
            number = None
        if number is not None and number.is_finite():
            return f"number:{format(number.normalize(), 'f')}"
    return f"text:{text}"


def analyze_target_leakage_features(
    frame: pd.DataFrame,
    target_column: str,
) -> dict:
    """Return reusable target/feature evidence without persisting findings."""
    if target_column not in frame.columns:
        raise ValueError(f"Target column '{target_column}' is not present")

    target_raw = frame[target_column]
    target_strings = target_raw.astype("string").str.strip()
    target_valid = target_raw.notna() & target_strings.ne("").fillna(False)
    target_canonical = target_raw.map(_canonical_target_value)
    missing_target_rows = int((~target_valid).sum())
    candidates: list[dict] = []
    source_position_by_index = {
        index: position for position, index in enumerate(frame.index)
    }

    for column in frame.columns:
        if column == target_column:
            continue
        feature_raw = frame[column]
        feature_strings = feature_raw.astype("string").str.strip()
        valid_pairs = (
            feature_raw.notna()
            & feature_strings.ne("").fillna(False)
            & target_valid
        )
        if not bool(valid_pairs.any()):
            continue

        feature_values = feature_strings[valid_pairs]
        target_values = target_strings[valid_pairs]
        feature_canonical = feature_raw[valid_pairs].map(_canonical_target_value)
        target_canonical_values = target_canonical[valid_pairs]
        rows_evaluated = int(valid_pairs.sum())
        matching_positions = [
            index
            for index, feature_value, target_value in zip(
                feature_values.index,
                feature_canonical.tolist(),
                target_canonical_values.tolist(),
            )
            if feature_value is not None and feature_value == target_value
        ]
        matching_count = len(matching_positions)

        # Test exact copies before cardinality checks so constant targets and
        # exact regression copies are not silently excluded.
        if rows_evaluated >= 2 and matching_count == rows_evaluated:
            candidates.append(
                {
                    "severity": "high",
                    "description": (
                        f"Feature column '{column}' exactly duplicates the target "
                        f"column '{target_column}'."
                    ),
                    "evidence": {
                        "target_column": target_column,
                        "feature_column": column,
                        "detection": "exact_target_duplicate",
                        "classification": "confirmed_exact_copy",
                        "evidence_strength": "confirmed",
                        "reason": (
                            "Every valid feature value exactly matches its target value."
                        ),
                        "matching_rows": matching_count,
                        "total_valid_rows": rows_evaluated,
                    },
                }
            )
            continue

        match_rate = matching_count / rows_evaluated if rows_evaluated else 0.0
        if (
            rows_evaluated >= _NEAR_EXACT_TARGET_MIN_ROWS
            and match_rate >= _NEAR_EXACT_TARGET_MATCH_RATE
            and feature_values.nunique() > 1
            and target_values.nunique() > 1
        ):
            mismatch_positions = [
                source_position_by_index[index]
                for index, feature_value, target_value in zip(
                    feature_values.index,
                    feature_canonical.tolist(),
                    target_canonical_values.tolist(),
                )
                if feature_value is None or feature_value != target_value
            ]
            candidates.append(
                {
                    "severity": "medium",
                    "description": (
                        f"Feature column '{column}' matches target '{target_column}' "
                        "on nearly all comparable rows; confirm its provenance "
                        "before using or excluding it."
                    ),
                    "evidence": {
                        "target_column": target_column,
                        "feature_column": column,
                        "detection": "near_exact_target_copy",
                        "classification": "suspected_near_exact_copy",
                        "evidence_strength": "suspected",
                        "reason": (
                            "A high per-row value agreement is evidence of a possible "
                            "target copy, but the observed mismatches prevent an exact-copy claim."
                        ),
                        "matching_rows": matching_count,
                        "total_valid_rows": rows_evaluated,
                        "match_rate": match_rate,
                        "mismatch_row_indices": mismatch_positions,
                    },
                }
            )
            continue

        if feature_values.nunique() <= 1 or target_values.nunique() <= 1:
            continue

        mapping: dict[str, str] = {}
        consistent = True
        for feature_value, target_value in zip(
            feature_values.tolist(), target_values.tolist()
        ):
            feature_key = str(feature_value)
            target_value_string = str(target_value)
            if (
                feature_key in mapping
                and mapping[feature_key] != target_value_string
            ):
                consistent = False
                break
            mapping[feature_key] = target_value_string
        if not consistent or len(mapping) < 2:
            continue

        unique_feature_values = set(mapping)
        unique_target_values = set(mapping.values())
        if len(unique_target_values) < 2:
            continue
        feature_cardinality_ratio = (
            len(unique_feature_values) / max(1, len(feature_values))
        )
        # High-cardinality one-way associations often identify rows rather
        # than reveal a reusable target mapping.
        if (
            len(unique_feature_values) >= 5
            and len(unique_feature_values) > len(unique_target_values)
            and feature_cardinality_ratio >= 0.8
        ):
            continue

        reverse_mapping: dict[str, str] = {}
        bijective = True
        for feature_value, target_value in mapping.items():
            if (
                target_value in reverse_mapping
                and reverse_mapping[target_value] != feature_value
            ):
                bijective = False
                break
            reverse_mapping[target_value] = feature_value
        reversible = (
            bijective and len(unique_feature_values) == len(unique_target_values)
        )
        mapping_digest = hashlib.sha256(
            json.dumps(
                sorted(mapping.items()),
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()
        evidence = {
            "target_column": target_column,
            "feature_column": column,
            "detection": "deterministic_feature_target_mapping",
            "classification": (
                "confirmed_reversible_encoding"
                if reversible
                else "suspected_deterministic_association"
            ),
            "evidence_strength": "confirmed" if reversible else "suspected",
            "reason": (
                "Each feature value maps consistently and bijectively to one target value."
                if reversible
                else (
                    "Feature values map consistently to target values, but the mapping "
                    "is not one-to-one. Review data provenance and prediction-time "
                    "availability before treating it as leakage."
                )
            ),
            "unique_feature_values": len(unique_feature_values),
            "feature_cardinality_ratio": feature_cardinality_ratio,
            "unique_target_values": len(unique_target_values),
            "rows_evaluated": rows_evaluated,
            "mapping_digest": mapping_digest,
        }
        if len(mapping) <= 100:
            evidence["mapping"] = dict(mapping)
        else:
            evidence["mapping_sample"] = dict(sorted(mapping.items())[:20])
        description = (
            f"Feature column '{column}' is a reversible encoding of target "
            f"'{target_column}'."
            if reversible
            else (
                f"Feature column '{column}' has a deterministic association with "
                f"target '{target_column}'; review its provenance and availability "
                "at prediction time."
            )
        )
        candidates.append(
            {
                "severity": "high" if reversible else "medium",
                "description": description,
                "evidence": evidence,
            }
        )

    return {
        "candidates": candidates,
        "missing_target_rows": missing_target_rows,
        "valid_target_rows": int(target_valid.sum()),
    }


def _load_analysis_frame(
    dataset: models.Dataset,
    supplied_frame: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Use an explicitly supplied analysis frame or load the registered original."""
    if supplied_frame is not None:
        if not isinstance(supplied_frame, pd.DataFrame):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Analysis frame must be a pandas DataFrame",
            )
        return supplied_frame.copy()

    storage_path = ORIGINAL_DIR / dataset.storage_filename
    if not os.path.exists(storage_path):
        raise HTTPException(status_code=404, detail="Stored file not found")
    try:
        if dataset.format.upper() == "CSV":
            return pd.read_csv(storage_path, dtype=str)
        if dataset.format.upper() == "XLSX":
            return pd.read_excel(storage_path, dtype=str)
        raise HTTPException(status_code=400, detail="Unsupported file format")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to read file: {str(exc)}")


def detect_exact_duplicates(
    dataset_id: str,
    db: Session,
    exclude_columns: Optional[List[str]] = None,
    analysis_frame: Optional[pd.DataFrame] = None,
):
    """
    Detect exact duplicate rows in a dataset's stored file.
    Returns analysis metadata and creates/updates LeakageFinding records.

    Args:
        dataset_id: The dataset ID
        db: Database session
        exclude_columns: Optional list of column names to exclude from duplicate check
    """
    # Get dataset
    dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    df = _load_analysis_frame(dataset, analysis_frame)


    # Persist the exact columns used to compute each hash. A later repair
    # cannot safely infer this from the dataset's current analysis settings,
    # since the same dataset may have been analyzed with different settings.
    existing_exclusions = list(
        dict.fromkeys(
            column
            for column in (exclude_columns or [])
            if isinstance(column, str) and column in df.columns
        )
    )
    if existing_exclusions:
        df = df.drop(columns=existing_exclusions)

    # Compute hash for each row
    df['_hash'] = df.apply(hash_row, axis=1)


    # Group by hash
    grouped = df.groupby('_hash')

    findings_created = []
    duplicate_groups = 0
    duplicated_rows = 0

    for hash_val, group in grouped:
        group_size = len(group)
        if group_size >= 2:
            duplicate_groups += 1
            duplicated_rows += group_size

            # Evidence
            evidence = {
                "hash": hash_val,
                "duplicate_count": group_size,
                "row_indices": group.index.tolist(),  # zero-based row numbers in the dataframe
                "hash_excluded_columns": existing_exclusions,
            }

            # Check if finding already exists (idempotency). Also recognize
            # legacy evidence without hash_excluded_columns and enrich that
            # same record rather than creating a duplicate or changing its
            # original creation timestamp.
            existing = db.query(leakage_models.LeakageFinding).filter(
                leakage_models.LeakageFinding.dataset_id == dataset_id,
                leakage_models.LeakageFinding.finding_type == "exact_duplicate",
                leakage_models.LeakageFinding.evidence == evidence
            ).first()
            if existing is None:
                candidates = db.query(leakage_models.LeakageFinding).filter(
                    leakage_models.LeakageFinding.dataset_id == dataset_id,
                    leakage_models.LeakageFinding.finding_type == "exact_duplicate",
                ).all()
                for candidate in candidates:
                    candidate_evidence = candidate.evidence
                    if not isinstance(candidate_evidence, dict):
                        continue
                    if any(
                        candidate_evidence.get(key) != evidence[key]
                        for key in ("hash", "duplicate_count", "row_indices")
                    ):
                        continue
                    prior_exclusions = candidate_evidence.get(
                        "hash_excluded_columns"
                    )
                    if prior_exclusions is None:
                        candidate.evidence = {
                            **candidate_evidence,
                            "hash_excluded_columns": existing_exclusions,
                        }
                        existing = candidate
                        break
                    if prior_exclusions == existing_exclusions:
                        existing = candidate
                        break

            if existing:
                # Per requirements: preserve original created_at, do not refresh
                findings_created.append(existing)
            else:
                finding = leakage_models.LeakageFinding(
                    dataset_id=dataset_id,
                    finding_type="exact_duplicate",
                    severity="medium",
                    status="open",
                    description=f"Exact duplicate rows detected: {group_size} rows share identical content.",
                    evidence=evidence
                )
                db.add(finding)
                findings_created.append(finding)

    db.commit()

    # Refresh findings to get IDs etc.
    for f in findings_created:
        db.refresh(f)

    # Build response
    findings_out = []
    for f in findings_created:
        findings_out.append({
            "id": str(f.id),
            "dataset_id": str(f.dataset_id),
            "finding_type": f.finding_type,
            "severity": f.severity,
            "status": f.status,
            "description": f.description,
            "evidence": f.evidence,
            "created_at": f.created_at.isoformat() if f.created_at else None
        })

    return {
        "dataset_id": dataset_id,
        "rows_examined": len(df),
        "duplicate_group_count": duplicate_groups,
        "duplicated_row_count": duplicated_rows,
        "findings": findings_out
    }


def detect_entity_overlap(
    dataset_id: str,
    db: Session,
    entity_column: str | list[str],
    split_column: str,
    analysis_frame: Optional[pd.DataFrame] = None,
) -> list:
    """
    Detect entity overlap in a dataset's stored file.
    Returns a list of finding dicts to be added to the analysis findings.
    """
    # Get dataset
    dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    df = _load_analysis_frame(dataset, analysis_frame)

    if isinstance(entity_column, list):
        normalized_columns = list(dict.fromkeys(
            value.strip()
            for value in entity_column
            if isinstance(value, str) and value.strip()
        ))
        if len(normalized_columns) != len(entity_column) or not normalized_columns:
            raise HTTPException(
                status_code=400,
                detail="Entity columns must be a non-empty list of unique column names",
            )
        if len(normalized_columns) > 1:
            return detect_composite_entity_overlap(
                dataset_id,
                db,
                normalized_columns,
                split_column,
                analysis_frame=df,
            )
        entity_column = normalized_columns[0]

    # Check that entity_column and split_column exist
    if entity_column not in df.columns:
        raise HTTPException(
            status_code=400,
            detail=f"Entity column '{entity_column}' not found in dataset columns"
        )
    if split_column not in df.columns:
        raise HTTPException(
            status_code=400,
            detail=f"Split column '{split_column}' not found in dataset columns"
        )

    # Normalize entity values: strip whitespace, treat null/empty as missing
    entity_series = df[entity_column].astype(str).str.strip()
    # Normalize split values: strip whitespace, lowercase, treat null/empty as missing
    split_series = df[split_column].map(normalize_partition_label)

    # Mask for non-empty entity values and non-empty split values
    non_empty_entity_mask = df[entity_column].notna() & (entity_series != '')
    non_empty_split_mask = df[split_column].notna() & (split_series != '')
    combined_mask = non_empty_entity_mask & non_empty_split_mask

    # We'll only consider rows with non-empty entity and split values
    df_filtered = df[combined_mask].copy()
    entity_series_filtered = entity_series[combined_mask]
    split_series_filtered = split_series[combined_mask]

    # Check if we have any valid entities remaining
    if len(df_filtered) == 0:
        return []

    # List to hold findings (ORM objects) that we will commit and then convert to dicts
    findings_to_commit = []
    # List to hold finding dicts for existing findings (which already have IDs)
    findings_to_return = []

    # Group by entity value
    grouped = df_filtered.groupby(entity_series_filtered)

    # Calculate split sets for each entity
    entity_splits = {}
    for entity_value, group in grouped:
        group_split_series = split_series_filtered[group.index]
        unique_splits = set(group_split_series.tolist())
        entity_splits[entity_value] = {
            "splits": list(unique_splits),
            "split_count": len(unique_splits),
            "row_indices": group.index.tolist()
        }

    # Check for entity overlap: each entity appearing in more than one split
    findings_to_commit = []
    findings_to_return = []

    for entity_value, split_info in entity_splits.items():
        # Check if this entity appears in more than one split
        if split_info["split_count"] > 1:
            # Build evidence for entity overlap
            evidence = {
                "entity_column": entity_column,
                "split_column": split_column,
                "entity_value": entity_value,
                "splits": split_info["splits"],
                "row_indices": {split: [int(idx) for idx in split_info["row_indices"]
                                  if split_series_filtered.loc[idx] == split]
                               for split in split_info["splits"]}
            }

            # Check if a finding with this evidence already exists
            existing = db.query(leakage_models.LeakageFinding).filter(
                leakage_models.LeakageFinding.dataset_id == dataset_id,
                leakage_models.LeakageFinding.finding_type == "entity_overlap",
                leakage_models.LeakageFinding.evidence == evidence
            ).first()

            if existing:
                # Per requirements: preserve original created_at, do not refresh
                db.add(existing)
                # Building finding dict from existing finding
                finding_dict = {
                    "id": str(existing.id),
                    "dataset_id": str(existing.dataset_id),
                    "finding_type": existing.finding_type,
                    "severity": existing.severity,
                    "status": existing.status,
                    "description": existing.description,
                    "evidence": existing.evidence,
                    "created_at": existing.created_at.isoformat() if existing.created_at else None
                }
                findings_to_return.append(finding_dict)
            else:
                # Create new finding
                splits_str = ", ".join(sorted(split_info["splits"]))
                description = f"Entity '{entity_value}' appears in multiple splits: {splits_str}."
                finding = leakage_models.LeakageFinding(
                    dataset_id=dataset_id,
                    finding_type="entity_overlap",
                    severity="high",
                    status="open",
                    description=description,
                    evidence=evidence
                )
                db.add(finding)
                findings_to_commit.append(finding)

    # Commit the new findings
    db.commit()

    # Refresh the new findings to get IDs and other generated values
    for finding in findings_to_commit:
        db.refresh(finding)
        # Build finding dict from new finding
        finding_dict = {
            "id": str(finding.id),
            "dataset_id": str(finding.dataset_id),
            "finding_type": finding.finding_type,
            "severity": finding.severity,
            "status": finding.status,
            "description": finding.description,
            "evidence": finding.evidence,
            "created_at": finding.created_at.isoformat() if finding.created_at else None
        }
        findings_to_return.append(finding_dict)

    return findings_to_return


def detect_composite_entity_overlap(
    dataset_id: str,
    db: Session,
    entity_columns: list[str],
    split_column: str,
    analysis_frame: Optional[pd.DataFrame] = None,
) -> list:
    """Detect overlap by a user-confirmed composite grouping key.

    Rows with any missing/blank key component or missing partition are excluded
    from grouping and their counts are retained in each finding's evidence.
    They are not treated as a successful separation check.
    """
    dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    df = _load_analysis_frame(dataset, analysis_frame)
    if not entity_columns or len(set(entity_columns)) != len(entity_columns):
        raise HTTPException(
            status_code=400,
            detail="Composite entity key must contain unique configured columns",
        )
    missing_columns = [column for column in entity_columns if column not in df.columns]
    if missing_columns:
        raise HTTPException(
            status_code=400,
            detail=f"Entity column(s) not found in dataset columns: {', '.join(missing_columns)}",
        )
    if split_column not in df.columns:
        raise HTTPException(
            status_code=400,
            detail=f"Split column '{split_column}' not found in dataset columns",
        )

    def normalize(value: object) -> str | None:
        if pd.isna(value):
            return None
        text = str(value).strip()
        return text or None

    groups: dict[tuple[str, ...], dict[str, list[int]]] = {}
    missing_key_rows = 0
    missing_split_rows = 0
    for position in range(len(df)):
        components = tuple(normalize(df[column].iloc[position]) for column in entity_columns)
        partition = normalize(df[split_column].iloc[position])
        if any(component is None for component in components):
            missing_key_rows += 1
            continue
        if partition is None:
            missing_split_rows += 1
            continue
        groups.setdefault(components, {}).setdefault(
            normalize_partition_label(partition), []
        ).append(position)

    findings: list[leakage_models.LeakageFinding] = []
    returned: list[dict] = []
    for values, row_map in groups.items():
        if len(row_map) < 2:
            continue
        evidence = {
            "entity_columns": entity_columns,
            "entity_values": dict(zip(entity_columns, values)),
            "split_column": split_column,
            "splits": sorted(row_map),
            "row_indices": {
                split: sorted(positions) for split, positions in sorted(row_map.items())
            },
            "missing_entity_key_row_count": missing_key_rows,
            "missing_split_row_count": missing_split_rows,
            "classification": "composite_entity_group_crosses_partitions",
            "evidence_strength": "direct_partition_membership",
        }
        existing = (
            db.query(leakage_models.LeakageFinding)
            .filter(
                leakage_models.LeakageFinding.dataset_id == dataset_id,
                leakage_models.LeakageFinding.finding_type == "entity_overlap",
                leakage_models.LeakageFinding.evidence == evidence,
            )
            .first()
        )
        if existing:
            # Per requirements: preserve original created_at, do not refresh
            db.add(existing)
            finding = existing
        else:
            finding = leakage_models.LeakageFinding(
                dataset_id=dataset_id,
                finding_type="entity_overlap",
                severity="high",
                status="open",
                description=(
                    "The configured composite entity key from columns "
                    f"{', '.join(entity_columns)} occurs in multiple partitions: "
                    f"{', '.join(sorted(row_map))}."
                ),
                evidence=evidence,
            )
            db.add(finding)
            findings.append(finding)
        if existing:
            returned.append({
                "id": str(finding.id),
                "dataset_id": str(finding.dataset_id),
                "finding_type": finding.finding_type,
                "severity": finding.severity,
                "status": finding.status,
                "description": finding.description,
                "evidence": finding.evidence,
                "created_at": finding.created_at.isoformat() if finding.created_at else None,
            })

    db.commit()
    for finding in findings:
        db.refresh(finding)
        returned.append({
            "id": str(finding.id),
            "dataset_id": str(finding.dataset_id),
            "finding_type": finding.finding_type,
            "severity": finding.severity,
            "status": finding.status,
            "description": finding.description,
            "evidence": finding.evidence,
            "created_at": finding.created_at.isoformat() if finding.created_at else None,
        })
    return returned


def detect_target_leakage(
    dataset_id: str,
    db: Session,
    target_column: str,
    analysis_frame: Optional[pd.DataFrame] = None,
) -> list:
    """Persist exact, near-exact, and deterministic target-feature evidence."""
    dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    df = _load_analysis_frame(dataset, analysis_frame)
    if target_column not in df.columns:
        raise HTTPException(
            status_code=400,
            detail=f"Target column '{target_column}' not found in dataset columns",
        )

    analysis = analyze_target_leakage_features(df, target_column)
    findings_to_commit = []
    findings_to_return = []
    for candidate in analysis["candidates"]:
        evidence = candidate["evidence"]
        existing = db.query(leakage_models.LeakageFinding).filter(
            leakage_models.LeakageFinding.dataset_id == dataset_id,
            leakage_models.LeakageFinding.finding_type == "target_leakage",
            leakage_models.LeakageFinding.evidence == evidence,
        ).first()
        if existing is not None:
            findings_to_return.append(
                {
                    "id": str(existing.id),
                    "dataset_id": str(existing.dataset_id),
                    "finding_type": existing.finding_type,
                    "severity": existing.severity,
                    "status": existing.status,
                    "description": existing.description,
                    "evidence": existing.evidence,
                    "created_at": existing.created_at.isoformat()
                    if existing.created_at
                    else None,
                }
            )
            continue

        finding = leakage_models.LeakageFinding(
            dataset_id=dataset_id,
            finding_type="target_leakage",
            severity=candidate["severity"],
            status="open",
            description=candidate["description"],
            evidence=evidence,
        )
        db.add(finding)
        findings_to_commit.append(finding)

    db.commit()
    for finding in findings_to_commit:
        db.refresh(finding)
        findings_to_return.append(
            {
                "id": str(finding.id),
                "dataset_id": str(finding.dataset_id),
                "finding_type": finding.finding_type,
                "severity": finding.severity,
                "status": finding.status,
                "description": finding.description,
                "evidence": finding.evidence,
                "created_at": finding.created_at.isoformat()
                if finding.created_at
                else None,
            }
        )
    return findings_to_return


def detect_temporal_leakage(
    dataset_id: str,
    db: Session,
    time_column: str,
    split_column: str,
    analysis_frame: Optional[pd.DataFrame] = None,
    temporal_analysis: Optional[dict] = None,
) -> list:
    """Detect chronological overlap using the same UTC parser as profiling."""
    dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    df = _load_analysis_frame(dataset, analysis_frame)
    if time_column not in df.columns:
        raise HTTPException(
            status_code=400,
            detail=f"Time column '{time_column}' not found in dataset columns",
        )
    if split_column not in df.columns:
        raise HTTPException(
            status_code=400,
            detail=f"Split column '{split_column}' not found in dataset columns",
        )

    evaluation = temporal_analysis or evaluate_temporal_partitions(
        df, time_column, split_column
    )
    # Unknown/custom labels are not alphabetically ordered. The API exposes
    # review_required with the reason rather than treating the result as clear.
    if evaluation["ordered_partitions"] is None:
        return []

    findings_to_commit = []
    findings_to_return = []
    for violation in evaluation["violations"]:
        earlier_split = violation["earlier_split"]
        later_split = violation["later_split"]
        evidence = {
            "time_column": time_column,
            "split_column": split_column,
            "detection": "temporal_overlap",
            "classification": "later_partition_starts_before_earlier_partition_ends",
            "evidence_strength": "confirmed",
            "splits": evaluation["splits"],
            "invalid_timestamp_rows": evaluation["invalid_timestamp_rows"],
            "missing_split_rows": evaluation["missing_split_rows"],
            "timestamp_timezone_normalization": "UTC",
            "earlier_split": earlier_split,
            "later_split": later_split,
            "overlap_details": {
                "earlier_max_timestamp": violation["earlier_max_timestamp"],
                "later_min_timestamp": violation["later_min_timestamp"],
            },
            "boundary_overlap": violation["boundary_overlap"],
            "affected_records": violation["affected_records"],
            "affected_row_indices": [
                record["row_index"] for record in violation["affected_records"]
            ],
        }
        existing = db.query(leakage_models.LeakageFinding).filter(
            leakage_models.LeakageFinding.dataset_id == dataset_id,
            leakage_models.LeakageFinding.finding_type == "temporal_leakage",
            leakage_models.LeakageFinding.evidence == evidence,
        ).first()
        if existing is not None:
            findings_to_return.append(
                {
                    "id": str(existing.id),
                    "dataset_id": str(existing.dataset_id),
                    "finding_type": existing.finding_type,
                    "severity": existing.severity,
                    "status": existing.status,
                    "description": existing.description,
                    "evidence": existing.evidence,
                    "created_at": existing.created_at.isoformat()
                    if existing.created_at
                    else None,
                }
            )
            continue

        description = (
            f"Temporal boundary overlap detected between {earlier_split} and "
            f"{later_split} periods."
            if violation["boundary_overlap"]
            else (
                f"Temporal overlap detected between {earlier_split} and "
                f"{later_split} periods: the later period begins before the "
                "earlier period ends."
            )
        )
        finding = leakage_models.LeakageFinding(
            dataset_id=dataset_id,
            finding_type="temporal_leakage",
            severity="high",
            status="open",
            description=description,
            evidence=evidence,
        )
        db.add(finding)
        findings_to_commit.append(finding)

    db.commit()
    for finding in findings_to_commit:
        db.refresh(finding)
        findings_to_return.append(
            {
                "id": str(finding.id),
                "dataset_id": str(finding.dataset_id),
                "finding_type": finding.finding_type,
                "severity": finding.severity,
                "status": finding.status,
                "description": finding.description,
                "evidence": finding.evidence,
                "created_at": finding.created_at.isoformat()
                if finding.created_at
                else None,
            }
        )
    return findings_to_return


def detect_train_test_contamination(
    dataset_id: str,
    db: Session,
    split_column: str,
    analysis_frame: Optional[pd.DataFrame] = None,
    matching_columns: Optional[list[str]] = None,
) -> list:
    """
    Detect train/test contamination in a dataset's stored file.
    Returns a list of finding dicts to be added to the analysis findings.
    """
    # DEBUG: Function entry point
    # Get dataset
    dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    df = _load_analysis_frame(dataset, analysis_frame)

    # Check that split_column exists
    if split_column not in df.columns:
        raise HTTPException(
            status_code=400,
            detail=f"Split column '{split_column}' not found in dataset columns"
        )

    # Normalize split values: strip whitespace, lowercase, treat null/empty as missing
    # First convert to string, but preserve actual null values as None for proper handling
    split_series = df[split_column].copy()
    # Handle actual null/NaN values by keeping them as None, then convert rest to string
    split_series = split_series.map(normalize_partition_label)

    # Mask for non-empty split values (exclude None/null values and empty strings)
    non_empty_split_mask = split_series.notna() & (split_series != '')
    df_filtered = df[non_empty_split_mask].copy()
    split_series_filtered = split_series[non_empty_split_mask]

    # Check if we have any valid split values remaining
    if len(df_filtered) == 0:
        return []

    configured_matching_columns = matching_columns or []
    missing_matching_key_rows = 0
    if configured_matching_columns:
        if (
            len(configured_matching_columns) != len(set(configured_matching_columns))
            or any(
                not isinstance(column, str)
                or column not in df_filtered.columns
                or column == split_column
                for column in configured_matching_columns
            )
        ):
            raise HTTPException(
                status_code=422,
                detail="Contamination matching columns must be unique existing non-split columns",
            )
        missing_key_mask = (
            df_filtered[configured_matching_columns]
            .apply(
                lambda series: (
                    series.isna()
                    | series.astype("string").str.strip().eq("").fillna(False)
                )
            )
            .any(axis=1)
        )
        missing_matching_key_rows = int(missing_key_mask.sum())
        df_filtered = df_filtered.loc[~missing_key_mask].copy()
        split_series_filtered = split_series_filtered.loc[df_filtered.index]
        df_for_hashing = df_filtered[configured_matching_columns]
        column_count = len(configured_matching_columns)
        detection_name = "configured_key_hash_overlap"
        classification = "configured_key_cross_partition_match"
        evidence_strength = "user_configured_key_match"
        classification_reason = (
            "The user-confirmed comparison key has the same canonical value "
            "in distinct partition labels."
        )
    else:
        # Exact-content matching excludes only partition assignment. No column
        # name is treated as a row identifier implicitly; callers must
        # explicitly configure comparison keys when that is their intent.
        df_for_hashing = df_filtered.drop(columns=[split_column])
        column_count = len(df_for_hashing.columns)
        detection_name = "exact_row_hash_overlap"
        classification = "exact_cross_partition_content_match"
        evidence_strength = "confirmed_exact"
        classification_reason = (
            "Identical canonical row content matched across distinct "
            "partition labels using the recorded matching fields."
        )
    if df_for_hashing.shape[1] == 0:
        # There is no content left to compare after excluding the partition.
        return []

    # Compute hashes using the exact configured comparison fields.
    df_filtered['_row_hash'] = df_for_hashing.apply(hash_row, axis=1)

    # Group by row hash
    grouped = df_filtered.groupby('_row_hash')

    # List to hold findings (ORM objects) that we will commit and then convert to dicts
    findings_to_commit = []
    # List to hold finding dicts for existing findings (which already have IDs)
    findings_to_return = []

    # Process each group of rows with the same hash
    for row_hash, group in grouped:
        # Get the split values for this group
        group_split_series = split_series_filtered[group.index]
        unique_splits = set(group_split_series.tolist())
        split_count = len(unique_splits)

        # Create a contamination finding ONLY when:
        # number of distinct splits > 1
        if split_count > 1:
            # Evidence indices are zero-based source dataframe row positions, not
            # positions within a filtered split or hash group. Quarantine applies
            # them to the original dataframe with iloc.
            row_indices_data = {
                split_value: [
                    int(row_index)
                    for row_index, row_split in group_split_series.items()
                    if row_split == split_value
                ]
                for split_value in sorted(unique_splits)
            }

            # Build evidence for train/test contamination
            evidence = {
                "split_column": split_column,
                "detection": detection_name,
                "row_hash": row_hash,
                "splits": [str(s) for s in sorted(unique_splits)],  # Ensure strings
                "row_indices": {str(k): [int(x) for x in v] for k, v in row_indices_data.items()},
                "source_row_positions_by_partition": {
                    str(k): [int(x) for x in v]
                    for k, v in row_indices_data.items()
                },
                "record_references": [
                    {
                        "source_row_position": int(position),
                        "partition": str(partition),
                    }
                    for partition, positions in row_indices_data.items()
                    for position in positions
                ],
                "matching_fields": list(df_for_hashing.columns),
                "matching_field_count": int(len(df_for_hashing.columns)),
                "classification": classification,
                "classification_reason": classification_reason,
                "evidence_strength": evidence_strength,
                "missing_matching_key_row_count": missing_matching_key_rows,
                "column_count": int(column_count)  # Backward-compatible field.
            }

            # Check if a finding with this evidence already exists
            existing = db.query(leakage_models.LeakageFinding).filter(
                leakage_models.LeakageFinding.dataset_id == dataset_id,
                leakage_models.LeakageFinding.finding_type == "train_test_contamination",
                leakage_models.LeakageFinding.evidence == evidence
            ).first()

            if existing:
                # Per requirements: preserve original created_at, do not refresh
                # Building finding dict from existing finding
                finding_dict = {
                    "id": str(existing.id),
                    "dataset_id": str(existing.dataset_id),
                    "finding_type": existing.finding_type,
                    "severity": existing.severity,
                    "status": existing.status,
                    "description": existing.description,
                    "evidence": existing.evidence,
                    "created_at": existing.created_at.isoformat() if existing.created_at else None
                }
                findings_to_return.append(finding_dict)
            else:
                # Create new finding
                if len(unique_splits) == 2:
                    description = f"Exact train/test contamination detected: the same canonical sample appears in {list(unique_splits)[0]} and {list(unique_splits)[1]} splits."
                else:
                    description = f"Exact train/test contamination detected across multiple dataset splits: {', '.join(sorted(unique_splits))}."

                finding = leakage_models.LeakageFinding(
                    dataset_id=dataset_id,
                    finding_type="train_test_contamination",
                    severity="high",
                    status="open",
                    description=description,
                    evidence=evidence
                )
                db.add(finding)
                findings_to_commit.append(finding)

    # Commit the new findings
    db.commit()

    # Refresh the new findings to get IDs and other generated values
    # NOTE: Per requirements, we should NOT refresh created_at during repeated analysis
    # to preserve original created_at. However, we still need to refresh to get the ID
    # for newly created findings. Let's be selective about what we refresh.
    for finding in findings_to_commit:
        db.refresh(finding)
        # Build finding dict from new finding
        finding_dict = {
            "id": str(finding.id),
            "dataset_id": str(finding.dataset_id),
            "finding_type": finding.finding_type,
            "severity": finding.severity,
            "status": finding.status,
            "description": finding.description,
            "evidence": finding.evidence,
            "created_at": finding.created_at.isoformat() if finding.created_at else None
        }
        findings_to_return.append(finding_dict)

    return findings_to_return
