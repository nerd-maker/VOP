"""
Project API endpoints — create and manage research projects.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.utils.auth import get_current_user
from app.schemas.batch import BatchSummary
from app.schemas.drug import DrugCreate, DrugResponse
from app.schemas.project import ProjectCreate, ProjectDetailResponse, ProjectListItem, ProjectResponse
from app.services import project_service, drug_service

router = APIRouter()


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    data: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a new project."""
    project = await project_service.create_project(db, data, UUID(current_user["user_id"]))
    return ProjectResponse(
        id=project.id, name=project.name, description=project.description,
        owner_id=project.owner_id, created_at=project.created_at,
        updated_at=project.updated_at, drug_count=0, batch_count=0,
    )


@router.get("/", response_model=list[ProjectListItem])
async def list_projects(
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List all projects owned by the current user."""
    projects = await project_service.list_projects(db, UUID(current_user["user_id"]), skip, limit)
    return [ProjectListItem(**p) for p in projects]


@router.get("/{project_id}", response_model=ProjectDetailResponse)
async def get_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get project details."""
    project = await project_service.get_project_for_owner(db, project_id, UUID(current_user["user_id"]))
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    batches = [
        BatchSummary(
            id=batch.id,
            drug_version_id=batch.drug_version_id,
            name=batch.name,
            batch_type=batch.batch_type,
            species_list=batch.species_list or [],
            status=batch.status,
            created_at=batch.created_at,
            completed_at=batch.completed_at,
            run_count=len(batch.runs) if batch.runs else 0,
            completed_count=sum(1 for run in (batch.runs or []) if run.status == "completed"),
        )
        for batch in sorted(project.simulation_batches or [], key=lambda item: item.created_at, reverse=True)
    ]
    return ProjectDetailResponse(
        id=project.id, name=project.name, description=project.description,
        owner_id=project.owner_id, created_at=project.created_at,
        updated_at=project.updated_at,
        drug_count=len(project.drugs) if project.drugs else 0,
        batch_count=len(project.simulation_batches) if project.simulation_batches else 0,
        drugs=list(project.drugs or []),
        batches=batches,
    )


@router.post("/{project_id}/drugs", response_model=DrugResponse, status_code=status.HTTP_201_CREATED)
async def create_drug_in_project(
    project_id: UUID,
    data: DrugCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a drug within a project."""
    project = await project_service.get_project_for_owner(db, project_id, UUID(current_user["user_id"]))
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    drug = await drug_service.create_drug(db, data, project_id=project_id)
    return drug
