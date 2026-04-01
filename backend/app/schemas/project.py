"""
Pydantic schemas for Project input/output validation.
"""
from typing import Optional
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.batch import BatchSummary
from app.schemas.drug import DrugListItem


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=300)
    description: Optional[str] = None


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: Optional[str] = None
    owner_id: UUID
    created_at: datetime
    updated_at: datetime
    drug_count: int = 0
    batch_count: int = 0

class ProjectListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: Optional[str] = None
    created_at: datetime
    drug_count: int = 0
    batch_count: int = 0

class ProjectDetailResponse(ProjectResponse):
    drugs: list[DrugListItem] = Field(default_factory=list)
    batches: list[BatchSummary] = Field(default_factory=list)
