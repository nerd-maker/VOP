from dataclasses import asdict
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.ml.species_translator import SpeciesTranslationEngine
from app.models.drug_version import DrugVersion
from app.models.population import IndianPopulationProfile
from app.models.project import Project
from app.models.simulation_batch import SimulationBatch
from app.models.simulation_result import SimulationResult
from app.models.simulation_run import SimulationRun
from app.utils.auth import get_current_user

router = APIRouter()
engine = SpeciesTranslationEngine()


def _confidence_note(score: float) -> str:
    if score >= 0.80:
        return "High confidence - suitable for regulatory supporting data"
    if score >= 0.60:
        return "Medium confidence - use for screening decisions only"
    return "Low confidence - validate with an in vivo Indian PK study"


@router.post("/rat-to-indian/{rat_run_id}", response_model=dict)
async def translate_rat_to_indian(
    rat_run_id: UUID,
    population_profile_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    result = await db.execute(
        select(SimulationRun)
        .join(SimulationBatch, SimulationRun.batch_id == SimulationBatch.id)
        .join(Project, SimulationBatch.project_id == Project.id)
        .where(SimulationRun.id == rat_run_id, Project.owner_id == UUID(current_user["user_id"]))
    )
    run = result.scalar_one_or_none()
    if not run or run.status != "completed":
        raise HTTPException(status_code=404, detail="Rat simulation run not found or not completed")
    if run.species != "rat_wistar":
        raise HTTPException(status_code=400, detail="Translation only supports rat_wistar source runs")

    sim_result = await db.scalar(select(SimulationResult).where(SimulationResult.run_id == rat_run_id))
    if sim_result is None:
        raise HTTPException(status_code=404, detail="Simulation result not found")

    profile = await db.get(IndianPopulationProfile, population_profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Indian population profile not found")

    batch = await db.get(SimulationBatch, run.batch_id)
    drug_version = await db.get(DrugVersion, batch.drug_version_id) if batch else None
    if drug_version is None:
        raise HTTPException(status_code=404, detail="Drug version not found")

    drug_flags = dict(drug_version.parameters.get("cyp_substrates", {}))
    drug_flags["renal_fraction"] = drug_version.parameters.get("renal_fraction", 0.3)

    translation = engine.translate_rat_to_indian_human(
        rat_result=sim_result.pk_data,
        drug_flags=drug_flags,
        indian_profile={
            "cyp2c19_pm_freq": profile.cyp2c19_pm_freq,
            "cyp3a5_expressor_freq": profile.cyp3a5_expressor_freq,
            "nat2_slow_acetylator_freq": profile.nat2_slow_acetylator_freq,
            "mean_gfr_mL_min": profile.mean_gfr_mL_min,
        },
    )

    return {
        "rat_run_id": str(rat_run_id),
        "target_species": "human_indian",
        "target_population": profile.profile_name,
        "translation": asdict(translation),
        "confidence_note": _confidence_note(translation.confidence_score),
    }

