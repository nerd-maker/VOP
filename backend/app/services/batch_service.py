"""
Batch simulation service — creates batches, spawns runs, dispatches Celery tasks.
"""
from uuid import UUID
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.simulation_batch import SimulationBatch
from app.models.simulation_run import SimulationRun
from app.models.drug_version import DrugVersion
from app.models.drug import Drug
from app.models.population import IndianPopulationProfile
from app.models.project import Project
from app.schemas.batch import BatchCreate


async def create_batch(db: AsyncSession, data: BatchCreate) -> SimulationBatch:
    """
    Create a simulation batch with individual runs for each scenario.
    Dispatches Celery tasks for each run.
    """
    version_result = await db.execute(
        select(DrugVersion)
        .join(Drug, DrugVersion.drug_id == Drug.id)
        .join(Project, Drug.project_id == Project.id)
        .where(DrugVersion.id == data.drug_version_id, Project.id == data.project_id)
    )
    if version_result.scalar_one_or_none() is None:
        raise ValueError("Drug version does not belong to the selected project")

    population_ids = [scenario.population_profile_id for scenario in data.scenarios if scenario.population_profile_id]
    if population_ids:
        existing_profiles = await db.execute(
            select(IndianPopulationProfile.id).where(IndianPopulationProfile.id.in_(population_ids))
        )
        valid_population_ids = {row[0] for row in existing_profiles.all()}
        missing_ids = [str(pop_id) for pop_id in population_ids if pop_id not in valid_population_ids]
        if missing_ids:
            raise ValueError(f"Unknown population profiles: {', '.join(missing_ids)}")

    scenario_species = sorted({scenario.species for scenario in data.scenarios})
    species_list = data.species_list or scenario_species
    if set(scenario_species) - set(species_list):
        raise ValueError("All scenario species must be included in species_list")

    batch_type = data.batch_type
    if not batch_type:
        if len(species_list) > 1:
            batch_type = "species_comparison"
        elif len({scenario.population_profile_id for scenario in data.scenarios}) > 1:
            batch_type = "population_comparison"
        elif len({scenario.dose_mg for scenario in data.scenarios}) > 1:
            batch_type = "dose_escalation"
        else:
            batch_type = "population_comparison"

    batch = SimulationBatch(
        project_id=data.project_id,
        drug_version_id=data.drug_version_id,
        name=data.name,
        batch_type=batch_type,
        species_list=species_list,
        status="pending",
    )
    db.add(batch)
    await db.flush()  # Get batch.id before creating runs

    runs = []
    for scenario in data.scenarios:
        run = SimulationRun(
            batch_id=batch.id,
            population_profile_id=scenario.population_profile_id,
            dose_mg=scenario.dose_mg,
            admin_route=scenario.admin_route,
            duration_hr=scenario.duration_hr,
            species=scenario.species,
            status="pending",
        )
        db.add(run)
        runs.append(run)

    await db.commit()
    await db.refresh(batch)

    # Dispatch Celery tasks for each run
    from app.workers.simulation_tasks import run_simulation_run_task
    for run in runs:
        task = run_simulation_run_task.delay(str(run.id), str(data.drug_version_id))
        # Update celery_task_id
        run.celery_task_id = task.id
    await db.commit()

    batch.status = "running"
    await db.commit()
    await db.refresh(batch)

    return batch


async def get_batch(db: AsyncSession, batch_id: UUID) -> Optional[SimulationBatch]:
    """Fetch batch with all runs."""
    result = await db.execute(
        select(SimulationBatch).where(SimulationBatch.id == batch_id)
    )
    return result.scalar_one_or_none()


async def get_batch_runs(db: AsyncSession, batch_id: UUID) -> list[dict]:
    """Get all runs for a batch with denormalized PK metrics."""
    result = await db.execute(
        select(SimulationRun).where(SimulationRun.batch_id == batch_id)
    )
    runs = result.scalars().all()
    out = []
    for r in runs:
        run_data = {
            "id": r.id,
            "population_profile_id": r.population_profile_id,
            "dose_mg": r.dose_mg,
            "admin_route": r.admin_route,
            "duration_hr": r.duration_hr,
            "species": r.species,
            "status": r.status,
            "error_message": r.error_message,
            "created_at": r.created_at,
            "completed_at": r.completed_at,
            "cmax": None, "tmax": None, "auc": None, "t_half": None,
        }
        if r.result:
            run_data["cmax"] = r.result.cmax_value
            run_data["tmax"] = r.result.tmax_value
            run_data["auc"] = r.result.auc_value
            run_data["t_half"] = r.result.half_life_value
        out.append(run_data)
    return out


async def list_batches(db: AsyncSession, project_id: UUID) -> list[SimulationBatch]:
    """List all batches for a project."""
    result = await db.execute(
        select(SimulationBatch)
        .where(SimulationBatch.project_id == project_id)
        .order_by(SimulationBatch.created_at.desc())
    )
    return list(result.scalars().all())


async def get_batch_for_owner(db: AsyncSession, batch_id: UUID, owner_id: UUID) -> Optional[SimulationBatch]:
    """Fetch a batch only if it belongs to one of the owner's projects."""
    result = await db.execute(
        select(SimulationBatch)
        .join(Project, SimulationBatch.project_id == Project.id)
        .where(SimulationBatch.id == batch_id, Project.owner_id == owner_id)
    )
    return result.scalar_one_or_none()
