"""Agent API routes."""
import logging

from fastapi import APIRouter, HTTPException

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agents", tags=["agents"])


def _get_registry():
    """Lazy import MAS registry to avoid circular imports."""
    from src.mas.registry import AgentRegistry
    return AgentRegistry()


_registry_instance = None


def get_registry():
    global _registry_instance
    if _registry_instance is None:
        _registry_instance = _get_registry()
    return _registry_instance


@router.get("/")
async def list_agents():
    """List registered MAS agents. T082-T084."""
    try:
        registry = get_registry()
        agents = registry.list_agents()
    except Exception as e:
        logger.warning(f"Failed to load agent registry: {e}")
        agents = []

    return {
        "agents": [
            {
                "id": agent.get("id", ""),
                "agent_type": agent.get("agent_type", ""),
                "name": agent.get("name", ""),
                "status": agent.get("status", "unknown"),
                "capabilities": agent.get("capabilities", []),
                "a2a_endpoint": agent.get("a2a_endpoint"),
                "last_heartbeat": agent.get("last_heartbeat"),
            }
            for agent in agents
        ],
    }


@router.get("/{agent_id}/card")
async def get_agent_card(agent_id: str):
    """Get A2A Agent Card for a specific agent. T082-T084."""
    try:
        registry = get_registry()
        agent = registry.get_agent(agent_id)
    except Exception as e:
        logger.warning(f"Failed to load agent {agent_id}: {e}")
        agent = None

    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    return {
        "name": agent.get("name", ""),
        "description": agent.get("description", ""),
        "url": agent.get("a2a_endpoint", ""),
        "version": agent.get("version", "0.1.0"),
        "capabilities": agent.get("capabilities", []),
        "skills": agent.get("skills", []),
        "authentication": agent.get("authentication", {}),
    }
