"""
Pydantic schemas for Simulation input/output validation.
"""
from datetime import datetime
from typing import Optional, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SimulationCreate(BaseModel):
    """Input schema for dispatching a new simulation."""
    model_config = ConfigDict(extra="forbid")

    drug_id: UUID
    population_id: Optional[UUID] = None
    species: str = Field(
        default="human_indian",
        description="rat_wistar / rabbit_nzw / human_indian / human_western",
    )
    dose_mg: float = Field(..., gt=0, le=5000, description="Dose in milligrams")
    admin_route: str = Field(default="oral", description="oral / iv / im / transdermal")
    duration_hr: float = Field(default=24.0, gt=0, le=720)


class SimulationResponse(BaseModel):
    """Output schema for simulation records."""
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: UUID
    drug_id: UUID
    population_id: Optional[UUID] = None
    species: Optional[str] = None
    dose_mg: float
    admin_route: Optional[str] = None
    duration_hr: float
    status: str
    celery_task_id: Optional[str] = None
    result_data: Optional[dict[str, Any]] = None
    error_message: Optional[str] = None
    model_version: Optional[str] = None
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

class SimulationStatusResponse(BaseModel):
    """Lightweight status-only response for polling."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: str
    celery_task_id: Optional[str] = None
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

class SimulationResultResponse(BaseModel):
    """Formatted PK result output (legacy — wraps result_data dict)."""
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: UUID
    status: str
    result_data: Optional[dict[str, Any]] = None
    model_version: Optional[str] = None

class PKResultResponse(BaseModel):
    """Typed PK result output from PBPK engine."""
    model_config = ConfigDict(protected_namespaces=())

    time_hr: list[float]
    concentration_ug_mL: list[float]
    # Compartment concentrations (populated by Phase 2 PBPK engine)
    concentration_liver: Optional[list[float]] = None
    concentration_kidney: Optional[list[float]] = None
    concentration_gut: Optional[list[float]] = None
    # Derived PK parameters
    Cmax: float
    Tmax: float
    AUC: float
    T_half: Optional[float] = None
    # India-specific output
    indian_population_profile: Optional[str] = None
    cyp_adjustment_applied: Optional[str] = None
    renal_adjustment_applied: Optional[bool] = None
    model: str
    note: Optional[str] = None


class MonteCarloBatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: UUID
    drug_version_id: UUID
    population_profile_id: UUID
    dose_mg: float = Field(..., gt=0)
    admin_route: str = "oral"
    duration_hr: float = Field(default=24.0, gt=0)
    n_patients: int = Field(default=1000, ge=50, le=5000)
    seed: int = 42
    tox_threshold_ug_mL: Optional[float] = Field(default=None, gt=0)
    efficacy_threshold_ug_mL: Optional[float] = Field(default=None, gt=0)
