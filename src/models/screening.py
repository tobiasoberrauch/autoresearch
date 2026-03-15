import enum
import uuid
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, Any

from sqlalchemy import (
    String,
    Text,
    Numeric,
    Boolean,
    Enum,
    ForeignKey,
    DateTime,
    Date,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB

from src.models.base import Base, TimestampMixin


class RegulatoryStatusEnum(str, enum.Enum):
    approved = "approved"
    restricted = "restricted"
    banned = "banned"
    under_review = "under_review"


class ToxicityProfile(TimestampMixin, Base):
    __tablename__ = "toxicity_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    ingredient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ingredients.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    ghs_classifications: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    ld50_oral: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 4), nullable=True)
    ld50_dermal: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 4), nullable=True
    )
    is_carcinogenic: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    is_mutagenic: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    is_reprotoxic: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    svhc_listed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    exposure_limits: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    last_checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    source: Mapped[str] = mapped_column(String(512), nullable=False)
    cache_stale: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    ingredient: Mapped["Ingredient"] = relationship(
        "Ingredient", back_populates="toxicity_profile"
    )


class RegulatoryStatus(TimestampMixin, Base):
    __tablename__ = "regulatory_statuses"
    __table_args__ = (
        UniqueConstraint(
            "ingredient_id", "jurisdiction", name="uq_regulatory_ingredient_jurisdiction"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    ingredient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ingredients.id", ondelete="CASCADE"),
        nullable=False,
    )
    jurisdiction: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[RegulatoryStatusEnum] = mapped_column(
        Enum(RegulatoryStatusEnum), nullable=False
    )
    restriction_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    effective_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    last_checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    cache_stale: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    ingredient: Mapped["Ingredient"] = relationship(
        "Ingredient", back_populates="regulatory_statuses"
    )
