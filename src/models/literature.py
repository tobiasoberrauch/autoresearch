import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Any

from sqlalchemy import String, Text, Numeric, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB

from src.models.base import Base, TimestampMixin


class LiteratureReference(TimestampMixin, Base):
    __tablename__ = "literature_references"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    authors: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    doi: Mapped[Optional[str]] = mapped_column(String(255), unique=True, nullable=True)
    source: Mapped[str] = mapped_column(String(255), nullable=False)
    abstract: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    relevance_score: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(5, 4), nullable=True
    )
    extracted_properties: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    extracted_methods: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    indexed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    # Relationships
    candidates: Mapped[List["DiscoverySessionCandidate"]] = relationship(
        "DiscoverySessionCandidate",
        secondary="candidate_literature_references",
        back_populates="literature_references",
    )
