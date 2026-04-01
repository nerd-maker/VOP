"""
Simulation service — orchestrates simulation job creation, status tracking, and Celery dispatch.
"""
from uuid import UUID
from typing import Optional
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.drug import Drug
from app.models.project import Project
from app.models.simulation import Simulation
from app.schemas.simulation import SimulationCreate


async def create_simulation(db: AsyncSession, data: SimulationCreate, owner_id: UUID) -> Simulation:
    """Create a simulation record with status=queued and dispatch to Celery."""
    drug_result = await db.execute(
        select(Drug)
        .join(Project, Drug.project_id == Project.id)
        .where(Drug.id == data.drug_id, Project.owner_id == owner_id)
    )
    drug = drug_result.scalar_one_or_none()
    if drug is None:
        raise ValueError("Drug not found for current user")

    sim = Simulation(
        drug_id=data.drug_id,
        population_id=data.population_id,
        species=data.species,
        dose_mg=data.dose_mg,
        admin_route=data.admin_route,
        duration_hr=data.duration_hr,
        status="queued",
        model_version="pbpk_14compartment_v0.2",
    )
    db.add(sim)
    await db.commit()
    await db.refresh(sim)

    # Dispatch Celery task (import here to avoid circular imports)
    from app.workers.simulation_tasks import run_simulation_task
    task = run_simulation_task.delay(str(sim.id))
    sim.celery_task_id = task.id
    await db.commit()

    return sim


async def get_simulation(db: AsyncSession, sim_id: UUID) -> Optional[Simulation]:
    """Fetch a simulation by ID."""
    result = await db.execute(select(Simulation).where(Simulation.id == sim_id))
    return result.scalar_one_or_none()


async def get_simulation_for_owner(db: AsyncSession, sim_id: UUID, owner_id: UUID) -> Optional[Simulation]:
    """Fetch a simulation tied to a project owned by the current user."""
    result = await db.execute(
        select(Simulation)
        .join(Drug, Simulation.drug_id == Drug.id)
        .join(Project, Drug.project_id == Project.id)
        .where(Simulation.id == sim_id, Project.owner_id == owner_id)
    )
    return result.scalar_one_or_none()


async def list_simulations(
    db: AsyncSession,
    status_filter: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Simulation]:
    """List simulations with optional status filter."""
    stmt = select(Simulation)
    if status_filter:
        stmt = stmt.where(Simulation.status == status_filter)
    stmt = stmt.offset(skip).limit(limit).order_by(Simulation.created_at.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def cancel_simulation(db: AsyncSession, sim_id: UUID, owner_id: UUID) -> Optional[Simulation]:
    """Cancel a queued simulation — revoke the Celery task and set status=cancelled."""
    sim = await get_simulation_for_owner(db, sim_id, owner_id)
    if sim is None:
        return None

    if sim.status not in ("queued", "running"):
        return sim  # Can only cancel queued or running jobs

    # Revoke the Celery task
    if sim.celery_task_id:
        from app.workers.celery_app import celery
        celery.control.revoke(sim.celery_task_id, terminate=True)

    sim.status = "cancelled"
    sim.completed_at = datetime.utcnow()
    await db.commit()
    await db.refresh(sim)
    return sim
