"""Agent-to-Agent (A2A) protocol implementation."""
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4
from typing import Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class AgentCard:
    """A2A Agent Card — describes an agent's capabilities."""
    name: str
    description: str
    url: str
    version: str = "1.0.0"
    capabilities: dict = field(default_factory=lambda: {"streaming": True, "pushNotifications": False})
    skills: list[dict] = field(default_factory=list)
    authentication: dict = field(default_factory=lambda: {"schemes": ["bearer"]})

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "url": self.url,
            "version": self.version,
            "capabilities": self.capabilities,
            "skills": self.skills,
            "authentication": self.authentication,
        }


@dataclass
class A2AMessage:
    """Structured message for agent-to-agent communication."""
    id: UUID = field(default_factory=uuid4)
    from_agent: str = ""
    to_agent: str = ""
    message_type: str = "task_assign"  # task_assign, task_result, status_update, handoff
    payload: dict = field(default_factory=dict)
    correlation_id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "message_type": self.message_type,
            "payload": self.payload,
            "correlation_id": str(self.correlation_id),
            "created_at": self.created_at.isoformat(),
        }


class A2AProtocol:
    """Agent-to-Agent communication protocol handler."""

    def __init__(self):
        self._message_log: list[A2AMessage] = []
        self._handlers: dict[str, list] = {}

    def send_message(self, from_agent: str, to_agent: str,
                     message_type: str, payload: dict,
                     correlation_id: UUID | None = None) -> A2AMessage:
        """Send a message between agents."""
        msg = A2AMessage(
            from_agent=from_agent,
            to_agent=to_agent,
            message_type=message_type,
            payload=payload,
            correlation_id=correlation_id or uuid4(),
        )
        self._message_log.append(msg)

        # Notify handlers
        for handler in self._handlers.get(to_agent, []):
            handler(msg)

        logger.debug(f"A2A: {from_agent} → {to_agent} [{message_type}]")
        return msg

    def register_handler(self, agent_id: str, handler) -> None:
        """Register a message handler for an agent."""
        if agent_id not in self._handlers:
            self._handlers[agent_id] = []
        self._handlers[agent_id].append(handler)

    def get_messages(self, agent_id: str, message_type: str | None = None) -> list[A2AMessage]:
        """Get messages for an agent, optionally filtered by type."""
        msgs = [m for m in self._message_log if m.to_agent == agent_id]
        if message_type:
            msgs = [m for m in msgs if m.message_type == message_type]
        return msgs

    def get_conversation(self, correlation_id: UUID) -> list[A2AMessage]:
        """Get all messages in a conversation."""
        return [m for m in self._message_log if m.correlation_id == correlation_id]
