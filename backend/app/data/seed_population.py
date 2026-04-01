"""
Seed script to populate the indian_population_profiles table from indian_params.json.
Run once after DB migration: python -m app.data.seed_population
"""
import asyncio
import json
from pathlib import Path

from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.population import IndianPopulationProfile


async def seed():
    """Load Indian population profiles from JSON into the database."""
    json_path = Path(__file__).parent / "indian_params.json"
    with open(json_path, "r", encoding="utf-8") as handle:
        data = json.load(handle)

    async with AsyncSessionLocal() as session:
        count = 0
        for profile_data in data["profiles"]:
            result = await session.execute(
                select(IndianPopulationProfile).where(
                    IndianPopulationProfile.profile_name == profile_data["profile_name"]
                )
            )
            existing = result.scalar_one_or_none()
            if existing is None:
                session.add(IndianPopulationProfile(**profile_data))
            else:
                for key, value in profile_data.items():
                    setattr(existing, key, value)
            count += 1
        await session.commit()

    print(f"Seeded or updated {count} Indian population profiles in database")


if __name__ == "__main__":
    asyncio.run(seed())
