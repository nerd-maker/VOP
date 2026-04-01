"""
Audit trail models for regulatory-grade traceability.
Records are append-only and snapshots are immutable once written.
"""
import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)
    entity_type = Column(String(50), nullable=True, index=True)
    entity_id = Column(String(200), nullable=True, index=True)
    model_version = Column(String(100), nullable=True)
    platform_version = Column(String(100), nullable=True)
    random_seed = Column(String(20), nullable=True)
    input_params = Column(JSONB, nullable=True)
    result_summary = Column(JSONB, nullable=True)
    ip_address = Column(String(45), nullable=True)
    notes = Column(Text, nullable=True)


class SimulationSnapshot(Base):
    __tablename__ = "simulation_snapshots"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    simulation_batch_id = Column(String(200), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    drug_params_snapshot = Column(JSONB, nullable=False)
    population_params_snapshot = Column(JSONB, nullable=False)
    simulation_config = Column(JSONB, nullable=False)
    model_version = Column(String(100), nullable=False)
    platform_version = Column(String(100), nullable=False)
    result_checksum = Column(String(64), nullable=False, index=True)
