import enum
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import String, Numeric, Enum, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from src.models.base import Base, TimestampMixin


class ConfidenceLevel(str, enum.Enum):
    measured = "measured"
    interpolated = "interpolated"
    estimated = "estimated"


class MeasuredProperty(TimestampMixin, Base):
    __tablename__ = "measured_properties"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    formulation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("material_formulations.id", ondelete="CASCADE"),
        nullable=False,
    )
    property_type: Mapped[str] = mapped_column(String(255), nullable=False)
    value: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False)
    measurement_method: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True
    )
    temperature_c: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(8, 2), nullable=True
    )
    confidence: Mapped[Optional[ConfidenceLevel]] = mapped_column(
        Enum(ConfidenceLevel), nullable=True
    )
    source: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    measured_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    formulation: Mapped["MaterialFormulation"] = relationship(
        "MaterialFormulation", back_populates="measured_properties"
    )
