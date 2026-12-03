"""Bounded, versioned JSON contracts; no runtime library imports in the API."""
import math
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class TensorInput(StrictModel):
    dtype: Literal["float32", "float64", "int32", "int64", "bool"]
    shape: list[int] = Field(max_length=8)
    values: list[Any] = Field(max_length=65536)

    @model_validator(mode="before")
    @classmethod
    def strict_shape(cls, data):
        if isinstance(data, dict) and any(type(d) is not int for d in data.get("shape", [])):
            raise ValueError("Shape dimensions must be integers")
        return data

    @model_validator(mode="after")
    def valid_tensor(self):
        if any(not 1 <= d <= 65536 for d in self.shape) or math.prod(self.shape) != len(self.values):
            raise ValueError("Tensor values must match the nonempty shape")
        for v in self.values:
            if self.dtype == "bool":
                ok = type(v) is bool
            elif self.dtype.startswith("int"):
                bits = int(self.dtype[3:])
                ok = type(v) is int and -(2**(bits-1)) <= v < 2**(bits-1)
            else:
                maximum = 3.4028234663852886e38 if self.dtype == "float32" else 1.7976931348623157e308
                ok = type(v) in (int, float) and abs(v) <= maximum
            if not ok:
                raise ValueError("Tensor value incompatible with dtype")
        return self


class VectorInput(StrictModel):
    id: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    inputs: dict[str, TensorInput] = Field(min_length=1, max_length=8)

    @model_validator(mode="after")
    def names(self):
        if any(not name or len(name) > 128 for name in self.inputs):
            raise ValueError("Input names must have 1–128 characters")
        return self


class InferenceRequest(StrictModel):
    architecture: Literal["linear-f32-v1"] | None = None
    vectors: list[VectorInput] = Field(min_length=1, max_length=8)

    @model_validator(mode="after")
    def vector_ids(self):
        if len({v.id for v in self.vectors}) != len(self.vectors):
            raise ValueError("Vector IDs must be unique")
        if len(self.model_dump_json()) > 2 * 1024 * 1024:
            raise ValueError("Vector request exceeds 2 MiB")
        return self


class Tolerance(StrictModel):
    version: Literal["numeric-v1"] = "numeric-v1"
    absolute: float = Field(ge=0, le=1e100)
    relative: float = Field(ge=0, le=1)
    relative_floor: float = Field(default=1e-12, ge=1e-300, le=1)
    nonfinite: Literal["reject", "equal"] = "reject"


class DriftThreshold(StrictModel):
    metric: Literal["max_absolute", "mean_absolute", "max_relative", "mean_relative",
                    "distribution_distance", "discrete_change_fraction"]
    threshold: float = Field(ge=0, le=1e100)
    direction: Literal["gt", "gte"] = "gt"


class GoldenVector(VectorInput):
    expected: dict[str, Any]

    @model_validator(mode="after")
    def output(self):
        from app.services.model_comparison import validate_output
        validate_output(self.expected)
        return self


class GoldenSetRequest(InferenceRequest):
    name: str = Field(min_length=1, max_length=120)
    version: str = Field(min_length=1, max_length=64)
    reason: str = Field(min_length=1, max_length=500)
    approved: Literal[True]
    vectors: list[GoldenVector] = Field(min_length=1, max_length=8)
    tolerance: Tolerance
    drift_thresholds: list[DriftThreshold] = Field(default_factory=list, max_length=6)

    @model_validator(mode="after")
    def distinct_thresholds(self):
        if len({t.metric for t in self.drift_thresholds}) != len(self.drift_thresholds):
            raise ValueError("A drift metric may have only one threshold")
        if not self.reason.strip() or not self.name.strip() or not self.version.strip():
            raise ValueError("Name, version and approval reason must not be blank")
        return self


class BaselineRequest(StrictModel):
    vector_set_id: str = Field(min_length=1, max_length=64)
    approved: Literal[True]
    reason: str = Field(min_length=1, max_length=500)


class BehaviorCheckRequest(StrictModel):
    baseline_id: str = Field(min_length=1, max_length=64)
    reference_artifact_id: str | None = Field(default=None, min_length=1, max_length=64)
