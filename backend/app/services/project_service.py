"""
Project service — business logic for project CRUD operations.
"""
from uuid import UUID
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project
from app.schemas.project import ProjectCreate


async def create_project(db: AsyncSession, data: ProjectCreate, owner_id: UUID) -> Project:
    """Create a new project."""
    project = Project(name=data.name, description=data.description, owner_id=owner_id)
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


async def get_or_create_default_project(db: AsyncSession, owner_id: UUID) -> Project:
    """Return a stable default project for legacy Phase 1 workflows."""
    result = await db.execute(
        select(Project)
        .where(Project.owner_id == owner_id, Project.name == "Default Project")
        .order_by(Project.created_at.asc())
    )
    project = result.scalars().first()
    if project is not None:
        return project

    project = Project(
        name="Default Project",
        description="Auto-created compatibility workspace for legacy simulation flows.",
        owner_id=owner_id,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


async def get_project(db: AsyncSession, project_id: UUID) -> Optional[Project]:
    """Fetch project by ID."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    return result.scalar_one_or_none()


async def get_project_for_owner(db: AsyncSession, project_id: UUID, owner_id: UUID) -> Optional[Project]:
    """Fetch a project only if it belongs to the given owner."""
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == owner_id)
    )
    return result.scalar_one_or_none()


async def list_projects(db: AsyncSession, owner_id: UUID, skip: int = 0, limit: int = 50) -> list[dict]:
    """List projects for an owner with computed counts."""
    result = await db.execute(
        select(Project)
        .where(Project.owner_id == owner_id)
        .offset(skip).limit(limit)
        .order_by(Project.updated_at.desc())
    )
    projects = result.scalars().all()
    out = []
    for p in projects:
        drug_count = len(p.drugs) if p.drugs else 0
        batch_count = len(p.simulation_batches) if p.simulation_batches else 0
        out.append({
            "id": p.id, "name": p.name, "description": p.description,
            "created_at": p.created_at, "updated_at": p.updated_at,
            "owner_id": p.owner_id,
            "drug_count": drug_count, "batch_count": batch_count,
        })
    return out
