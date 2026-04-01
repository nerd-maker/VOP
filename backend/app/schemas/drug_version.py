"""
Pydantic schemas for DrugVersion input/output validation.
"""
from typing import Optional
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CYPSubstrates(BaseModel):
    """Supported enzyme/transporter substrate flags for version snapshots."""

    model_config = ConfigDict(extra="forbid")

    cyp3a4: bool = False
    cyp2c19: bool = False
    cyp3a5: bool = False
    cyp2d6: bool = False
    cyp1a2: bool = False
    cyp2c9: bool = False
    nat2: bool = False
    pgp: bool = False


class IndiaRiskFlags(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cyp2c19: Optional[str] = None
    nat2: Optional[str] = None
    ckd: Optional[str] = None
    notes: list[str] = Field(default_factory=list)


class ADMETPrediction(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    predicted_oral_bioavailability: float = Field(..., ge=0, le=1)
    lipinski_compliant: bool
    predicted_permeability: str
    pgp_substrate_predicted: bool
    bcs_class: str
    predicted_vd_L_kg: float = Field(..., ge=0)
    predicted_protein_binding: float = Field(..., ge=0, le=1)
    bbb_penetrant: bool
    cyp3a4_substrate: bool
    cyp2c19_substrate: bool
    cyp2d6_substrate: bool
    cyp1a2_substrate: bool
    cyp2c9_substrate: bool
    nat2_substrate: bool
    predicted_renal_fraction: float = Field(..., ge=0, le=1)
    predicted_cl_L_hr: float = Field(..., ge=0)
    hepatotoxic_risk: str
    nephrotoxic_risk: str
    cardiotoxic_risk: str
    mutagenic_risk: str
    india_cyp2c19_risk: Optional[str] = None
    india_nat2_risk: Optional[str] = None
    india_ckd_risk: Optional[str] = None
    india_notes: list[str] = Field(default_factory=list)
    molecular_weight: float = Field(..., gt=0)
    logP: float
    tpsa: float = Field(..., ge=0)
    hbd: int = Field(..., ge=0)
    hba: int = Field(..., ge=0)
    rotatable_bonds: int = Field(..., ge=0)
    qed_score: float = Field(..., ge=0, le=1)


class DrugVersionParameters(BaseModel):
    """Strict immutable PBPK parameter snapshot used by the workflow engine."""

    model_config = ConfigDict(extra="forbid")

    molecular_weight: float = Field(..., gt=0)
    logP: float
    protein_binding_fraction: float = Field(..., ge=0, le=1)
    pKa: Optional[float] = None
    cyp_substrates: CYPSubstrates
    admin_routes: list[str] = Field(..., min_length=1)
    oral_bioavailability: Optional[float] = Field(None, ge=0, le=1)
    renal_fraction: float = Field(..., ge=0, le=1)
    smiles: str = Field(..., min_length=1)
    version_note: str = Field(..., min_length=1, max_length=1000)
    predicted_bioavailability: Optional[float] = Field(None, ge=0, le=1)
    india_risk_flags: Optional[IndiaRiskFlags] = None
    admet: Optional[ADMETPrediction] = None


class DrugVersionCreate(BaseModel):
    """Create a new immutable version snapshot of a drug's parameters."""

    parameters: DrugVersionParameters
    changelog: Optional[str] = Field(None, description="What changed in this version")


class DrugVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    drug_id: UUID
    version_number: int
    parameters: DrugVersionParameters
    changelog: Optional[str] = None
    created_at: datetime
