from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID


@dataclass
class SessionContext:
    session_id: UUID
    user_role: str
    cache_policy: str = "normal"  # normal, force_refresh, cache_only


@dataclass
class Warning:
    type: str
    service: str | None = None
    message: str = ""
    cache_age_hours: int | None = None


@dataclass
class ToolResult:
    success: bool
    data: dict[str, Any]
    warnings: list[Warning] = field(default_factory=list)
    source: str = "live"  # live, cached, fallback


class AgentTool(ABC):
    name: str
    description: str

    @abstractmethod
    async def execute(self, input: dict[str, Any], context: SessionContext) -> ToolResult:
        ...


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, AgentTool] = {}

    def register(self, tool: AgentTool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> AgentTool:
        if name not in self._tools:
            raise KeyError(f"Tool '{name}' not registered")
        return self._tools[name]

    def list_tools(self) -> list[str]:
        return list(self._tools.keys())

    @property
    def all(self) -> dict[str, AgentTool]:
        return dict(self._tools)
