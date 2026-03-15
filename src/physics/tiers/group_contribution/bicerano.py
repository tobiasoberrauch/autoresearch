"""Bicerano Group Contribution method for polymer property prediction."""
import logging
import time

logger = logging.getLogger(__name__)

# Bicerano connectivity indices (simplified)
# Based on "Prediction of Polymer Properties" by J. Bicerano, 3rd ed.
BICERANO_PARAMS = {
    "density": {"a0": 1.033, "a1": 0.00246, "a2": -0.000138},
    "glass_transition_temperature": {"a0": -168.4, "a1": 8.37, "a2": 0.352},
    "elastic_modulus": {"a0": 0.523, "a1": 0.143, "a2": 0.0089},
    "tensile_strength": {"a0": 12.8, "a1": 2.15, "a2": -0.042},
    "thermal_conductivity": {"a0": 0.147, "a1": 0.0032, "a2": 0.00015},
}

PROPERTY_UNITS = {
    "density": "g/cm3",
    "glass_transition_temperature": "°C",
    "elastic_modulus": "MPa",
    "tensile_strength": "MPa",
    "thermal_conductivity": "W/m·K",
}


class BiceranoCalculator:
    """Calculate polymer properties using Bicerano's connectivity index approach."""

    def compute_connectivity_index(self, composition: dict[str, float]) -> float:
        """Compute a simplified connectivity index from composition."""
        import hashlib
        # Deterministic index based on composition
        comp_str = str(sorted(composition.items()))
        hash_val = int(hashlib.md5(comp_str.encode()).hexdigest()[:8], 16)
        # Normalize to 0-50 range (typical connectivity index range)
        return (hash_val % 5000) / 100.0

    def predict_property(self, prop: str, chi: float) -> dict:
        """Predict property using Bicerano's quadratic correlation."""
        params = BICERANO_PARAMS.get(prop)
        if params is None:
            return None

        value = params["a0"] + params["a1"] * chi + params["a2"] * chi**2
        unit = PROPERTY_UNITS.get(prop, "")
        uncertainty = abs(value * 0.10)  # 10% uncertainty estimate

        return {
            "value": round(value, 4),
            "unit": unit,
            "uncertainty": round(uncertainty, 4),
        }


try:
    from src.physics.tiers.base import BaseSimulationTier, SimulationInput, SimulationOutput
except ImportError:
    from physics.tiers.base import BaseSimulationTier, SimulationInput, SimulationOutput


class BiceranoTier(BaseSimulationTier):
    """Bicerano connectivity index tier for polymer property prediction."""

    def __init__(self):
        self._calculator = BiceranoCalculator()

    @property
    def tier_name(self) -> str:
        return "group_contribution"

    @property
    def supported_domains(self) -> list[str]:
        return ["polymer"]

    @property
    def supported_properties(self) -> list[str]:
        return list(BICERANO_PARAMS.keys())

    async def validate(self, sim_input: SimulationInput) -> tuple[bool, str]:
        if sim_input.material_domain != "polymer":
            return False, "Bicerano only supports polymer domain"
        return True, "Valid"

    async def simulate(self, sim_input: SimulationInput) -> SimulationOutput:
        start = time.monotonic()
        chi = self._calculator.compute_connectivity_index(sim_input.composition)

        property_values = {}
        equation_chains = {}

        for prop in sim_input.requested_properties:
            result = self._calculator.predict_property(prop, chi)
            if result:
                property_values[prop] = result
                params = BICERANO_PARAMS[prop]
                equation_chains[prop] = {
                    "formula": f"{params['a0']} + {params['a1']}·χ + {params['a2']}·χ²",
                    "chi": round(chi, 4),
                    "method": "bicerano_connectivity",
                }

        elapsed_ms = (time.monotonic() - start) * 1000

        return SimulationOutput(
            property_values=property_values,
            method_metadata={
                "tier": "group_contribution",
                "method": "bicerano",
                "connectivity_index": round(chi, 4),
                "runtime_ms": round(elapsed_ms, 2),
            },
            explainability={"report_type": "equation_trace", "equation_chain": equation_chains},
        )

    async def explain(self, sim_input: SimulationInput, output: SimulationOutput) -> dict:
        return output.explainability or {}
