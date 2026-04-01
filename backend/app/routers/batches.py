"""
Simulation Batch API endpoints — create, status, and list batch simulation runs.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.utils.auth import get_current_user
from app.schemas.batch import BatchCreate, BatchResponse, RunResponse
from app.services import batch_service, project_service

router = APIRouter()


@router.post("/", response_model=BatchResponse, status_code=status.HTTP_201_CREATED)
async def create_batch(
    data: BatchCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a simulation batch with multiple scenarios (doses × populations)."""
    project = await project_service.get_project_for_owner(db, data.project_id, UUID(current_user["user_id"]))
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    try:
        batch = await batch_service.create_batch(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    runs = await batch_service.get_batch_runs(db, batch.id)
    return BatchResponse(
        id=batch.id, project_id=batch.project_id,
        drug_version_id=batch.drug_version_id,
        name=batch.name, batch_type=batch.batch_type, species_list=batch.species_list,
        status=batch.status,
        created_at=batch.created_at, completed_at=batch.completed_at,
        run_count=len(runs), completed_count=sum(1 for r in runs if r["status"] == "completed"),
        runs=[RunResponse(**r) for r in runs],
    )


@router.get("/{batch_id}", response_model=BatchResponse)
async def get_batch(
    batch_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get batch status with all runs."""
    batch = await batch_service.get_batch_for_owner(db, batch_id, UUID(current_user["user_id"]))
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    runs = await batch_service.get_batch_runs(db, batch_id)
    return BatchResponse(
        id=batch.id, project_id=batch.project_id,
        drug_version_id=batch.drug_version_id,
        name=batch.name, batch_type=batch.batch_type, species_list=batch.species_list,
        status=batch.status,
        created_at=batch.created_at, completed_at=batch.completed_at,
        run_count=len(runs), completed_count=sum(1 for r in runs if r["status"] == "completed"),
        runs=[RunResponse(**r) for r in runs],
    )


@router.get("/{batch_id}/runs", response_model=list[RunResponse])
async def get_batch_runs(
    batch_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List all runs for a batch."""
    batch = await batch_service.get_batch_for_owner(db, batch_id, UUID(current_user["user_id"]))
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    runs = await batch_service.get_batch_runs(db, batch_id)
    return [RunResponse(**r) for r in runs]
