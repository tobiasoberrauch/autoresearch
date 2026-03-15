"""Analyst agent — result validation, Bayesian optimization, cross-tier comparison."""
import logging

from src.mas.a2a import A2AProtocol

logger = logging.getLogger(__name__)


class AnalystAgent:
    """Validates simulation results and performs cross-tier comparison."""

    AGENT_TYPE = "analyst"

    def __init__(self, protocol: A2AProtocol):
        self.protocol = protocol
        self.agent_id = None

    def validate_results(self, property_values: dict, domain: str) -> dict:
        """Validate that simulation results are physically plausible."""
        issues = []

        # Physical plausibility checks
        PLAUSIBILITY_RANGES = {
            "density": (0.1, 25.0),  # g/cm3
            "glass_transition_temperature": (-200, 500),  # °C
            "elastic_modulus": (0.01, 1000000),  # MPa
            "tensile_strength": (0.1, 5000),  # MPa
            "thermal_conductivity": (0.01, 500),  # W/m·K
            "melting_point": (-50, 4000),  # °C
        }

        for prop, data in property_values.items():
            value = data.get("value", 0) if isinstance(data, dict) else data
            bounds = PLAUSIBILITY_RANGES.get(prop)
            if bounds and not (bounds[0] <= value <= bounds[1]):
                issues.append(f"{prop}={value} outside plausible range {bounds}")

        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "properties_checked": len(property_values),
        }

    def compare_tiers(self, results: list[dict]) -> dict:
        """Compare results from different simulation tiers."""
        if len(results) < 2:
            return {"comparison": "insufficient_data", "tiers_compared": len(results)}

        comparisons = {}
        props = set()
        for r in results:
            for prop in r.get("property_values", {}):
                props.add(prop)

        for prop in props:
            values = []
            for r in results:
                pv = r.get("property_values", {}).get(prop, {})
                val = pv.get("value") if isinstance(pv, dict) else None
                if val is not None:
                    values.append({"tier": r.get("tier", "unknown"), "value": val})

            if len(values) >= 2:
                vals = [v["value"] for v in values]
                mean_val = sum(vals) / len(vals)
                spread = max(vals) - min(vals)
                agreement = "good" if spread / max(abs(mean_val), 1e-10) < 0.15 else "divergent"
                comparisons[prop] = {
                    "values": values,
                    "spread": round(spread, 4),
                    "agreement": agreement,
                }

        return {"comparisons": comparisons, "tiers_compared": len(results)}

    async def handle_message(self, message) -> dict:
        payload = message.payload if hasattr(message, 'payload') else message
        task = payload.get("task", "")

        if task == "validate_results":
            return self.validate_results(
                payload.get("property_values", {}),
                payload.get("domain", "polymer"),
            )
        elif task == "compare_tiers":
            return self.compare_tiers(payload.get("results", []))

        return {"error": f"Unknown task: {task}"}
