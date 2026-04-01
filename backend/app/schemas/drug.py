"""
Pydantic schemas for Drug input/output validation.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DrugCreate(BaseModel):
    """Input schema for creating a new drug record."""
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=2, max_length=200)
    smiles: Optional[str] = Field(None, description="SMILES molecular notation")
    molecular_weight: float = Field(..., ge=50.0, le=2000.0, description="Molecular weight in g/mol")
    logP: float = Field(..., ge=-5.0, le=10.0, description="Lipophilicity")
    pKa: Optional[float] = Field(None, description="Acid dissociation constant")
    protein_binding: float = Field(..., ge=0.0, le=100.0, description="% bound to plasma proteins")
    cyp3a4_substrate: bool = False
    cyp2c19_substrate: bool = False  # HIGH PRIORITY for Indian population
    cyp2d6_substrate: bool = False
    cyp3a5_substrate: bool = False   # HIGH PRIORITY — 55% expressers in India
    nat2_substrate: bool = False     # CRITICAL for TB drugs
    pgp_substrate: bool = False
    drug_class: Optional[str] = None
    admin_routes: list[str] = Field(default_factory=lambda: ["oral"])
    therapeutic_area: Optional[str] = None


class DrugResponse(BaseModel):
    """Output schema for drug records."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: Optional[UUID] = None
    name: str
    smiles: Optional[str] = None
    molecular_weight: Optional[float] = None
    logP: Optional[float] = None
    pKa: Optional[float] = None
    protein_binding: Optional[float] = None
    cyp3a4_substrate: bool
    cyp2c19_substrate: bool
    cyp2d6_substrate: bool
    cyp3a5_substrate: bool
    nat2_substrate: bool
    pgp_substrate: bool
    drug_class: Optional[str] = None
    admin_routes: Optional[list[str]] = None
    therapeutic_area: Optional[str] = None
    created_at: Optional[datetime] = None

class DrugListItem(BaseModel):
    """Abbreviated drug info for list views."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: Optional[UUID] = None
    name: str
    drug_class: Optional[str] = None
    molecular_weight: Optional[float] = None
    created_at: Optional[datetime] = None
