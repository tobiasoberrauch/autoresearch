import enum
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Any

from sqlalchemy import (
    String,
    Text,
    Integer,
    Numeric,
    Boolean,
    Enum,
    ForeignKey,
    DateTime,
    Table,
    Column,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB

from src.models.base import Base, TimestampMixin


class SessionType(str, enum.Enum):
    optimization = "optimization"
    substitution = "substitution"
    discovery = "discovery"
    customer_response = "customer_response"


class SessionStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class OptimizationDirection(str, enum.Enum):
    minimize = "minimize"
    maximize = "maximize"
    target = "target"


class ToxicityStatus(str, enum.Enum):
    clear = "clear"
    flagged = "flagged"
    unknown = "unknown"
    pending = "pending"


class UserFeedback(str, enum.Enum):
    accepted = "accepted"
    rejected = "rejected"
    modified = "modified"
    pending = "pending"


class PredictionMethod(str, enum.Enum):
    ml_model = "ml_model"
    physics_simulation = "physics_simulation"
    literature = "literature"
    hybrid = "hybrid"


# Association table for candidate <-> literature reference many-to-many
candidate_literature_reference = Table(
    "candidate_literature_references",
    Base.metadata,
    Column(
        "candidate_id",
        UUID(as_uuid=True),
        ForeignKey("discovery_session_candidates.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "literature_reference_id",
        UUID(as_uuid=True),
        ForeignKey("literature_references.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class DiscoverySession(TimestampMixin, Base):
    __tablename__ = "discovery_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    session_type: Mapped[SessionType] = mapped_column(
        Enum(SessionType), nullable=False
    )
    input_description: Mapped[str] = mapped_column(Text, nullable=False)
    input_formulation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("material_formulations.id", ondelete="SET NULL"),
        nullable=True,
    )
    ingredient_to_replace_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ingredients.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[SessionStatus] = mapped_column(
        Enum(SessionStatus), nullable=False, default=SessionStatus.pending
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    parameters: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="discovery_sessions")
    input_formulation: Mapped[Optional["MaterialFormulation"]] = relationship(
        "MaterialFormulation",
        back_populates="discovery_sessions",
        foreign_keys=[input_formulation_id],
    )
    ingredient_to_replace: Mapped[Optional["Ingredient"]] = relationship(
        "Ingredient",
        back_populates="discovery_sessions",
        foreign_keys=[ingredient_to_replace_id],
    )
    property_targets: Mapped[List["PropertyTarget"]] = relationship(
        "PropertyTarget", back_populates="session", cascade="all, delete-orphan"
    )
    candidates: Mapped[List["DiscoverySessionCandidate"]] = relationship(
        "DiscoverySessionCandidate",
        back_populates="session",
        cascade="all, delete-orphan",
    )


class PropertyTarget(TimestampMixin, Base):
    __tablename__ = "property_targets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("discovery_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    property_type: Mapped[str] = mapped_column(String(255), nullable=False)
    target_value: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    tolerance_low: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    tolerance_high: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False)
    priority_weight: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, default=Decimal("1.0")
    )
    direction: Mapped[OptimizationDirection] = mapped_column(
        Enum(OptimizationDirection), nullable=False
    )

    # Relationships
    session: Mapped["DiscoverySession"] = relationship(
        "DiscoverySession", back_populates="property_targets"
    )


class DiscoverySessionCandidate(TimestampMixin, Base):
    __tablename__ = "discovery_session_candidates"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("discovery_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    formulation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("material_formulations.id", ondelete="SET NULL"),
        nullable=True,
    )
    proposed_composition: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    overall_score: Mapped[Decimal] = mapped_column(Numeric(10, 6), nullable=False)
    toxicity_status: Mapped[ToxicityStatus] = mapped_column(
        Enum(ToxicityStatus), nullable=False, default=ToxicityStatus.unknown
    )
    toxicity_details: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    pareto_front: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    user_feedback: Mapped[Optional[UserFeedback]] = mapped_column(
        Enum(UserFeedback), nullable=True
    )
    feedback_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    session: Mapped["DiscoverySession"] = relationship(
        "DiscoverySession", back_populates="candidates"
    )
    formulation: Mapped[Optional["MaterialFormulation"]] = relationship(
        "MaterialFormulation", back_populates="candidates"
    )
    predictions: Mapped[List["CandidatePrediction"]] = relationship(
        "CandidatePrediction",
        back_populates="candidate",
        cascade="all, delete-orphan",
    )
    literature_references: Mapped[List["LiteratureReference"]] = relationship(
        "LiteratureReference",
        secondary=candidate_literature_reference,
        back_populates="candidates",
    )


class CandidatePrediction(TimestampMixin, Base):
    __tablename__ = "candidate_predictions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("discovery_session_candidates.id", ondelete="CASCADE"),
        nullable=False,
    )
    property_type: Mapped[str] = mapped_column(String(255), nullable=False)
    predicted_value: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    confidence_low: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    confidence_high: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    prediction_method: Mapped[PredictionMethod] = mapped_column(
        Enum(PredictionMethod), nullable=False
    )
    unit: Mapped[str] = mapped_column(String(50), nullable=False)

    # Relationships
    candidate: Mapped["DiscoverySessionCandidate"] = relationship(
        "DiscoverySessionCandidate", back_populates="predictions"
    )
