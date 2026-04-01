"""
SimulationBatch ORM model.
Groups multiple simulation runs for batch execution and comparison.
"""
import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.database import Base


class SimulationBatch(Base):
    __tablename__ = "simulation_batches"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)
    drug_version_id = Column(UUID(as_uuid=True), ForeignKey("drug_versions.id"), nullable=False, index=True)
    name = Column(String(300), nullable=True)
    batch_type = Column(String(50), default="population_comparison")
    species_list = Column(JSONB, nullable=False, default=list)
    status = Column(String(30), default="pending")  # pending / running / completed / failed
    celery_task_id = Column(String(200), nullable=True)
    result_data = Column(JSONB, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    project = relationship("Project", back_populates="simulation_batches", lazy="selectin")
    drug_version = relationship("DrugVersion", back_populates="simulation_batches", lazy="selectin")
    runs = relationship("SimulationRun", back_populates="batch", lazy="selectin")

    def __repr__(self):
        return f"<SimulationBatch(id={self.id}, status={self.status!r})>"
