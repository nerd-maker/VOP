"""
Drug service — business logic for drug CRUD operations.
"""
from uuid import UUID
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.drug import Drug
from app.models.project import Project
from app.schemas.drug import DrugCreate
from app.utils.validators import validate_smiles, extract_properties_from_smiles


async def create_drug(db: AsyncSession, data: DrugCreate, project_id: UUID = None) -> Drug:
    """Create a new drug record after validating and canonicalizing SMILES."""
    # Validate and canonicalize SMILES (raises HTTP 422 if invalid)
    canonical_smiles = validate_smiles(data.smiles)

    # Auto-fill MW and logP from SMILES if not provided
    if canonical_smiles and (data.molecular_weight is None or data.logP is None):
        auto_props = extract_properties_from_smiles(canonical_smiles)
        if data.molecular_weight is None and "molecular_weight" in auto_props:
            data.molecular_weight = auto_props["molecular_weight"]
        if data.logP is None and "logP" in auto_props:
            data.logP = auto_props["logP"]

    # Build Drug model from schema, overriding smiles with canonical version
    drug_data = data.model_dump()
    drug_data["smiles"] = canonical_smiles
    if project_id:
        drug_data["project_id"] = project_id
    drug = Drug(**drug_data)
    db.add(drug)
    await db.commit()
    await db.refresh(drug)
    return drug


async def get_drug(db: AsyncSession, drug_id: UUID) -> Optional[Drug]:
    """Fetch a drug by its UUID."""
    result = await db.execute(select(Drug).where(Drug.id == drug_id))
    return result.scalar_one_or_none()


async def get_drug_for_owner(db: AsyncSession, drug_id: UUID, owner_id: UUID) -> Optional[Drug]:
    """Fetch a drug that belongs to one of the owner's projects."""
    result = await db.execute(
        select(Drug)
        .join(Project, Drug.project_id == Project.id)
        .where(Drug.id == drug_id, Project.owner_id == owner_id)
    )
    return result.scalar_one_or_none()


async def list_drugs(
    db: AsyncSession,
    owner_id: Optional[UUID] = None,
    project_id: Optional[UUID] = None,
    drug_class: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Drug]:
    """List drugs with optional class filter and pagination."""
    stmt = select(Drug)
    if owner_id is not None:
        stmt = stmt.join(Project, Drug.project_id == Project.id).where(Project.owner_id == owner_id)
    if project_id is not None:
        stmt = stmt.where(Drug.project_id == project_id)
    if drug_class:
        stmt = stmt.where(Drug.drug_class == drug_class)
    stmt = stmt.offset(skip).limit(limit).order_by(Drug.created_at.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())
