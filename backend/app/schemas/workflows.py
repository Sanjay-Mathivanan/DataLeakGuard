from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator
from app.schemas.model_behavior import VectorInput


class ModelArtifactRead(BaseModel):
    id: str
    name: str
    version: Optional[str] = None
    original_filename: str
    format: Optional[str] = None
    sha256: str
    size_bytes: int
    created_at: datetime
    last_checked_at: Optional[datetime] = None
    artifact_integrity: Literal["PASS", "FAIL", "ERROR", "NOT_CHECKED"] = "NOT_CHECKED"
    overall: Literal["PARTIAL", "FAILED", "ERROR", "NOT_CONFIGURED"] = "NOT_CONFIGURED"
    metadata_json: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class ProvenanceCreate(BaseModel):
    dataset_id: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ProvenanceRead(BaseModel):
    id: str
    dataset_id: str
    metadata: Dict[str, Any]
    prediction_status: str
    created_at: str

    class Config:
        from_attributes = True


class ProvenanceInferenceCreate(BaseModel):
    dataset_id: str
    model_artifact_id: str
    architecture: Optional[Literal["linear-f32-v1"]] = None
    vectors: List[VectorInput] = Field(min_length=1, max_length=8)
    preprocessing: Dict[str, Any] = Field(default_factory=dict)
    inference_config: Dict[str, Any] = Field(default_factory=dict)
    nonce_challenge: Optional[str] = Field(default=None, min_length=32, max_length=128)

    @field_validator("preprocessing", "inference_config")
    @classmethod
    def json_safe_metadata(cls, value):
        import json
        try:
            json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError, RecursionError):
            raise ValueError("Metadata must contain finite JSON values") from None
        return value


class ProvenanceVerifyResult(BaseModel):
    record_id: str
    inference_execution: str
    artifact_integrity: str
    signature_validity: str
    replay_protection: str
    overall: str


class DistributionCreate(BaseModel):
    reference_dataset_id: str
    comparison_dataset_id: str


class PartitionDistributionCreate(BaseModel):
    reference_partition: str = Field(min_length=1, max_length=200)
    comparison_partition: str = Field(min_length=1, max_length=200)


class PartitionDistributionRead(BaseModel):
    id: str
    dataset_id: str
    created_at: str
    result: Dict[str, Any]


class ImpactCreate(BaseModel):
    dataset_id: str
    repair_operation_id: Optional[str] = Field(default=None, min_length=1, max_length=128)


class ImpactVerificationCreate(BaseModel):
    repair_operation_id: str = Field(min_length=1, max_length=128)


class ReportCreate(BaseModel):
    title: str = "DataLeakGuard report"
    dataset_id: Optional[str] = None
    repair_operation_id: Optional[str] = Field(default=None, min_length=1, max_length=128)
    baseline_evaluation_id: Optional[str] = Field(default=None, min_length=1, max_length=128)
    corrected_evaluation_id: Optional[str] = Field(default=None, min_length=1, max_length=128)
    comparison_mode: Optional[Literal[
        "strict_identical_population",
        "verified_matched_record",
        "remediation_impact",
        "retraining_impact",
        "model_versus_model",
        "partition_impact",
        "descriptive",
    ]] = None


# Phase 6: Model Evaluation Schemas
class EvaluationMetrics(BaseModel):
    """Typed structure for evaluation metrics."""
    accuracy: Optional[float] = None
    f1: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    roc_auc: Optional[float] = None
    confusion_matrix: Optional[List[List[int]]] = None
    per_class_metrics: Optional[Dict[str, Any]] = None


class ModelEvaluationCreate(BaseModel):
    """Request to start a model evaluation."""
    model_artifact_id: str
    dataset_id: str
    evaluation_type: Literal["baseline", "post_remediation"]
    split_strategy: str  # e.g., 'existing', 'generated'
    split_config: Dict[str, Any]  # split_column, train_label, test_label, etc.
    target_column: str
    configuration_confirmed: bool = True


class ModelTrainingCreate(BaseModel):
    """Allowlisted controlled linear training request; never accepts code or artifacts."""
    dataset_id: str
    source_operation_id: Optional[str] = None
    feature_columns: List[str] = Field(min_length=1, max_length=64)
    target_column: str = Field(min_length=1, max_length=200)
    partition_column: str = Field(min_length=1, max_length=200)
    train_label: str = Field(min_length=1, max_length=200)
    test_label: str = Field(min_length=1, max_length=200)
    task_type: Literal["binary_classification", "multiclass_classification", "regression"]
    estimator: Literal["logistic_regression", "linear_regression"]
    class_labels: Optional[List[str]] = Field(default=None, min_length=2, max_length=50)
    preprocessing: Literal["none", "standardize"] = "standardize"
    seed: int = Field(default=17, ge=0, le=2147483647)
    iterations: int = Field(default=200, ge=1, le=500)
    learning_rate: float = Field(default=0.03, gt=0.00001, le=1)


