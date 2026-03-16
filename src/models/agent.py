import uuid
from datetime import datetime
from typing import Optional, Any, List

from sqlalchemy import (
    String,
    ForeignKey,
    DateTime,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB

from src.models.base import Base, TimestampMixin


class SimulationAgent(TimestampMixin, Base):
    __tablename__ = "simulation_agents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    agent_type: Mapped[str] = mapped_column(String, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String, default="idle")
    capabilities: Mapped[Any] = mapped_column(JSONB, nullable=False)
    a2a_endpoint: Mapped[str] = mapped_column(String(512), nullable=False)
    current_task_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    last_heartbeat: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    config: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)

    # Relationships
    sent_messages: Mapped[List["AgentMessage"]] = relationship(
        "AgentMessage",
        back_populates="from_agent",
        foreign_keys="AgentMessage.from_agent_id",
    )
    received_messages: Mapped[List["AgentMessage"]] = relationship(
        "AgentMessage",
        back_populates="to_agent",
        foreign_keys="AgentMessage.to_agent_id",
    )


class AgentMessage(Base):
    __tablename__ = "agent_messages"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    from_agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("simulation_agents.id", ondelete="CASCADE"),
        nullable=False,
    )
    to_agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("simulation_agents.id", ondelete="CASCADE"),
        nullable=False,
    )
    message_type: Mapped[str] = mapped_column(String, nullable=False)
    payload: Mapped[Any] = mapped_column(JSONB, nullable=False)
    correlation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    from_agent: Mapped["SimulationAgent"] = relationship(
        "SimulationAgent",
        back_populates="sent_messages",
        foreign_keys=[from_agent_id],
    )
    to_agent: Mapped["SimulationAgent"] = relationship(
        "SimulationAgent",
        back_populates="received_messages",
        foreign_keys=[to_agent_id],
    )
