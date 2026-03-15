"""Scientist agent — method selection, literature retrieval, GAN steering."""
import logging

from src.mas.a2a import A2AProtocol

logger = logging.getLogger(__name__)


class ScientistAgent:
    """Selects simulation methods and steers generative models."""

    AGENT_TYPE = "scientist"

    # Method selection rules by domain and accuracy
    METHOD_MAP = {
        ("polymer", "screening"): {"tier": "pinns", "method": "physics_informed_nn"},
        ("polymer", "standard"): {"tier": "group_contribution", "method": "van_krevelen"},
        ("polymer", "high"): {"tier": "detailed", "method": "lammps_md"},
        ("inorganic", "screening"): {"tier": "pinns", "method": "physics_informed_nn"},
        ("inorganic", "standard"): {"tier": "group_contribution", "method": "empirical"},
        ("inorganic", "high"): {"tier": "detailed", "method": "dft"},
        ("alloy", "screening"): {"tier": "pinns", "method": "physics_informed_nn"},
        ("alloy", "standard"): {"tier": "group_contribution", "method": "mixing_rules"},
        ("alloy", "high"): {"tier": "detailed", "method": "calphad"},
        ("ceramic", "screening"): {"tier": "pinns", "method": "physics_informed_nn"},
        ("ceramic", "standard"): {"tier": "group_contribution", "method": "empirical_oxide"},
        ("ceramic", "high"): {"tier": "detailed", "method": "thermochemical"},
    }

    def __init__(self, protocol: A2AProtocol):
        self.protocol = protocol
        self.agent_id = None

    def select_method(self, domain: str, accuracy: str,
                      properties: list[str]) -> dict:
        """Select the best simulation method for the request."""
        key = (domain, accuracy)
        method = self.METHOD_MAP.get(key)

        if method is None:
            # Default to group_contribution for unknown combinations
            method = {"tier": "group_contribution", "method": "generic"}
            logger.warning(f"No method map for ({domain}, {accuracy}). Using default.")

        return {
            "recommended_tier": method["tier"],
            "recommended_method": method["method"],
            "domain": domain,
            "accuracy_level": accuracy,
            "properties": properties,
            "rationale": f"Selected {method['method']} for {domain} at {accuracy} accuracy",
        }

    async def handle_message(self, message) -> dict:
        """Handle incoming A2A messages."""
        payload = message.payload if hasattr(message, 'payload') else message
        task = payload.get("task", "")

        if task == "select_simulation_method":
            return self.select_method(
                payload.get("domain", "polymer"),
                payload.get("accuracy", "standard"),
                payload.get("properties", []),
            )

        return {"error": f"Unknown task: {task}"}
