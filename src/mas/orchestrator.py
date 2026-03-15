"""Orchestrator agent — task decomposition and workflow management."""
import logging
from uuid import uuid4

from src.mas.a2a import A2AProtocol, A2AMessage

logger = logging.getLogger(__name__)


class OrchestratorAgent:
    """Decomposes simulation requests and coordinates specialist agents."""

    AGENT_TYPE = "orchestrator"

    def __init__(self, protocol: A2AProtocol, registry=None):
        self.protocol = protocol
        self.registry = registry
        self.agent_id = None
        self._workflows: dict[str, dict] = {}

    async def handle_simulation_request(self, composition: dict[str, float],
                                        material_domain: str,
                                        requested_properties: list[str],
                                        accuracy_level: str = "standard") -> dict:
        """Decompose a simulation request into agent tasks."""
        workflow_id = str(uuid4())
        correlation_id = uuid4()

        workflow = {
            "id": workflow_id,
            "status": "running",
            "steps": [],
            "results": {},
        }
        self._workflows[workflow_id] = workflow

        # Step 1: Scientist selects method
        workflow["steps"].append("scientist_method_selection")
        self.protocol.send_message(
            self.agent_id or "orchestrator",
            "scientist",
            "task_assign",
            {
                "task": "select_simulation_method",
                "composition": composition,
                "domain": material_domain,
                "properties": requested_properties,
                "accuracy": accuracy_level,
            },
            correlation_id,
        )

        # Step 2: Engineer executes simulation
        workflow["steps"].append("engineer_simulation")
        self.protocol.send_message(
            self.agent_id or "orchestrator",
            "engineer",
            "task_assign",
            {
                "task": "execute_simulation",
                "composition": composition,
                "domain": material_domain,
                "properties": requested_properties,
            },
            correlation_id,
        )

        # Step 3: Analyst validates results
        workflow["steps"].append("analyst_validation")
        self.protocol.send_message(
            self.agent_id or "orchestrator",
            "analyst",
            "task_assign",
            {
                "task": "validate_results",
                "workflow_id": workflow_id,
            },
            correlation_id,
        )

        return {
            "workflow_id": workflow_id,
            "correlation_id": str(correlation_id),
            "steps": workflow["steps"],
            "status": "running",
        }

    def get_workflow_status(self, workflow_id: str) -> dict:
        return self._workflows.get(workflow_id, {"status": "not_found"})
