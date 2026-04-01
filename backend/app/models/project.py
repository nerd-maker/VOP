"""
Project ORM model.
Projects group drugs, simulations, and analysis into workspaces.
"""
import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(300), nullable=False, index=True)
    description = Column(Text, nullable=True)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    owner = relationship("User", lazy="selectin")
    drugs = relationship("Drug", back_populates="project", lazy="selectin")
    simulation_batches = relationship("SimulationBatch", back_populates="project", lazy="selectin")

    def __repr__(self):
        return f"<Project(name={self.name!r})>"
