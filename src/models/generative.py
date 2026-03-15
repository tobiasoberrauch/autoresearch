import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional, Any, List

from sqlalchemy import (
    String,
    Integer,
    Numeric,
    Boolean,
    ForeignKey,
    DateTime,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB

from src.models.base import Base, TimestampMixin


class GenerativeEngine(TimestampMixin, Base):
    __tablename__ = "generative_engines"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    engine_type: Mapped[str] = mapped_column(String, nullable=False)
    material_domain: Mapped[str] = mapped_column(String, nullable=False)
    model_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    config: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    throughput_target: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    generation_requests: Mapped[List["GenerationRequest"]] = relationship(
        "GenerationRequest", back_populates="engine"
    )


class GenerationRequest(Base):
    __tablename__ = "generation_requests"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("discovery_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    engine_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("generative_engines.id", ondelete="CASCADE"),
        nullable=False,
    )
    target_properties: Mapped[Any] = mapped_column(JSONB, nullable=False)
    constraints: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    num_candidates: Mapped[int] = mapped_column(Integer, default=100)
    status: Mapped[str] = mapped_column(String, default="queued")
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    session: Mapped["DiscoverySession"] = relationship(
        "DiscoverySession", foreign_keys=[session_id]
    )
    engine: Mapped["GenerativeEngine"] = relationship(
        "GenerativeEngine", back_populates="generation_requests"
    )
    candidates: Mapped[List["GeneratedCandidate"]] = relationship(
        "GeneratedCandidate", back_populates="request"
    )


class GeneratedCandidate(Base):
    __tablename__ = "generated_candidates"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    request_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("generation_requests.id", ondelete="CASCADE"),
        nullable=False,
    )
    composition: Mapped[Any] = mapped_column(JSONB, nullable=False)
    generation_score: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 6), nullable=True
    )
    provenance: Mapped[str] = mapped_column(String, nullable=False)
    simulation_job_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("simulation_jobs.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    request: Mapped["GenerationRequest"] = relationship(
        "GenerationRequest", back_populates="candidates"
    )
    simulation_job: Mapped[Optional["SimulationJob"]] = relationship(
        "SimulationJob", foreign_keys=[simulation_job_id]
    )
