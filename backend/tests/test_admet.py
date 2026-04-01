import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.ml.admet_predictor import ADMETPredictor


predictor = ADMETPredictor()


def test_isoniazid_nat2_flag():
    result = predictor.predict("NNC(=O)c1ccncc1")
    assert result.nat2_substrate is True
    assert result.india_nat2_risk == "CRITICAL"
    assert len(result.india_notes) > 0
    assert any("55%" in note for note in result.india_notes)


def test_aspirin_admet():
    result = predictor.predict("CC(=O)Oc1ccccc1C(=O)O")
    assert 0.0 < result.predicted_oral_bioavailability < 1.0
    assert result.molecular_weight > 100
    assert result.qed_score > 0


def test_high_mw_drug_low_bioavailability():
    aspirin = predictor.predict("CC(=O)Oc1ccccc1C(=O)O")
    large = predictor.predict("CCCCCCCCCCCCCCCCCC(=O)O")
    assert aspirin.predicted_oral_bioavailability >= large.predicted_oral_bioavailability


def test_renally_cleared_drug_india_ckd_flag():
    result = predictor.predict("CN(C)C(=N)NC(=N)N")
    if result.predicted_renal_fraction > 0.5:
        assert result.india_ckd_risk == "HIGH"


def test_invalid_smiles_raises():
    with pytest.raises(ValueError, match="Invalid SMILES"):
        predictor.predict("NOT_A_SMILES")


@pytest.mark.asyncio
async def test_admet_api_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/v1/admet/predict", json={"smiles": "CC(=O)Oc1ccccc1C(=O)O"})
    assert response.status_code == 200
    data = response.json()
    assert "predicted_oral_bioavailability" in data
    assert "india_risk_summary" in data
    assert "india_nat2_risk" in data
