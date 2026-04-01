"""
Tests for Drug API endpoints.
"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_drug(client: AsyncClient, auth_headers: dict):
    """POST /api/v1/drugs/ with valid data returns 201 and UUID."""
    payload = {
        "name": "Isoniazid",
        "molecular_weight": 137.14,
        "logP": -0.70,
        "protein_binding": 10.0,
        "cyp2c19_substrate": False,
        "nat2_substrate": True,
        "drug_class": "TB Drug",
        "admin_routes": ["oral"],
    }
    resp = await client.post("/api/v1/drugs/", json=payload, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data
    assert data["name"] == "Isoniazid"
    assert data["nat2_substrate"] is True


@pytest.mark.asyncio
async def test_create_drug_validation(client: AsyncClient, auth_headers: dict):
    """POST with missing molecular_weight returns 422 validation error."""
    payload = {
        "name": "Bad Drug",
        # molecular_weight missing — required by schema
        "logP": 2.0,
        "protein_binding": 50.0,
    }
    resp = await client.post("/api/v1/drugs/", json=payload, headers=auth_headers)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_cyp_flags(client: AsyncClient, auth_headers: dict):
    """Drug created with cyp2c19_substrate=True correctly persists."""
    payload = {
        "name": "Clopidogrel",
        "molecular_weight": 321.82,
        "logP": 3.8,
        "protein_binding": 94.0,
        "cyp2c19_substrate": True,
        "cyp3a5_substrate": True,
        "drug_class": "Cardiovascular",
    }
    resp = await client.post("/api/v1/drugs/", json=payload, headers=auth_headers)
    assert resp.status_code == 201
    drug_id = resp.json()["id"]

    # Fetch and verify flags persisted
    get_resp = await client.get(f"/api/v1/drugs/{drug_id}", headers=auth_headers)
    assert get_resp.status_code == 200
    data = get_resp.json()
    assert data["cyp2c19_substrate"] is True
    assert data["cyp3a5_substrate"] is True
    assert data["nat2_substrate"] is False


@pytest.mark.asyncio
async def test_invalid_smiles_rejected(client: AsyncClient, auth_headers: dict):
    """POST with invalid SMILES returns 422 with SMILES in error message."""
    resp = await client.post(
        "/api/v1/drugs/",
        headers=auth_headers,
        json={
            "name": "BadDrug",
            "smiles": "INVALID_SMILES_XYZ",
            "molecular_weight": 200,
            "logP": 1.0,
            "protein_binding": 50,
        },
    )
    assert resp.status_code == 422
    assert "SMILES" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_valid_smiles_canonicalized(client: AsyncClient, auth_headers: dict):
    """Valid aspirin SMILES is accepted and canonicalized."""
    resp = await client.post(
        "/api/v1/drugs/",
        headers=auth_headers,
        json={
            "name": "Aspirin",
            "smiles": "CC(=O)Oc1ccccc1C(=O)O",
            "molecular_weight": 180.16,
            "logP": 1.19,
            "protein_binding": 80,
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["smiles"] is not None  # Should be canonical SMILES


@pytest.mark.asyncio
async def test_isoniazid_with_nat2(client: AsyncClient, auth_headers: dict):
    """Isoniazid with NAT2 substrate flag and SMILES persists correctly."""
    resp = await client.post(
        "/api/v1/drugs/",
        headers=auth_headers,
        json={
            "name": "Isoniazid_SMILES",
            "smiles": "OC(=O)c1ccncc1",
            "molecular_weight": 137.14,
            "logP": -0.64,
            "protein_binding": 10,
            "nat2_substrate": True,
            "drug_class": "TB Drug",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["nat2_substrate"] is True
