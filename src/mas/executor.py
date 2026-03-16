"""Executor agent — self-driving lab interface stub."""
import logging

from src.mas.a2a import A2AProtocol

logger = logging.getLogger(__name__)


class ExecutorAgent:
    """Interface for self-driving labs and robotics (stub implementation).

    Actual lab control is out of scope — this agent provides the integration
    point for future physical validation workflows.
    """

    AGENT_TYPE = "executor"

    def __init__(self, protocol: A2AProtocol):
        self.protocol = protocol
        self.agent_id = None

    async def submit_for_physical_test(self, composition: dict[str, float],
                                        properties_to_measure: list[str]) -> dict:
        """Submit a candidate for physical lab testing (stub)."""
        logger.info(f"Executor: Lab test requested for composition with {len(composition)} ingredients")
        return {
            "status": "queued",
            "message": "Physical testing interface not connected. Candidate queued for manual review.",
            "composition": composition,
            "properties_requested": properties_to_measure,
            "lab_available": False,
        }

    async def get_lab_results(self, test_id: str) -> dict:
        """Get physical test results (stub)."""
        return {
            "status": "pending",
            "message": "No lab connection configured.",
            "test_id": test_id,
        }

    async def handle_message(self, message) -> dict:
        payload = message.payload if hasattr(message, 'payload') else message
        task = payload.get("task", "")

        if task == "submit_physical_test":
            return await self.submit_for_physical_test(
                payload.get("composition", {}),
                payload.get("properties", []),
            )
        elif task == "get_results":
            return await self.get_lab_results(payload.get("test_id", ""))

        return {"error": f"Unknown task: {task}"}
