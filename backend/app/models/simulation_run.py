"""
SimulationRun ORM model.
Individual simulation execution within a batch.
"""
import uuid
from datetime import datetime

from sqlalchemy import Column, String, Float, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class SimulationRun(Base):
    __tablename__ = "simulation_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    batch_id = Column(UUID(as_uuid=True), ForeignKey("simulation_batches.id"), nullable=False, index=True)
    population_profile_id = Column(
        UUID(as_uuid=True), ForeignKey("indian_population_profiles.id"), nullable=True
    )
    dose_mg = Column(Float, nullable=False)
    admin_route = Column(String(50), default="oral")
    duration_hr = Column(Float, default=24.0)
    species = Column(String(50), default="human_indian")
    status = Column(String(30), default="pending")  # pending / running / completed / failed
    celery_task_id = Column(String(200), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    batch = relationship("SimulationBatch", back_populates="runs", lazy="selectin")
    population_profile = relationship("IndianPopulationProfile", lazy="selectin")
    result = relationship("SimulationResult", back_populates="run", uselist=False, lazy="selectin")

    def __repr__(self):
        return f"<SimulationRun(dose={self.dose_mg}mg, status={self.status!r})>"
