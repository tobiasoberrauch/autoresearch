import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional, Any

from sqlalchemy import (
    String,
    Text,
    Integer,
    Numeric,
    ForeignKey,
    DateTime,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB

from src.models.base import Base


class RegulatoryProfile(Base):
    __tablename__ = "regulatory_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    result_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("simulation_results.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    reach_flags: Mapped[Any] = mapped_column(JSONB, nullable=False)
    cbam_co2e_per_kg: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 4), nullable=True
    )
    dpp_readiness_score: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    overall_compliance: Mapped[str] = mapped_column(String, nullable=False)
    flagged_reasons: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    result: Mapped["SimulationResult"] = relationship(
        "SimulationResult", foreign_keys=[result_id]
    )
