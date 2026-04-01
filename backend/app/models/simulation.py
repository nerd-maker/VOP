"""
Simulation job ORM model.
Tracks drug simulation requests, Celery task state, and stores PK result data.
"""
import uuid
from datetime import datetime

from sqlalchemy import Column, String, Float, DateTime, Text, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Simulation(Base):
    __tablename__ = "simulations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    drug_id = Column(UUID(as_uuid=True), ForeignKey("drugs.id"), nullable=False)
    population_id = Column(
        UUID(as_uuid=True),
        ForeignKey("indian_population_profiles.id"),
        nullable=True,
    )
    species = Column(String(50))  # rat_wistar / rabbit_nzw / human_indian / human_western
    dose_mg = Column(Float, nullable=False)
    admin_route = Column(String(50))  # oral / iv / im / transdermal
    duration_hr = Column(Float, default=24.0)
    status = Column(String(30), default="queued")  # queued / running / complete / failed / cancelled
    celery_task_id = Column(String(200), nullable=True)
    result_data = Column(JSON, nullable=True)  # PK curve data stored as JSON
    error_message = Column(Text, nullable=True)
    model_version = Column(String(50), default="stub_v0.1")  # audit trail for regulatory use
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    # ── Relationships ──
    drug = relationship("Drug", back_populates="simulations", lazy="selectin")

    def __repr__(self):
        return f"<Simulation(drug_id={self.drug_id}, status={self.status!r})>"
