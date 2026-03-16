import uuid
from datetime import datetime
from typing import Optional, Any

from sqlalchemy import (
    String,
    Text,
    Integer,
    Boolean,
    ForeignKey,
    DateTime,
    UniqueConstraint,
    Index,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB

from src.models.base import Base, TimestampMixin


class SimulationJob(TimestampMixin, Base):
    __tablename__ = "simulation_jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("discovery_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    composition_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    composition: Mapped[Any] = mapped_column(JSONB, nullable=False)
    material_domain: Mapped[str] = mapped_column(String, nullable=False)
    requested_properties: Mapped[Any] = mapped_column(JSONB, nullable=False)
    tier: Mapped[str] = mapped_column(String, nullable=False)
    detailed_method: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False, default="queued")
    priority: Mapped[int] = mapped_column(Integer, default=0)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=1800)
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    runtime_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    session: Mapped[Optional["DiscoverySession"]] = relationship(
        "DiscoverySession", foreign_keys=[session_id]
    )
    result: Mapped[Optional["SimulationResult"]] = relationship(
        "SimulationResult", back_populates="job", uselist=False
    )


class SimulationBackend(TimestampMixin, Base):
    __tablename__ = "simulation_backends"
    __table_args__ = (
        UniqueConstraint(
            "material_domain",
            "tier",
            "simulation_type",
            name="uq_backend_domain_tier_type",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    material_domain: Mapped[str] = mapped_column(String, nullable=False)
    tier: Mapped[str] = mapped_column(String, nullable=False)
    simulation_type: Mapped[str] = mapped_column(String, nullable=False)
    supported_properties: Mapped[Any] = mapped_column(JSONB, nullable=False)
    accuracy_level: Mapped[str] = mapped_column(String, default="standard")
    max_timeout_seconds: Mapped[int] = mapped_column(Integer, default=1800)
    max_concurrent_jobs: Mapped[int] = mapped_column(Integer, default=5)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    config: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)


class SimulationResult(Base):
    __tablename__ = "simulation_results"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("simulation_jobs.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    property_values: Mapped[Any] = mapped_column(JSONB, nullable=False)
    method_metadata: Mapped[Any] = mapped_column(JSONB, nullable=False)
    tier_used: Mapped[str] = mapped_column(String, nullable=False)
    is_partial: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    job: Mapped["SimulationJob"] = relationship(
        "SimulationJob", back_populates="result"
    )
    explainability_report: Mapped[Optional["ExplainabilityReport"]] = relationship(
        "ExplainabilityReport", back_populates="result", uselist=False
    )
    cache_entries: Mapped[list["SimulationCache"]] = relationship(
        "SimulationCache", back_populates="result"
    )


class ExplainabilityReport(Base):
    __tablename__ = "explainability_reports"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    result_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("simulation_results.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    report_type: Mapped[str] = mapped_column(String, nullable=False)
    feature_importances: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    equation_chain: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    convergence_data: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    compliance_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    result: Mapped["SimulationResult"] = relationship(
        "SimulationResult", back_populates="explainability_report"
    )


class SimulationCache(Base):
    __tablename__ = "simulation_cache"
    __table_args__ = (
        UniqueConstraint(
            "composition_hash", "tier", name="uq_cache_composition_tier"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    composition_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    tier: Mapped[str] = mapped_column(String, nullable=False)
    result_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("simulation_results.id", ondelete="CASCADE"),
        nullable=False,
    )
    hit_count: Mapped[int] = mapped_column(Integer, default=0)
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    result: Mapped["SimulationResult"] = relationship(
        "SimulationResult", back_populates="cache_entries"
    )
