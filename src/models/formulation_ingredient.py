import uuid
from decimal import Decimal
from typing import Optional

from sqlalchemy import String, Numeric, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from src.models.base import Base, TimestampMixin


class FormulationIngredient(TimestampMixin, Base):
    __tablename__ = "formulation_ingredients"
    __table_args__ = (
        CheckConstraint(
            "percentage >= 0 AND percentage <= 100",
            name="ck_formulation_ingredients_percentage_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    formulation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("material_formulations.id", ondelete="CASCADE"),
        nullable=False,
    )
    ingredient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ingredients.id", ondelete="CASCADE"),
        nullable=False,
    )
    percentage: Mapped[Decimal] = mapped_column(Numeric(7, 4), nullable=False)
    role: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Relationships
    formulation: Mapped["MaterialFormulation"] = relationship(
        "MaterialFormulation", back_populates="ingredients"
    )
    ingredient: Mapped["Ingredient"] = relationship(
        "Ingredient", back_populates="formulation_ingredients"
    )
