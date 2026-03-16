import uuid
from typing import Optional, List, Any

from sqlalchemy import String, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB

from src.models.base import Base, TimestampMixin


class Role(TimestampMixin, Base):
    __tablename__ = "roles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    visible_fields: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    can_view_compositions: Mapped[bool] = mapped_column(Boolean, nullable=False)
    can_view_raw_data: Mapped[bool] = mapped_column(Boolean, nullable=False)
    can_submit_feedback: Mapped[bool] = mapped_column(Boolean, nullable=False)
    can_run_discovery: Mapped[bool] = mapped_column(Boolean, nullable=False)

    # Relationships
    users: Mapped[List["User"]] = relationship("User", back_populates="role")


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    external_id: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("roles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    department: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Relationships
    role: Mapped["Role"] = relationship("Role", back_populates="users")
    discovery_sessions: Mapped[List["DiscoverySession"]] = relationship(
        "DiscoverySession", back_populates="user"
    )
