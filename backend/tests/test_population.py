"""
Tests for Indian Population Profile endpoints.
"""
import json
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.population import IndianPopulationProfile


async def _seed_profiles(db_session: AsyncSession):
    """Helper to seed test database with profiles from indian_params.json."""
    json_path = Path(__file__).parent.parent / "app" / "data" / "indian_params.json"
    with open(json_path, "r") as f:
        data = json.load(f)
    await db_session.execute(delete(IndianPopulationProfile))
    for p in data["profiles"]:
        profile = IndianPopulationProfile(**p)
        db_session.add(profile)
    await db_session.commit()


@pytest.mark.asyncio
async def test_seed_loaded(client: AsyncClient, db_session: AsyncSession):
    """After seeding, GET /api/v1/population/profiles returns >= 5 profiles."""
    await _seed_profiles(db_session)
    resp = await client.get("/api/v1/population/profiles")
    assert resp.status_code == 200
    profiles = resp.json()
    assert len(profiles) >= 5


@pytest.mark.asyncio
async def test_maharashtrian_profile(client: AsyncClient, db_session: AsyncSession):
    """Maharashtra profile has cyp2c19_star2_freq=0.29 and cyp3a5_expressor_freq >= 0.55."""
    await _seed_profiles(db_session)
    resp = await client.get("/api/v1/population/profiles", params={"state": "Maharashtra"})
    assert resp.status_code == 200
    profiles = resp.json()
    mh_profiles = [p for p in profiles if "maharashtrian_adult_male" == p["profile_name"]]
    assert len(mh_profiles) >= 1

    # Get full profile to verify CYP allele frequencies
    pid = mh_profiles[0]["id"]
    detail_resp = await client.get(f"/api/v1/population/profiles/{pid}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["cyp2c19_star2_freq"] == pytest.approx(0.29, abs=0.01)
    assert detail["cyp3a5_expressor_freq"] >= 0.55


@pytest.mark.asyncio
async def test_body_weight(client: AsyncClient, db_session: AsyncSession):
    """All Indian profiles must have body weight <= 65kg (not Western 70kg)."""
    await _seed_profiles(db_session)
    resp = await client.get("/api/v1/population/profiles")
    assert resp.status_code == 200
    profiles = resp.json()
    for p in profiles:
        assert p["mean_body_weight_kg"] <= 65.0, (
            f"Profile '{p['profile_name']}' has weight {p['mean_body_weight_kg']}kg — "
            "exceeds 65kg Indian maximum. Western default is 70kg."
        )
    # Also assert NONE of them use the Western 70kg default
    weights = [p["mean_body_weight_kg"] for p in profiles]
    assert 70.0 not in weights, "Western 70kg default found in Indian profiles — fix the data"


@pytest.mark.asyncio
async def test_maharashtrian_profile_params(client: AsyncClient, db_session: AsyncSession):
    """Maharashtra profile must match IndiGen data exactly."""
    await _seed_profiles(db_session)
    resp = await client.get("/api/v1/population/profiles")
    assert resp.status_code == 200
    profiles = resp.json()
    maha = next((p for p in profiles if p["profile_name"] == "maharashtrian_adult_male"), None)
    assert maha is not None, "maharashtrian_adult_male profile not found in database"

    # Get full profile details
    detail_resp = await client.get(f"/api/v1/population/profiles/{maha['id']}")
    assert detail_resp.status_code == 200
    maha = detail_resp.json()

    # CYP2C19 *2 allele — 29% South Asian (vs 15% Caucasian)
    assert abs(maha["cyp2c19_star2_freq"] - 0.29) < 0.02, (
        f"CYP2C19*2 freq {maha['cyp2c19_star2_freq']} deviates from IndiGen value 0.29"
    )
    # CYP3A5 expressers — 55%+ in Indians (vs 25% Caucasians)
    assert maha["cyp3a5_expressor_freq"] >= 0.55, (
        f"CYP3A5 expressor freq {maha['cyp3a5_expressor_freq']} below 0.55 — check IndiGen data"
    )
    # NAT2 slow acetylators — 54-56% in Indians
    assert maha["nat2_slow_acetylator_freq"] >= 0.50, (
        f"NAT2 slow freq {maha['nat2_slow_acetylator_freq']} too low — should be ~0.55"
    )
    # GFR — Indian mean lower than Western (94-96 range)
    assert 90 <= maha["mean_gfr_mL_min"] <= 100, (
        f"GFR {maha['mean_gfr_mL_min']} out of expected Indian range 90-100 mL/min"
    )
    # Body weight — must NOT be Western 70kg default
    assert maha["mean_body_weight_kg"] <= 62, (
        f"Maharashtra male weight {maha['mean_body_weight_kg']} too high — check NFHS-5 data"
    )
