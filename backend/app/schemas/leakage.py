from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime


class LeakageAnalysisRequest(BaseModel):
    """Explicit JSON contract for a user-confirmed leakage analysis."""

    model_config = ConfigDict(extra="forbid")

    entity_column: Optional[str] = None
    entity_columns: Optional[List[str]] = None
    duplicate_exclusion_columns: Optional[List[str]] = None
    contamination_key_columns: Optional[List[str]] = None
    split_column: Optional[str] = None
    target_column: Optional[str] = None
    time_column: Optional[str] = None
    temporal_objective: Optional[Literal["future_prediction", "randomized_holdout"]] = None
    configuration_confirmed: bool = False
    split_strategy: Optional[Literal["existing", "generated", "none"]] = None
    split_operation_id: Optional[str] = None


class LeakageFindingBase(BaseModel):
    id: str
    dataset_id: str
    finding_type: str
    severity: str
    status: str
    description: str
    evidence: Dict[str, Any]
    created_at: Optional[datetime] = None

    model_config = {
        "from_attributes": True,
    }


class LeakageFindingRead(LeakageFindingBase):
    pass


class LeakageAnalysisResponse(BaseModel):
    dataset_id: str
    rows_examined: int
    duplicate_group_count: int
    duplicated_row_count: int
    findings: List[LeakageFindingRead]
    split_strategy: Literal["existing", "generated", "none"] = "none"
    split_configuration: Dict[str, Any] = Field(default_factory=dict)
    skipped_detectors: List[str] = Field(default_factory=list)
    split_explanation: Optional[str] = None
    analysis_configuration: Dict[str, Any] = Field(default_factory=dict)
    detector_applicability: Dict[str, Any] = Field(default_factory=dict)

    model_config = {
        "from_attributes": True,
    }
