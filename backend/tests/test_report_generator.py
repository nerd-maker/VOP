import datetime
import io

import pytest
from docx import Document

from app.services.report_generator import CDSCOReportGenerator, ReportConfig


generator = CDSCOReportGenerator()

SAMPLE_PK = {
    "n_patients": 100,
    "Cmax_median": 4.21,
    "Cmax_mean": 4.35,
    "Cmax_sd": 1.2,
    "Cmax_p5": 2.1,
    "Cmax_p25": 3.2,
    "Cmax_p75": 5.4,
    "Cmax_p95": 7.8,
    "AUC_median": 38.7,
    "AUC_mean": 39.1,
    "AUC_sd": 8.4,
    "AUC_p5": 22.1,
    "AUC_p95": 62.3,
    "T_half_median": 5.1,
    "T_half_p5": 3.2,
    "T_half_p95": 8.4,
    "subgroup_Cmax": {"CYP2C19_PM": 8.3, "CYP2C19_NM": 4.1, "NAT2_slow": 5.8, "CKD": 6.2},
    "subgroup_AUC": {"CYP2C19_PM": 74.2, "CYP2C19_NM": 38.1, "NAT2_slow": 52.4, "CKD": 58.1},
    "indian_risk_flags": [
        {
            "flag": "HIGH_CYP2C19_VARIABILITY",
            "severity": "HIGH",
            "detail": "PM Cmax 2x higher",
            "recommendation": "Genotype-guided dosing",
        }
    ],
    "dose_recommendation": "Consider 50% dose reduction for CYP2C19 PM subgroup.",
    "Cmax_distribution": [2.1, 3.2, 4.1, 4.9, 7.8],
}
SAMPLE_CONFIG = ReportConfig(
    drug_name="TestDrug",
    drug_version="v1",
    project_name="TestProject",
    sponsor_name="TestSponsor",
    report_date=datetime.date.today().isoformat(),
    population_profile_name="maharashtrian_adult_male",
    dose_mg=300,
    admin_route="oral",
    n_patients=100,
    simulation_id="test-sim-id-12345",
)


def test_report_generates_bytes():
    result = generator.generate(SAMPLE_PK, SAMPLE_CONFIG)
    assert isinstance(result, bytes)
    assert len(result) > 5000


def test_report_is_valid_docx():
    result = generator.generate(SAMPLE_PK, SAMPLE_CONFIG)
    assert result[:4] == b"PK\x03\x04"


def test_report_contains_indian_data():
    result = generator.generate(SAMPLE_PK, SAMPLE_CONFIG)
    doc = Document(io.BytesIO(result))
    full_text = " ".join(paragraph.text for paragraph in doc.paragraphs)
    assert "IndiGen" in full_text
    assert "CYP2C19" in full_text
    assert "Schedule Y" in full_text
    assert "ICH E5" in full_text


def test_report_includes_risk_flags():
    result = generator.generate(SAMPLE_PK, SAMPLE_CONFIG)
    doc = Document(io.BytesIO(result))
    full_text = " ".join(paragraph.text for paragraph in doc.paragraphs)
    assert "HIGH_CYP2C19_VARIABILITY" in full_text
    assert "Genotype-guided dosing" in full_text


def test_report_pdf_fallback_or_conversion():
    result = generator.generate_pdf(SAMPLE_PK, SAMPLE_CONFIG)
    assert isinstance(result, bytes)
    assert result.startswith(b"%PDF")


@pytest.mark.asyncio
async def test_report_api_endpoint(client, auth_headers):
    response = await client.get("/api/v1/simulation-batches/nonexistent-id/report/docx", headers=auth_headers)
    assert response.status_code in (404, 425)
