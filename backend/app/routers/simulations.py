"""
Simulation dispatch and status API endpoints.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.drug import Drug
from app.models.drug_version import DrugVersion
from app.models.population import IndianPopulationProfile
from app.models.project import Project
from app.models.simulation_batch import SimulationBatch
from app.services.audit_service import AuditService
from app.schemas.simulation import (
    SimulationCreate,
    SimulationResponse,
    SimulationStatusResponse,
    SimulationResultResponse,
    PKResultResponse,
    MonteCarloBatchRequest,
)
from app.services import simulation_service
from app.utils.auth import get_current_user
from app.workers.monte_carlo_tasks import run_monte_carlo_simulation

router = APIRouter()
audit_service = AuditService()


@router.post("/", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
async def dispatch_simulation(
    data: SimulationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Dispatch a simulation job.
    Creates DB record with status=queued, dispatches Celery task.
    Returns: job_id, status.
    """
    try:
        sim = await simulation_service.create_simulation(db, data, UUID(current_user["user_id"]))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return sim


@router.get("/{job_id}", response_model=SimulationResponse)
async def get_simulation(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Returns simulation status + result_data if complete.
    Poll this endpoint from frontend.
    Includes celery_task_id for debugging.
    """
    sim = await simulation_service.get_simulation_for_owner(db, job_id, UUID(current_user["user_id"]))
    if sim is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Simulation not found",
        )
    return sim


@router.get("/{job_id}/result", response_model=PKResultResponse)
async def get_simulation_result(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Returns formatted PK result: time_points, concentration_plasma, Cmax, AUC, Tmax, T_half.
    Returns 425 (Too Early) if simulation still running/queued.
    Returns 410 (Gone) if simulation was cancelled.
    """
    sim = await simulation_service.get_simulation_for_owner(db, job_id, UUID(current_user["user_id"]))
    if sim is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Simulation not found",
        )
    if sim.status in ("queued", "running"):
        raise HTTPException(
            status_code=425,  # Too Early
            detail=f"Simulation is still {sim.status}. Poll again later.",
        )
    if sim.status == "failed":
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=sim.error_message or "Simulation failed",
        )
    if sim.status == "cancelled":
        raise HTTPException(
            status_code=410,  # Gone
            detail="Simulation was cancelled",
        )
    return sim.result_data


@router.delete("/{job_id}", response_model=SimulationStatusResponse)
async def cancel_simulation(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Cancel a queued simulation. Revoke the Celery task and update status=cancelled."""
    sim = await simulation_service.cancel_simulation(db, job_id, UUID(current_user["user_id"]))
    if sim is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Simulation not found",
        )
    return sim


@router.post("/monte-carlo", status_code=status.HTTP_202_ACCEPTED)
async def dispatch_monte_carlo(
    data: MonteCarloBatchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    project = await db.get(Project, data.project_id)
    if not project or project.owner_id != UUID(current_user["user_id"]):
        raise HTTPException(status_code=404, detail="Project not found")

    version_result = await db.execute(
        select(DrugVersion)
        .join(Drug, DrugVersion.drug_id == Drug.id)
        .where(DrugVersion.id == data.drug_version_id, Drug.project_id == data.project_id)
    )
    drug_version = version_result.scalar_one_or_none()
    profile = await db.get(IndianPopulationProfile, data.population_profile_id)
    if not drug_version or not profile:
        raise HTTPException(status_code=404, detail="Drug version or population profile not found")

    params = drug_version.parameters or {}
    cyp = params.get("cyp_substrates", {})
    drug_dict = {
        "name": drug_version.drug.name if drug_version.drug else "Unknown",
        "molecular_weight": params.get("molecular_weight", 200.0),
        "logP": params.get("logP", 2.0),
        "protein_binding_fraction": params.get("protein_binding_fraction", 0.8),
        "pKa": params.get("pKa", 7.4),
        "cyp2c19_substrate": cyp.get("cyp2c19", False),
        "cyp3a4_substrate": cyp.get("cyp3a4", False),
        "cyp3a5_substrate": cyp.get("cyp3a5", False),
        "nat2_substrate": cyp.get("nat2", False),
        "pgp_substrate": cyp.get("pgp", False),
        "oral_bioavailability": params.get("oral_bioavailability") or params.get("predicted_bioavailability"),
        "renal_fraction": params.get("renal_fraction", 0.3),
    }
    population_dict = {
        "profile_name": profile.profile_name,
        "mean_body_weight_kg": profile.mean_body_weight_kg,
        "cyp3a5_expressor_freq": profile.cyp3a5_expressor_freq,
        "ckd_prevalence_fraction": profile.ckd_prevalence_fraction,
        "t2dm_prevalence": profile.t2dm_prevalence,
        "malnutrition_prevalence": profile.malnutrition_prevalence,
        "mean_gfr_mL_min": profile.mean_gfr_mL_min,
        "gastric_pH_fasted": profile.gastric_pH_fasted,
        "albumin_g_dL": profile.albumin_g_dL,
        "alpha1_agp_mg_dL": profile.alpha1_agp_mg_dL,
    }

    batch = SimulationBatch(
        project_id=data.project_id,
        drug_version_id=data.drug_version_id,
        name=f"Monte Carlo {data.n_patients} patients",
        batch_type="monte_carlo_population",
        species_list=["human_indian"],
        status="pending",
    )
    db.add(batch)
    await db.commit()
    await db.refresh(batch)

    task = run_monte_carlo_simulation.delay(
        str(batch.id),
        drug_dict,
        population_dict,
        data.dose_mg,
        data.admin_route,
        data.duration_hr,
        data.n_patients,
        data.seed,
        data.tox_threshold_ug_mL,
        data.efficacy_threshold_ug_mL,
    )
    batch.celery_task_id = task.id
    await db.commit()
    await audit_service.log_action(
        db,
        action="SIMULATION_BATCH_CREATED",
        entity_type="SimulationBatch",
        entity_id=str(batch.id),
        user_id=UUID(current_user["user_id"]),
        input_params={
            "project_id": str(data.project_id),
            "drug_version_id": str(data.drug_version_id),
            "population_profile_id": str(data.population_profile_id),
            "dose_mg": data.dose_mg,
            "admin_route": data.admin_route,
            "duration_hr": data.duration_hr,
            "n_patients": data.n_patients,
            "seed": data.seed,
        },
        model_version="pbpk_14compartment_v0.2",
        seed=data.seed,
        notes="Monte Carlo simulation batch dispatched",
    )

    return {
        "batch_id": str(batch.id),
        "status": "pending",
        "n_patients": data.n_patients,
        "message": f"Monte Carlo simulation dispatched for {data.n_patients} virtual Indian patients.",
    }


@router.get("/monte-carlo/{batch_id}")
async def get_monte_carlo_result(
    batch_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    result = await db.execute(
        select(SimulationBatch)
        .join(Project, SimulationBatch.project_id == Project.id)
        .where(SimulationBatch.id == batch_id, Project.owner_id == UUID(current_user["user_id"]))
    )
    batch = result.scalar_one_or_none()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    if batch.status in ("pending", "running"):
        raise HTTPException(status_code=425, detail=f"Simulation {batch.status}. Poll again.")
    if batch.status == "failed":
        raise HTTPException(status_code=500, detail="Monte Carlo simulation failed")
    return {"batch_id": str(batch_id), "status": batch.status, "result": batch.result_data}
