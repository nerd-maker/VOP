import pytest

from app.services.audit_service import AuditService


@pytest.mark.asyncio
async def test_audit_log_created(db_session):
    service = AuditService()
    log = await service.log_action(
        db_session,
        action="SIMULATION_CREATED",
        entity_type="SimulationBatch",
        entity_id="test-id-123",
        model_version="pbpk_14compartment_v0.2",
        seed=42,
    )
    assert log.id is not None
    assert log.action == "SIMULATION_CREATED"
    assert log.model_version == "pbpk_14compartment_v0.2"


@pytest.mark.asyncio
async def test_snapshot_and_integrity(db_session):
    service = AuditService()
    result_data = {"Cmax_median": 4.2, "AUC_median": 38.7, "n_patients": 100}
    snapshot = await service.create_snapshot(
        db_session,
        "test-batch-id",
        drug_params={"name": "TestDrug"},
        pop_params={"profile": "maharashtrian"},
        sim_config={"dose_mg": 300, "seed": 42},
        result_data=result_data,
    )
    assert snapshot.result_checksum is not None
    assert len(snapshot.result_checksum) == 64

    check = await service.verify_integrity(db_session, "test-batch-id", result_data)
    assert check["verified"] is True

    tampered = dict(result_data, Cmax_median=99.9)
    check2 = await service.verify_integrity(db_session, "test-batch-id", tampered)
    assert check2["verified"] is False
