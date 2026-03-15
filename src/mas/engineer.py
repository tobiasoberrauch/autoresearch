"""Engineer agent — simulation execution and digital twin interface."""
import logging

from src.mas.a2a import A2AProtocol

logger = logging.getLogger(__name__)


class EngineerAgent:
    """Executes simulations via the dispatcher and manages tier selection."""

    AGENT_TYPE = "engineer"

    def __init__(self, protocol: A2AProtocol):
        self.protocol = protocol
        self.agent_id = None
        self._dispatcher = None

    def _get_dispatcher(self):
        if self._dispatcher is None:
            from src.physics.dispatcher import SimulationDispatcher
            self._dispatcher = SimulationDispatcher()
        return self._dispatcher

    async def execute_simulation(self, composition: dict[str, float],
                                 domain: str, properties: list[str],
                                 tier: str = "auto",
                                 accuracy: str = "standard") -> dict:
        """Execute a simulation using the physics dispatcher."""
        from src.physics.tiers.base import SimulationInput

        dispatcher = self._get_dispatcher()
        selected_tier = dispatcher.select_tier(tier, accuracy, domain)
        tier_instance = dispatcher.get_tier(selected_tier, domain)

        if tier_instance is None:
            return {"status": "failed", "error": f"No tier '{selected_tier}' for domain '{domain}'"}

        sim_input = SimulationInput(
            composition=composition,
            material_domain=domain,
            requested_properties=properties,
        )

        valid, reason = await tier_instance.validate(sim_input)
        if not valid:
            return {"status": "failed", "error": reason}

        output = await tier_instance.simulate(sim_input)
        explainability = await tier_instance.explain(sim_input, output)

        return {
            "status": "completed",
            "tier": selected_tier,
            "property_values": output.property_values,
            "method_metadata": output.method_metadata,
            "explainability": explainability,
        }

    async def handle_message(self, message) -> dict:
        payload = message.payload if hasattr(message, 'payload') else message
        task = payload.get("task", "")

        if task == "execute_simulation":
            return await self.execute_simulation(
                payload.get("composition", {}),
                payload.get("domain", "polymer"),
                payload.get("properties", []),
            )

        return {"error": f"Unknown task: {task}"}
