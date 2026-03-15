from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime


class AgentSkill(BaseModel):
    id: str
    name: str


class AgentCapabilities(BaseModel):
    streaming: bool = True
    pushNotifications: bool = False


class AgentCardResponse(BaseModel):
    name: str
    description: str
    url: str
    version: str = "1.0.0"
    capabilities: AgentCapabilities
    skills: list[AgentSkill]
    authentication: dict = {"schemes": ["bearer"]}


class AgentResponse(BaseModel):
    id: UUID
    agent_type: str
    name: str
    status: str
    capabilities: list[str]
    a2a_endpoint: str
    last_heartbeat: Optional[datetime] = None


class AgentListResponse(BaseModel):
    agents: list[AgentResponse]
