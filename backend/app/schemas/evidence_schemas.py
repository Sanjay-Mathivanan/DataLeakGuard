"""
Evidence Schema Definitions for Leakage Finding Detectors

Each detector type produces evidence with a specific structure. This module
documents the expected schemas and provides validation functions.
"""

from typing import Dict, Any, List, Optional

from pydantic import BaseModel, Field, ValidationError, model_validator


# =============================================================================
# Evidence Schema Documentation (per detector type)
# =============================================================================

EVIDENCE_SCHEMAS = {
    "exact_duplicate": {
        "required": ["hash", "duplicate_count", "row_indices"],
        "optional": ["hash_excluded_columns"],
        "description": "Exact duplicate row groups identified by content hash",
        "fields": {
            "hash": "SHA-256 hash of the duplicate row content (excluding specified columns)",
            "duplicate_count": "Number of rows in this duplicate group",
            "row_indices": "List of zero-based source dataframe row positions for this group",
            "hash_excluded_columns": "List of column names excluded from hash computation"
        }
    },
    "entity_overlap": {
        "required": ["split_column", "splits", "row_indices"],
        "key_fields": ["entity_column or entity_columns"],
        "description": "Entity values appearing in multiple dataset splits",
        "fields": {
            "entity_column": "Name of the entity column (or list for composite keys)",
            "entity_columns": "List of entity column names for composite keys",
            "entity_values": "Dict mapping entity column names to values (composite only)",
            "split_column": "Name of the split column",
            "entity_value": "The entity value that crosses splits (single column)",
            "splits": "List of split names where this entity appears",
            "row_indices": "Dict mapping split names to lists of zero-based row positions",
            "missing_entity_key_row_count": "Rows with missing/blank entity key components",
            "missing_split_row_count": "Rows with missing/blank split values",
            "classification": "Classification of the overlap (e.g., 'composite_entity_group_crosses_partitions')",
            "evidence_strength": "Evidence strength indicator (e.g., 'direct_partition_membership')"
        }
    },
    "target_leakage": {
        "required": ["target_column", "feature_column", "detection"],
        "description": "Target leakage via exact copies, near-exact copies, or deterministic mappings",
        "fields": {
            "target_column": "Name of the target column",
            "feature_column": "Name of the feature column flagged",
            "detection": "Detection type: exact_target_duplicate, near_exact_target_copy, or deterministic_feature_target_mapping",
            "classification": "Classification: confirmed_exact_copy, suspected_near_exact_copy, confirmed_reversible_encoding, or suspected_deterministic_association",
            "evidence_strength": "Evidence strength: 'confirmed' or 'suspected'",
            "reason": "Human-readable explanation of the detection",
            "matching_rows": "Number of comparable rows matching the target",
            "total_valid_rows": "Total non-missing feature/target pairs compared",
            "match_rate": "Per-row agreement for a suspected near-exact copy",
            "mismatch_row_indices": "Zero-based source row positions that do not match",
            "unique_feature_values": "Number of unique feature values (mapping)",
            "unique_target_values": "Number of unique target values (mapping)",
            "feature_cardinality_ratio": "Ratio of unique feature values to total rows (mapping)",
            "rows_evaluated": "Number of rows evaluated (mapping)",
            "mapping_digest": "SHA-256 digest of the feature->target mapping (mapping)",
            "mapping": "Full feature->target mapping dict (if <=100 entries, mapping only)",
            "mapping_sample": "Sample of mapping (first 20 entries if >100, mapping only)"
        }
    },
    "temporal_leakage": {
        "required": ["time_column", "split_column", "detection", "splits"],
        "description": "Temporal overlap between dataset splits",
        "fields": {
            "time_column": "Name of the timestamp column",
            "split_column": "Name of the split column",
            "detection": "Detection type: 'temporal_overlap' or 'boundary_overlap'",
            "classification": "Classification (e.g., 'later_split_starts_before_earlier_split_ends')",
            "evidence_strength": "Evidence strength: 'confirmed'",
            "splits": "Dict with split names as keys, each containing 'min', 'max', 'count', 'valid_count'",
            "invalid_timestamp_rows": "Count of rows with unparseable timestamps",
            "missing_split_rows": "Count of rows with missing split values",
            "timestamp_timezone_normalization": "Timezone normalization applied (e.g., 'UTC')",
            "boundary_overlap": "Boolean flag for boundary overlap (exact timestamp match at boundary)",
            "earlier_split": "Name of the earlier split (when overlap detected)",
            "later_split": "Name of the later split (when overlap detected)",
            "overlap_details": "Details of the overlap including duration/amount",
            "affected_records": "Affected source row positions, partitions, and normalized timestamps",
            "affected_row_indices": "Zero-based source row positions included in temporal evidence",
        }
    },
    "train_test_contamination": {
        "required": ["split_column", "detection", "row_hash", "splits", "row_indices"],
        "optional": ["matching_fields", "matching_field_count"],
        "description": "Identical rows appearing in multiple dataset splits",
        "fields": {
            "split_column": "Name of the split column",
            "detection": "Detection type: 'exact_cross_split_duplicate' or 'exact_cross_partition_duplicate'",
            "classification": "Classification based on split configuration",
            "evidence_strength": "Evidence strength: 'confirmed'",
            "row_hash": "SHA-256 hash of the contaminated row content",
            "splits": "List of split names where this row hash appears",
            "row_indices": "Dict mapping split names to lists of zero-based row positions",
            "matching_fields": "List of column names used for comparison (full row or configured keys)",
            "matching_field_count": "Number of fields used for comparison",
            "source_row_positions_by_partition": "Detailed mapping of source row positions per partition",
            "missing_matching_key_row_count": "Rows excluded due to missing matching key values",
            "column_count": "Total column count (backward-compatible field)"
        }
    }
}


