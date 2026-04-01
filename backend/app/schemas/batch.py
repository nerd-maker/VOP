"""
Pydantic schemas for SimulationBatch, SimulationRun, Comparison, and insights.
"""
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ScenarioInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    population_profile_id: Optional[UUID] = None
    dose_mg: float = Field(..., gt=0, le=5000)
    admin_route: str = "oral"
    duration_hr: float = 24.0
    species: str = "human_indian"


class BatchCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: UUID
    drug_version_id: UUID
    name: Optional[str] = None
    batch_type: str = Field(default="population_comparison")
    species_list: list[str] = Field(default_factory=list, min_length=1)
    scenarios: list[ScenarioInput] = Field(..., min_length=1, max_length=50)


class RunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    population_profile_id: Optional[UUID] = None
    dose_mg: float
    admin_route: str
    duration_hr: float
    species: str
    status: str
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    cmax: Optional[float] = None
    tmax: Optional[float] = None
    auc: Optional[float] = None
    t_half: Optional[float] = None

class BatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    drug_version_id: UUID
    name: Optional[str] = None
    batch_type: str
    species_list: list[str]
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    run_count: int = 0
    completed_count: int = 0
    runs: list[RunResponse] = Field(default_factory=list)


class BatchSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    drug_version_id: UUID
    name: Optional[str] = None
    batch_type: str
    species_list: list[str]
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    run_count: int = 0
    completed_count: int = 0

class ComparisonRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_ids: list[UUID] = Field(..., min_length=2, max_length=20)


class RunMetric(BaseModel):
    run_id: UUID
    dose_mg: float
    population: Optional[str] = None
    species: str
    cmax: Optional[float] = None
    tmax: Optional[float] = None
    auc: Optional[float] = None
    t_half: Optional[float] = None


class InsightResponse(BaseModel):
    type: str
    severity: str
    message: str
    detail: Optional[str] = None


class RiskFlagResponse(BaseModel):
    flag: str
    severity: str
    detail: str
    recommendation: str


class IndianWesternDeltaResponse(BaseModel):
    Cmax_percent_higher: Optional[float] = None
    AUC_percent_higher: Optional[float] = None
    clinical_significance: Optional[str] = None
    flag: Optional[str] = None


class InsightSummaryResponse(BaseModel):
    Cmax: Optional[float] = None
    AUC: Optional[float] = None
    T_half: Optional[float] = None
    risk_flags: list[RiskFlagResponse] = Field(default_factory=list)
    indian_vs_western_delta: Optional[IndianWesternDeltaResponse] = None
    dose_recommendation: Optional[str] = None


class ComparisonMatrixResponse(BaseModel):
    Cmax: dict[str, Optional[float]] = Field(default_factory=dict)
    AUC: dict[str, Optional[float]] = Field(default_factory=dict)
    T_half: dict[str, Optional[float]] = Field(default_factory=dict)


class ComparisonResponse(BaseModel):
    runs: list[RunMetric]
    insights: list[InsightResponse] = Field(default_factory=list)
    pk_curves: Optional[dict[str, Any]] = None
    insight_summary: Optional[InsightSummaryResponse] = None
    comparison_matrix: Optional[ComparisonMatrixResponse] = None
    indian_western_delta: Optional[IndianWesternDeltaResponse] = None
    allometric_scaling_accuracy: Optional[float] = None
