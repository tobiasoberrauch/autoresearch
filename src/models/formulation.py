import enum
import uuid
from datetime import datetime
from typing import Optional, List

from sqlalchemy import String, Text, Enum, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from pgvector.sqlalchemy import Vector

from src.models.base import Base, TimestampMixin


class ProductionStatus(str, enum.Enum):
    draft = "draft"
    validated = "validated"
    production = "production"
    deprecated = "deprecated"


class SourceType(str, enum.Enum):
    lims = "lims"
    csv_import = "csv_import"
    pdf_extraction = "pdf_extraction"
    manual = "manual"


class MaterialFormulation(TimestampMixin, Base):
    __tablename__ = "material_formulations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    application_domain: Mapped[str] = mapped_column(String(255), nullable=False)
    production_status: Mapped[ProductionStatus] = mapped_column(
        Enum(ProductionStatus), nullable=False, default=ProductionStatus.draft
    )
    source_type: Mapped[SourceType] = mapped_column(
        Enum(SourceType), nullable=False
    )
    source_reference: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    embedding = mapped_column(Vector(512), nullable=True)

    # Relationships
    ingredients: Mapped[List["FormulationIngredient"]] = relationship(
        "FormulationIngredient", back_populates="formulation", cascade="all, delete-orphan"
    )
    measured_properties: Mapped[List["MeasuredProperty"]] = relationship(
        "MeasuredProperty", back_populates="formulation", cascade="all, delete-orphan"
    )
    discovery_sessions: Mapped[List["DiscoverySession"]] = relationship(
        "DiscoverySession",
        back_populates="input_formulation",
        foreign_keys="DiscoverySession.input_formulation_id",
    )
    candidates: Mapped[List["DiscoverySessionCandidate"]] = relationship(
        "DiscoverySessionCandidate", back_populates="formulation"
    )
