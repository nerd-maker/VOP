"""
SimulationResult ORM model.
Stores PK output data from PBPK engine, separated from run metadata.
Denormalized Cmax/Tmax/AUC/T_half for fast queries and comparisons.
"""
import uuid
from datetime import datetime

from sqlalchemy import Column, String, Float, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.database import Base


class SimulationResult(Base):
    __tablename__ = "simulation_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("simulation_runs.id"), nullable=False, unique=True, index=True)
    # Full PK curve + compartment data as JSONB
    pk_data = Column(JSONB, nullable=False)
    # Denormalized for fast queries & comparisons
    cmax_value = Column(Float, nullable=True)
    tmax_value = Column(Float, nullable=True)
    auc_value = Column(Float, nullable=True)
    half_life_value = Column(Float, nullable=True)
    # MinIO storage path for large result sets
    minio_path = Column(String(500), nullable=True)
    model_version = Column(String(50), default="pbpk_14compartment_v0.2")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    run = relationship("SimulationRun", back_populates="result", lazy="selectin")

    def __repr__(self):
        return f"<SimulationResult(run_id={self.run_id}, Cmax={self.cmax_value})>"
