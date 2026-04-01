"""
Audit logging and reproducibility snapshot services.
"""
from __future__ import annotations

import hashlib
import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog, SimulationSnapshot


class AuditService:
    async def log_action(
        self,
        db: AsyncSession,
        action: str,
        entity_type: str,
        entity_id: str,
        user_id=None,
        input_params: dict | None = None,
        result_summary: dict | None = None,
        model_version: str | None = None,
        seed: int | None = None,
        ip: str | None = None,
        notes: str | None = None,
    ) -> AuditLog:
        log = AuditLog(
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            user_id=user_id,
            model_version=model_version or "pbpk_14compartment_v0.2",
            platform_version="VirtualPharma-India v0.5",
            random_seed=str(seed) if seed is not None else None,
            input_params=input_params,
            result_summary=result_summary,
            ip_address=ip,
            notes=notes,
        )
        db.add(log)
        await db.commit()
        return log

    async def create_snapshot(
        self,
        db: AsyncSession,
        batch_id: str,
        drug_params: dict,
        pop_params: dict,
        sim_config: dict,
        result_data: dict,
    ) -> SimulationSnapshot:
        result_json = json.dumps(result_data, sort_keys=True, default=str)
        checksum = hashlib.sha256(result_json.encode()).hexdigest()
        snapshot = SimulationSnapshot(
            simulation_batch_id=str(batch_id),
            drug_params_snapshot=drug_params,
            population_params_snapshot=pop_params,
            simulation_config=sim_config,
            model_version="pbpk_14compartment_v0.2",
            platform_version="VirtualPharma-India v0.5",
            result_checksum=checksum,
        )
        db.add(snapshot)
        await db.commit()
        return snapshot

    async def verify_integrity(
        self,
        db: AsyncSession,
        batch_id: str,
        current_result_data: dict,
    ) -> dict:
        result = await db.execute(
            select(SimulationSnapshot).where(SimulationSnapshot.simulation_batch_id == str(batch_id))
        )
        snapshot = result.scalar_one_or_none()
        if not snapshot:
            return {"verified": False, "reason": "No snapshot found"}

        result_json = json.dumps(current_result_data, sort_keys=True, default=str)
        current_checksum = hashlib.sha256(result_json.encode()).hexdigest()
        if current_checksum == snapshot.result_checksum:
            return {"verified": True, "checksum": current_checksum}
        return {
            "verified": False,
            "reason": "Checksum mismatch - data may have been altered",
            "stored": snapshot.result_checksum,
            "current": current_checksum,
        }
