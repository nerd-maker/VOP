"""
Tests for legacy Simulation API endpoints.
The workflow architecture is project-first, so the helpers create a project-scoped drug first.
"""
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.simulation import Simulation


async def _create_project_and_drug(client: AsyncClient, auth_headers: dict) -> str:
    """Create a project and a project-scoped drug through the API."""
    project_resp = await client.post(
        "/api/v1/projects/",
        json={"name": "Simulation Test Project", "description": "test"},
        headers=auth_headers,
    )
    assert project_resp.status_code == 201
    project_id = project_resp.json()["id"]

    drug_resp = await client.post(
        f"/api/v1/projects/{project_id}/drugs",
        json={
            "name": "Metformin",
            "molecular_weight": 129.16,
            "logP": -1.43,
            "protein_binding": 0.0,
            "drug_class": "Antidiabetic",
        },
        headers=auth_headers,
    )
    assert drug_resp.status_code == 201
    return drug_resp.json()["id"]


@pytest.mark.asyncio
async def test_dispatch(client: AsyncClient, auth_headers: dict):
    """POST /api/v1/simulations/ returns job_id and status=queued."""
    drug_id = await _create_project_and_drug(client, auth_headers)

    mock_task = MagicMock()
    mock_task.id = "mock-celery-task-id"

    with patch("app.workers.simulation_tasks.run_simulation_task.delay", return_value=mock_task):
        resp = await client.post(
            "/api/v1/simulations/",
            json={
                "drug_id": drug_id,
                "dose_mg": 500,
                "admin_route": "oral",
                "duration_hr": 24,
                "species": "human_indian",
            },
            headers=auth_headers,
        )

    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data
    assert data["status"] == "queued"


@pytest.mark.asyncio
async def test_complete(client: AsyncClient, auth_headers: dict, db_session: AsyncSession):
    """Simulation can be marked complete and retrieved by the owning user."""
    drug_id = await _create_project_and_drug(client, auth_headers)

    sim = Simulation(
        drug_id=drug_id,
        dose_mg=250,
        admin_route="oral",
        species="human_indian",
        duration_hr=24,
        status="complete",
        completed_at=datetime.utcnow(),
        result_data={
            "time_hr": [0, 1, 2, 3],
            "concentration_ug_mL": [0, 5.2, 3.1, 1.8],
            "Cmax": 5.2,
            "Tmax": 1.0,
            "AUC": 12.5,
            "T_half": 4.6,
            "model": "stub_one_compartment_v0.1",
        },
    )
    db_session.add(sim)
    await db_session.commit()
    await db_session.refresh(sim)

    resp = await client.get(f"/api/v1/simulations/{sim.id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "complete"


@pytest.mark.asyncio
async def test_result_shape(client: AsyncClient, auth_headers: dict, db_session: AsyncSession):
    """Completed simulation result endpoint returns the PK payload directly."""
    drug_id = await _create_project_and_drug(client, auth_headers)

    sim = Simulation(
        drug_id=drug_id,
        dose_mg=100,
        admin_route="oral",
        species="human_indian",
        duration_hr=24,
        status="complete",
        completed_at=datetime.utcnow(),
        result_data={
            "time_hr": [0, 1, 2],
            "concentration_ug_mL": [0, 3.5, 2.1],
            "Cmax": 3.5,
            "Tmax": 1.0,
            "AUC": 8.2,
            "T_half": 4.6,
            "model": "stub_one_compartment_v0.1",
        },
    )
    db_session.add(sim)
    await db_session.commit()
    await db_session.refresh(sim)

    resp = await client.get(f"/api/v1/simulations/{sim.id}/result", headers=auth_headers)
    assert resp.status_code == 200
    result = resp.json()
    for key in ["time_hr", "concentration_ug_mL", "Cmax", "AUC", "Tmax", "T_half"]:
        assert key in result, f"Missing key: {key}"


@pytest.mark.asyncio
async def test_cancel(client: AsyncClient, auth_headers: dict, db_session: AsyncSession):
    """DELETE /api/v1/simulations/{id} on queued job returns cancelled status."""
    drug_id = await _create_project_and_drug(client, auth_headers)

    sim = Simulation(
        drug_id=drug_id,
        dose_mg=200,
        admin_route="oral",
        species="human_indian",
        duration_hr=24,
        status="queued",
        celery_task_id="fake-celery-id",
    )
    db_session.add(sim)
    await db_session.commit()
    await db_session.refresh(sim)

    with patch("app.workers.celery_app.celery.control.revoke", new=MagicMock()):
        resp = await client.delete(f"/api/v1/simulations/{sim.id}", headers=auth_headers)

    assert resp.status_code == 200
    assert resp.json()["status"] == "cancelled"
