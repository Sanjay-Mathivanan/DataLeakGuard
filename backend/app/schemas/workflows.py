from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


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


class ReportCreate(BaseModel):
    title: str = "DataLeakGuard report"
    dataset_id: Optional[str] = None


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

