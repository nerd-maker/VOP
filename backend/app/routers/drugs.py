"""
Drug CRUD API endpoints.
"""
from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.drug import DrugCreate, DrugResponse, DrugListItem
from app.services import drug_service, project_service
from app.utils.auth import get_current_user

router = APIRouter()


@router.post("/", response_model=DrugResponse, status_code=status.HTTP_201_CREATED)
async def create_drug(
    data: DrugCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Create a new drug record.
    Accepts name, SMILES, MW, logP, pKa, protein_binding, CYP substrate booleans.
    Validates SMILES using RDKit if provided. Returns drug UUID.
    """
    default_project = await project_service.get_or_create_default_project(
        db,
        UUID(current_user["user_id"]),
    )
    return await drug_service.create_drug(db, data, project_id=default_project.id)


@router.get("/", response_model=list[DrugListItem])
async def list_drugs(
    drug_class: Optional[str] = Query(None, description="Filter by drug class"),
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List all drugs with optional class filter and pagination."""
    return await drug_service.list_drugs(
        db,
        owner_id=UUID(current_user["user_id"]),
        project_id=project_id,
        drug_class=drug_class,
        skip=skip,
        limit=limit,
    )


@router.get("/{drug_id}", response_model=DrugResponse)
async def get_drug(
    drug_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Return full drug record including all CYP substrate flags.
    Includes cyp2c19_substrate, cyp3a5_substrate, nat2_substrate fields.
    """
    drug = await drug_service.get_drug_for_owner(db, drug_id, UUID(current_user["user_id"]))
    if drug is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Drug not found")
    return drug
