"""SearchQuery model — cached search with keywords, domain, and linked data sources."""
import uuid
from datetime import datetime
from typing import Optional, Any

from sqlalchemy import String, Integer, DateTime, Table, Column, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB

from src.models.base import Base


search_query_sources = Table(
    "search_query_sources",
    Base.metadata,
    Column(
        "search_query_id",
        UUID(as_uuid=True),
        ForeignKey("search_queries.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "data_source_id",
        UUID(as_uuid=True),
        ForeignKey("data_sources.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class SearchQuery(Base):
    __tablename__ = "search_queries"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    keywords: Mapped[str] = mapped_column(String(1024), nullable=False)
    domain: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    platforms: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    result_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    data_sources: Mapped[list["DataSource"]] = relationship(
        "DataSource", secondary=search_query_sources, lazy="selectin"
    )
