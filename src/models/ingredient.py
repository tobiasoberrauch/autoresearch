import enum
import uuid
from decimal import Decimal
from typing import Optional, List, Any

from sqlalchemy import String, Numeric, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB

from src.models.base import Base, TimestampMixin


class AvailabilityStatus(str, enum.Enum):
    available = "available"
    limited = "limited"
    discontinued = "discontinued"
    banned = "banned"


class Ingredient(TimestampMixin, Base):
    __tablename__ = "ingredients"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    cas_number: Mapped[Optional[str]] = mapped_column(
        String(50), unique=True, nullable=True
    )
    chemical_formula: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    category: Mapped[str] = mapped_column(String(255), nullable=False)
    cost_per_kg: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 4), nullable=True
    )
    availability_status: Mapped[AvailabilityStatus] = mapped_column(
        Enum(AvailabilityStatus), nullable=False, default=AvailabilityStatus.available
    )
    supplier_info: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)

    # Relationships
    formulation_ingredients: Mapped[List["FormulationIngredient"]] = relationship(
        "FormulationIngredient", back_populates="ingredient"
    )
    toxicity_profile: Mapped[Optional["ToxicityProfile"]] = relationship(
        "ToxicityProfile", back_populates="ingredient", uselist=False
    )
    regulatory_statuses: Mapped[List["RegulatoryStatus"]] = relationship(
        "RegulatoryStatus", back_populates="ingredient"
    )
    discovery_sessions: Mapped[List["DiscoverySession"]] = relationship(
        "DiscoverySession",
        back_populates="ingredient_to_replace",
        foreign_keys="DiscoverySession.ingredient_to_replace_id",
    )
