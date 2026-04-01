"""
Indian population profile API endpoints.
"""
from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.population import PopulationProfileResponse, PopulationProfileListItem
from app.services import population_service

router = APIRouter()


@router.get("/profiles", response_model=list[PopulationProfileListItem])
async def list_profiles(
    region: Optional[str] = Query(None, description="Filter: North/South/East/West"),
    state: Optional[str] = Query(None, description="Filter: Maharashtra, Tamil Nadu, etc."),
    age_group: Optional[str] = Query(None, description="Filter: adult_18_40, geriatric_60plus, etc."),
    sex: Optional[str] = Query(None, description="Filter: male/female"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """
    Return list of all Indian population profiles.
    Supports region, state, age_group filters.
    Includes confidence_score on each profile.
    """
    return await population_service.list_profiles(
        db, region=region, state=state, age_group=age_group, sex=sex,
        skip=skip, limit=limit,
    )


@router.get("/profiles/{profile_id}", response_model=PopulationProfileResponse)
async def get_profile(profile_id: UUID, db: AsyncSession = Depends(get_db)):
    """
    Return full profile including all CYP allele frequencies,
    GI params, renal params, and data_sources.
    """
    profile = await population_service.get_profile(db, profile_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Population profile not found",
        )
    return profile
