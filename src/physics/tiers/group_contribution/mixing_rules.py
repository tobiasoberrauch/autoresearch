"""Mixing rules for alloy property prediction."""
import logging
import time

logger = logging.getLogger(__name__)

# Elemental properties for common metals (at room temperature)
ELEMENT_PROPERTIES = {
    "Fe": {"density": 7.874, "melting_point": 1538, "elastic_modulus": 211000, "thermal_conductivity": 80.4},
    "Al": {"density": 2.700, "melting_point": 660, "elastic_modulus": 69000, "thermal_conductivity": 237},
    "Cu": {"density": 8.960, "melting_point": 1085, "elastic_modulus": 130000, "thermal_conductivity": 401},
    "Ni": {"density": 8.908, "melting_point": 1455, "elastic_modulus": 200000, "thermal_conductivity": 90.9},
    "Ti": {"density": 4.507, "melting_point": 1668, "elastic_modulus": 116000, "thermal_conductivity": 21.9},
    "Cr": {"density": 7.190, "melting_point": 1907, "elastic_modulus": 279000, "thermal_conductivity": 93.9},
    "Zn": {"density": 7.134, "melting_point": 420, "elastic_modulus": 108000, "thermal_conductivity": 116},
    "Mg": {"density": 1.738, "melting_point": 650, "elastic_modulus": 45000, "thermal_conductivity": 156},
    "Sn": {"density": 7.265, "melting_point": 232, "elastic_modulus": 50000, "thermal_conductivity": 66.8},
    "Mn": {"density": 7.210, "melting_point": 1246, "elastic_modulus": 198000, "thermal_conductivity": 7.81},
}

PROPERTY_UNITS = {
    "density": "g/cm3",
    "melting_point": "°C",
    "elastic_modulus": "MPa",
    "thermal_conductivity": "W/m·K",
}


class MixingRulesCalculator:
    """Calculate alloy properties using rule of mixtures and Vegard's law."""

    def rule_of_mixtures(self, composition: dict[str, float], prop: str) -> dict | None:
        """Linear rule of mixtures: P_alloy = Σ(xi * Pi)."""
        total = 0.0
        trace = []
        total_fraction = 0.0

        for element, percentage in composition.items():
            elem_props = ELEMENT_PROPERTIES.get(element)
            if elem_props and prop in elem_props:
                fraction = percentage / 100.0
                contribution = elem_props[prop] * fraction
                total += contribution
                total_fraction += fraction
                trace.append({"element": element, "fraction": round(fraction, 4), "contribution": round(contribution, 4)})

        if total_fraction == 0:
            return None

        # Normalize if not all elements recognized
        if total_fraction < 1.0:
            total /= total_fraction

        return {
            "value": round(total, 4),
            "unit": PROPERTY_UNITS.get(prop, ""),
            "uncertainty": round(abs(total * 0.08), 4),  # 8% uncertainty
            "trace": trace,
        }


try:
    from src.physics.tiers.base import BaseSimulationTier, SimulationInput, SimulationOutput
except ImportError:
    from physics.tiers.base import BaseSimulationTier, SimulationInput, SimulationOutput


class MixingRulesTier(BaseSimulationTier):
    """Mixing rules tier for alloy property prediction (Vegard's law)."""

    def __init__(self):
        self._calculator = MixingRulesCalculator()

    @property
    def tier_name(self) -> str:
        return "group_contribution"

    @property
    def supported_domains(self) -> list[str]:
        return ["alloy"]

    @property
    def supported_properties(self) -> list[str]:
        return list(PROPERTY_UNITS.keys())

    async def validate(self, sim_input: SimulationInput) -> tuple[bool, str]:
        if sim_input.material_domain != "alloy":
            return False, "Mixing rules only supports alloy domain"
        return True, "Valid"

    async def simulate(self, sim_input: SimulationInput) -> SimulationOutput:
        start = time.monotonic()
        property_values = {}
        equation_chains = {}

        for prop in sim_input.requested_properties:
            result = self._calculator.rule_of_mixtures(sim_input.composition, prop)
            if result:
                trace = result.pop("trace", [])
                property_values[prop] = result
                equation_chains[prop] = {
                    "groups": trace,
                    "formula": "P_alloy = Σ(xi · Pi) [rule of mixtures]",
                    "method": "vegard_law",
                }

        elapsed_ms = (time.monotonic() - start) * 1000

        return SimulationOutput(
            property_values=property_values,
            method_metadata={"tier": "group_contribution", "method": "mixing_rules", "runtime_ms": round(elapsed_ms, 2)},
            explainability={"report_type": "equation_trace", "equation_chain": equation_chains},
        )

    async def explain(self, sim_input: SimulationInput, output: SimulationOutput) -> dict:
        return output.explainability or {}
