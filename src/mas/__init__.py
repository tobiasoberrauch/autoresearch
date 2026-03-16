try:
    from .orchestrator import OrchestratorAgent
except ImportError:
    OrchestratorAgent = None

try:
    from .scientist import ScientistAgent
except ImportError:
    ScientistAgent = None

try:
    from .engineer import EngineerAgent
except ImportError:
    EngineerAgent = None

try:
    from .analyst import AnalystAgent
except ImportError:
    AnalystAgent = None

try:
    from .executor import ExecutorAgent
except ImportError:
    ExecutorAgent = None

try:
    from .registry import AgentRegistry
except ImportError:
    AgentRegistry = None

try:
    from .a2a import A2AProtocol, AgentCard, A2AMessage
except ImportError:
    A2AProtocol = None
    AgentCard = None
    A2AMessage = None

__all__ = [
    "OrchestratorAgent",
    "ScientistAgent",
    "EngineerAgent",
    "AnalystAgent",
    "ExecutorAgent",
    "AgentRegistry",
    "A2AProtocol",
    "AgentCard",
    "A2AMessage",
]
