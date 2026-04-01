"""
Population service — business logic for querying Indian population profiles.
"""
from uuid import UUID
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.population import IndianPopulationProfile


async def get_profile(db: AsyncSession, profile_id: UUID) -> Optional[IndianPopulationProfile]:
    """Fetch a single population profile by ID."""
    result = await db.execute(
        select(IndianPopulationProfile).where(IndianPopulationProfile.id == profile_id)
    )
    return result.scalar_one_or_none()


async def list_profiles(
    db: AsyncSession,
    region: Optional[str] = None,
    state: Optional[str] = None,
    age_group: Optional[str] = None,
    sex: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> list[IndianPopulationProfile]:
    """List population profiles with optional filters."""
    stmt = select(IndianPopulationProfile)
    if region:
        stmt = stmt.where(IndianPopulationProfile.region == region)
    if state:
        stmt = stmt.where(IndianPopulationProfile.state == state)
    if age_group:
        stmt = stmt.where(IndianPopulationProfile.age_group == age_group)
    if sex:
        stmt = stmt.where(IndianPopulationProfile.sex == sex)
    stmt = stmt.offset(skip).limit(limit).order_by(IndianPopulationProfile.profile_name)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_profile_by_name(
    db: AsyncSession, profile_name: str
) -> Optional[IndianPopulationProfile]:
    """Fetch a population profile by its unique name."""
    result = await db.execute(
        select(IndianPopulationProfile).where(
            IndianPopulationProfile.profile_name == profile_name
        )
    )
    return result.scalar_one_or_none()
