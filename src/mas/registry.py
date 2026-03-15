"""Agent registry for MAS agent management."""
import logging
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4

from src.mas.a2a import AgentCard, A2AProtocol

logger = logging.getLogger(__name__)


class AgentEntry:
    """Registered agent entry."""

    def __init__(self, agent_id: str, agent_type: str, name: str,
                 card: AgentCard, handler=None):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.name = name
        self.card = card
        self.status = "idle"
        self.current_task_id: Optional[str] = None
        self.last_heartbeat = datetime.now(timezone.utc)
        self.handler = handler

    def to_dict(self) -> dict:
        return {
            "id": self.agent_id,
            "agent_type": self.agent_type,
            "name": self.name,
            "status": self.status,
            "capabilities": self.card.skills,
            "a2a_endpoint": self.card.url,
            "last_heartbeat": self.last_heartbeat.isoformat(),
        }


class AgentRegistry:
    """Manages registration and discovery of MAS agents."""

    def __init__(self):
        self._agents: dict[str, AgentEntry] = {}
        self.protocol = A2AProtocol()

    def register(self, agent_type: str, name: str, card: AgentCard,
                 handler=None) -> str:
        """Register a new agent. Returns agent_id."""
        agent_id = f"{agent_type}-{uuid4().hex[:8]}"
        entry = AgentEntry(agent_id, agent_type, name, card, handler)
        self._agents[agent_id] = entry

        if handler:
            self.protocol.register_handler(agent_id, handler)

        logger.info(f"Registered agent: {name} ({agent_type}) as {agent_id}")
        return agent_id

    def get_agent(self, agent_id: str) -> Optional[AgentEntry]:
        return self._agents.get(agent_id)

    def get_agents_by_type(self, agent_type: str) -> list[AgentEntry]:
        return [a for a in self._agents.values() if a.agent_type == agent_type]

    def get_available_agent(self, agent_type: str) -> Optional[AgentEntry]:
        """Get an idle agent of the given type."""
        for agent in self.get_agents_by_type(agent_type):
            if agent.status == "idle":
                return agent
        return None

    def list_agents(self) -> list[dict]:
        return [a.to_dict() for a in self._agents.values()]

    def update_status(self, agent_id: str, status: str, task_id: str | None = None) -> None:
        agent = self._agents.get(agent_id)
        if agent:
            agent.status = status
            agent.current_task_id = task_id
            agent.last_heartbeat = datetime.now(timezone.utc)

    def heartbeat(self, agent_id: str) -> None:
        agent = self._agents.get(agent_id)
        if agent:
            agent.last_heartbeat = datetime.now(timezone.utc)