# =============================================================================
# Pydantic Models for Evidence Validation (Optional - for strict validation)
# =============================================================================

class ExactDuplicateEvidence(BaseModel):
    # Earlier persisted evidence used shorter non-SHA values. Keep those
    # readable while validating that the identifier is present.
    hash: str = Field(..., min_length=1)
    duplicate_count: int = Field(..., ge=2)
    row_indices: List[int] = Field(..., min_length=2)
    hash_excluded_columns: List[str] = Field(default_factory=list)


class EntityOverlapEvidence(BaseModel):
    entity_column: Optional[str | List[str]] = None
    entity_columns: Optional[List[str]] = None
    entity_values: Optional[Dict[str, Any]] = None
    entity_value: Optional[str] = None
    split_column: str
    splits: List[str] = Field(..., min_length=2)
    row_indices: Dict[str, List[int]]
    missing_entity_key_row_count: int = Field(default=0, ge=0)
    missing_split_row_count: int = Field(default=0, ge=0)
    classification: Optional[str] = None
    evidence_strength: Optional[str] = None

    @model_validator(mode="after")
    def has_configured_entity_key(self):
        configured = self.entity_columns or self.entity_column
        if not configured:
            raise ValueError("entity_column or entity_columns is required")
        if isinstance(configured, list) and (
            not configured or any(not column.strip() for column in configured)
        ):
            raise ValueError("entity key columns must be non-empty")
        return self


class TargetLeakageEvidence(BaseModel):
    target_column: str
    feature_column: str
    detection: str
    classification: Optional[str] = None
    evidence_strength: Optional[str] = None
    reason: Optional[str] = None
    mapping_digest: Optional[str] = None
    matching_rows: Optional[int] = Field(default=None, ge=0)
    total_valid_rows: Optional[int] = Field(default=None, ge=0)
    match_rate: Optional[float] = Field(default=None, ge=0, le=1)
    mismatch_row_indices: Optional[List[int]] = None


class TemporalLeakageEvidence(BaseModel):
    time_column: str
    split_column: str
    detection: str
    splits: Dict[str, Dict[str, Any]]
    invalid_timestamp_rows: int = Field(default=0, ge=0)
    missing_split_rows: int = Field(default=0, ge=0)
    timestamp_timezone_normalization: str = "UTC"
    classification: Optional[str] = None
    earlier_split: Optional[str] = None
    later_split: Optional[str] = None
    overlap_details: Optional[Dict[str, Any]] = None
    boundary_overlap: Optional[bool] = None
    affected_records: Optional[List[Dict[str, Any]]] = None
    affected_row_indices: Optional[List[int]] = None


class TrainTestContaminationEvidence(BaseModel):
    split_column: str
    detection: str
    # Historical versions persisted both short and non-hex row identifiers.
    row_hash: str = Field(..., min_length=1)
    splits: List[str] = Field(..., min_length=2)
    row_indices: Dict[str, List[int]]
    matching_fields: List[str] = Field(default_factory=list)
    matching_field_count: int = Field(default=0, ge=0)
    missing_matching_key_row_count: int = Field(default=0, ge=0)


# Mapping of detector type to Pydantic model for validation
EVIDENCE_VALIDATORS = {
    "exact_duplicate": ExactDuplicateEvidence,
    "entity_overlap": EntityOverlapEvidence,
    "target_leakage": TargetLeakageEvidence,
    "temporal_leakage": TemporalLeakageEvidence,
    "train_test_contamination": TrainTestContaminationEvidence,
}


def validate_evidence(finding_type: str, evidence: Dict[str, Any]) -> tuple[bool, List[str]]:
    """
    Validate evidence against expected schema for the finding type.

    Args:
        finding_type: The type of finding (e.g., 'exact_duplicate')
        evidence: The evidence dict to validate

    Returns:
        (is_valid, list_of_errors)
    """
    if finding_type not in EVIDENCE_VALIDATORS:
        return True, []  # Unknown type, skip validation

    validator = EVIDENCE_VALIDATORS[finding_type]
    try:
        validator.model_validate(evidence)
    except ValidationError as exc:
        # Do not return Pydantic's full error string: it embeds the rejected
        # input values, which may contain sensitive dataset evidence.
        errors = []
        for error in exc.errors():
            location = ".".join(str(part) for part in error.get("loc", ()))
            message = str(error.get("msg", "Invalid evidence value"))
            errors.append(f"{location}: {message}" if location else message)
        return False, errors
    except (TypeError, ValueError):
        return False, ["Evidence must match the detector-specific object schema"]

    return True, []


def get_evidence_schema(finding_type: str) -> Optional[Dict[str, Any]]:
    """Get the documented schema for a finding type."""
    return EVIDENCE_SCHEMAS.get(finding_type)


def list_supported_finding_types() -> List[str]:
    """List all supported finding types with evidence schemas."""
    return list(EVIDENCE_SCHEMAS.keys())
