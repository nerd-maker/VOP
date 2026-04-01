"""
Drug ORM model.
Tracks drug properties and CYP substrate flags critical for Indian population PK adjustments.
"""
import uuid
from datetime import datetime

from sqlalchemy import Column, String, Float, Boolean, DateTime, Text, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Drug(Base):
    __tablename__ = "drugs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    smiles = Column(Text, nullable=True)  # SMILES molecular notation
    molecular_weight = Column(Float, nullable=True)  # g/mol
    logP = Column(Float, nullable=True)  # lipophilicity
    pKa = Column(Float, nullable=True)  # acid dissociation constant
    protein_binding = Column(Float, nullable=True)  # % bound to plasma proteins

    # ── CYP substrate flags (critical for Indian population adjustment) ──
    cyp3a4_substrate = Column(Boolean, default=False)
    cyp2c19_substrate = Column(Boolean, default=False)   # HIGH PRIORITY: 29% poor met in India
    cyp2d6_substrate = Column(Boolean, default=False)
    cyp3a5_substrate = Column(Boolean, default=False)    # HIGH PRIORITY: 55% expressers in India
    nat2_substrate = Column(Boolean, default=False)      # CRITICAL: isoniazid + TB drugs
    pgp_substrate = Column(Boolean, default=False)       # P-glycoprotein efflux

    # ── Route and class ──
    drug_class = Column(String(100), nullable=True)      # TB / Antidiabetic / Cardiovascular
    admin_routes = Column(JSON, default=["oral"])         # ['oral','iv','im','transdermal']
    therapeutic_area = Column(String(200), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # ── Relationships ──
    project = relationship("Project", back_populates="drugs", lazy="selectin")
    simulations = relationship("Simulation", back_populates="drug", lazy="selectin")
    versions = relationship("DrugVersion", back_populates="drug", lazy="selectin", order_by="DrugVersion.version_number")

    def __repr__(self):
        return f"<Drug(name={self.name!r}, MW={self.molecular_weight})>"