class ExternalPredictionRecord(BaseModel):
    row_id: str = Field(min_length=1, max_length=200)
    target: Any
    prediction: Any
    scores: Optional[List[float]] = Field(default=None, max_length=50)


class ExternalEvaluationImport(BaseModel):
    """Versioned, data-only external evaluation contract; executable payloads are not accepted."""
    schema_version: Literal["1.0"]
    external_experiment_id: str = Field(min_length=1, max_length=200)
    evaluation_name: str = Field(min_length=1, max_length=200)
    model_artifact_id: str
    model_sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    dataset_id: str
    dataset_sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    source_operation_id: Optional[str] = None
    evaluation_partition: str = Field(min_length=1, max_length=200)
    partition_column: str = Field(min_length=1, max_length=200)
    task_type: Literal["binary_classification", "multiclass_classification", "regression"]
    target_column: str = Field(min_length=1, max_length=200)
    class_labels: Optional[List[str]] = Field(default=None, min_length=2, max_length=50)
    feature_columns: Optional[List[str]] = Field(default=None, max_length=512)
    output_interpretation: Optional[str] = Field(default=None, max_length=80)
    metric_definitions: Dict[str, Any] = Field(default_factory=dict)
    metrics: Dict[str, Any] = Field(default_factory=dict)
    evaluated_samples: int = Field(gt=0, le=3000)
    predictions: Optional[List[ExternalPredictionRecord]] = Field(default=None, max_length=3000)
    external_framework: Optional[str] = Field(default=None, max_length=100)
    external_framework_version: Optional[str] = Field(default=None, max_length=100)
    evaluated_at: Optional[str] = Field(default=None, max_length=80)
    preprocessing: Dict[str, Any] = Field(default_factory=dict)
    training: Dict[str, Any] = Field(default_factory=dict)
    notes: Optional[str] = Field(default=None, max_length=2000)


class ExternalEvaluationConfirm(BaseModel):
    payload: ExternalEvaluationImport
    validation_digest: str = Field(pattern=r"^[a-fA-F0-9]{64}$")


class ModelEvaluationRead(BaseModel):
    """Response with evaluation results."""
    id: str
    model_artifact_id: str
    dataset_id: str
    evaluation_type: Literal["baseline", "post_remediation"]
    split_strategy: str
    split_config: Dict[str, Any]
    target_column: str
    metrics_json: Optional[Dict[str, Any]] = None  # accuracy, f1, precision, recall, roc_auc, confusion_matrix
    raw_predictions_path: Optional[str] = None
    status: str
    created_at: str
    completed_at: Optional[str] = None
    error_info: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True

    @field_validator('created_at', mode='before')
    @classmethod
    def serialize_created_at(cls, v):
        if hasattr(v, 'isoformat'):
            return v.isoformat()
        return v

    @field_validator('completed_at', mode='before')
    @classmethod
    def serialize_completed_at(cls, v):
        if v is None:
            return None
        if hasattr(v, 'isoformat'):
            return v.isoformat()
        return v


class ModelEvaluationComparisonCreate(BaseModel):
    baseline_evaluation_id: str = Field(min_length=1, max_length=128)
    corrected_evaluation_id: str = Field(min_length=1, max_length=128)
    comparison_mode: Literal[
        "strict_identical_population",
        "verified_matched_record",
        "remediation_impact",
        "retraining_impact",
        "model_versus_model",
        "partition_impact",
        "descriptive",
    ] = "strict_identical_population"


class ModelEvaluationComparisonRead(BaseModel):
    """Before/after comparison of evaluations."""
    id: str
    baseline_evaluation_id: str
    corrected_evaluation_id: str
    dataset_id: str
    comparison_json: Dict[str, Any]  # metric deltas, p-values, significance
    conclusion: Literal["improved", "degraded", "no_change", "inconclusive"]
    created_at: str

    class Config:
        from_attributes = True

    @field_validator('created_at', mode='before')
    @classmethod
    def serialize_created_at(cls, v):
        if hasattr(v, 'isoformat'):
            return v.isoformat()
        return v

