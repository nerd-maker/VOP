from dataclasses import asdict
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.drug import Drug
from app.models.drug_version import DrugVersion
from app.models.population import IndianPopulationProfile
from app.models.project import Project
from app.services.bridging_service import WesternPKInput, WesternToIndianBridgingService
from app.utils.auth import get_current_user

router = APIRouter()
bridging_service = WesternToIndianBridgingService()


class BridgingRequest(BaseModel):
    drug_version_id: UUID
    population_profile_id: UUID
    western_Cmax_ug_mL: float = Field(..., gt=0)
    western_AUC_ug_hr_mL: float = Field(..., gt=0)
    western_T_half_hr: float = Field(..., gt=0)
    western_CL_L_hr: float = Field(..., gt=0)
    western_Vd_L: float = Field(..., gt=0)
    western_mean_bw_kg: float = Field(default=70.0, gt=0)
    dose_mg: float = Field(default=100.0, gt=0)
    admin_route: str = "oral"


@router.post("/projects/{project_id}/bridging", response_model=dict)
async def generate_bridging_report(
    project_id: UUID,
    data: BridgingRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    project = await db.get(Project, project_id)
    if not project or project.owner_id != UUID(current_user["user_id"]):
        raise HTTPException(status_code=404, detail="Project not found")

    drug_version = await db.get(DrugVersion, data.drug_version_id)
    if drug_version is None or not drug_version.drug or drug_version.drug.project_id != project_id:
        raise HTTPException(status_code=404, detail="Drug version not found in project")

    population_profile = await db.get(IndianPopulationProfile, data.population_profile_id)
    if population_profile is None:
        raise HTTPException(status_code=404, detail="Population profile not found")

    drug: Drug | None = drug_version.drug
    drug_flags = dict(drug_version.parameters.get("cyp_substrates", {}))
    drug_flags["renal_fraction"] = drug_version.parameters.get("renal_fraction", 0.3)

    report = bridging_service.generate_report(
        WesternPKInput(
            drug_name=drug.name if drug else "Unknown",
            drug_version_id=str(data.drug_version_id),
            western_Cmax_ug_mL=data.western_Cmax_ug_mL,
            western_AUC_ug_hr_mL=data.western_AUC_ug_hr_mL,
            western_T_half_hr=data.western_T_half_hr,
            western_CL_L_hr=data.western_CL_L_hr,
            western_Vd_L=data.western_Vd_L,
            western_mean_bw_kg=data.western_mean_bw_kg,
            dose_mg=data.dose_mg,
            admin_route=data.admin_route,
        ),
        drug_flags,
        {
            "cyp2c19_pm_freq": population_profile.cyp2c19_pm_freq,
            "cyp3a5_expressor_freq": population_profile.cyp3a5_expressor_freq,
            "nat2_slow_acetylator_freq": population_profile.nat2_slow_acetylator_freq,
            "mean_gfr_mL_min": population_profile.mean_gfr_mL_min,
        },
    )
    return asdict(report)

