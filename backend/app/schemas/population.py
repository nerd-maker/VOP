"""
Pydantic schemas for Indian Population Profile input/output validation.
"""
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class PopulationProfileResponse(BaseModel):
    """Full Indian population profile output."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    profile_name: str
    region: Optional[str] = None
    state: Optional[str] = None
    age_group: Optional[str] = None
    sex: Optional[str] = None
    # Body composition
    mean_body_weight_kg: Optional[float] = None
    mean_bmi: Optional[float] = None
    mean_body_fat_percent: Optional[float] = None
    mean_lean_body_mass_kg: Optional[float] = None
    mean_visceral_fat_index: Optional[float] = None
    mean_total_body_water_L: Optional[float] = None
    # CYP frequencies
    cyp2c19_star2_freq: Optional[float] = None
    cyp2c19_star17_freq: Optional[float] = None
    cyp2c19_pm_freq: Optional[float] = None
    cyp2d6_star4_freq: Optional[float] = None
    cyp2d6_star10_freq: Optional[float] = None
    cyp2d6_pm_freq: Optional[float] = None
    cyp3a5_star3_freq: Optional[float] = None
    cyp3a5_expressor_freq: Optional[float] = None
    nat2_slow_acetylator_freq: Optional[float] = None
    # GI parameters
    gastric_pH_fasted: Optional[float] = None
    gastric_emptying_time_min: Optional[float] = None
    intestinal_transit_time_hr: Optional[float] = None
    pgp_expression_level: Optional[str] = None
    diet_type: Optional[str] = None
    # Renal
    mean_gfr_mL_min: Optional[float] = None
    ckd_prevalence_fraction: Optional[float] = None
    # Plasma proteins
    albumin_g_dL: Optional[float] = None
    alpha1_agp_mg_dL: Optional[float] = None
    # Comorbidities
    t2dm_prevalence: Optional[float] = None
    tb_prevalence: Optional[float] = None
    malnutrition_prevalence: Optional[float] = None
    # Cardiac
    mean_cardiac_output_L_min: Optional[float] = None
    mean_hepatic_blood_flow_mL_min: Optional[float] = None
    # Metadata
    data_sources: Optional[list[str]] = None
    confidence_score: Optional[float] = None

class PopulationProfileListItem(BaseModel):
    """Abbreviated population profile for list views."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    profile_name: str
    region: Optional[str] = None
    state: Optional[str] = None
    age_group: Optional[str] = None
    sex: Optional[str] = None
    mean_body_weight_kg: Optional[float] = None
    cyp2c19_pm_freq: Optional[float] = None
    cyp3a5_expressor_freq: Optional[float] = None
    nat2_slow_acetylator_freq: Optional[float] = None
    confidence_score: Optional[float] = None
