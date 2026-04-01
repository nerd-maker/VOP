"""
DrugVersion ORM model.
Immutable parameter snapshots for audit trail and regulatory traceability.
Each version captures the drug's properties at a point in time.
"""
import uuid
from datetime import datetime

from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.database import Base


class DrugVersion(Base):
    __tablename__ = "drug_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    drug_id = Column(UUID(as_uuid=True), ForeignKey("drugs.id"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    # Immutable JSONB snapshot of all drug parameters at this version
    parameters = Column(JSONB, nullable=False)
    changelog = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    drug = relationship("Drug", back_populates="versions", lazy="selectin")
    simulation_batches = relationship("SimulationBatch", back_populates="drug_version", lazy="selectin")

    def __repr__(self):
        return f"<DrugVersion(drug_id={self.drug_id}, v={self.version_number})>"
