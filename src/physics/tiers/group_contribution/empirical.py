"""Empirical models for ceramics and inorganic property prediction."""
import logging
import time

logger = logging.getLogger(__name__)

# Oxide properties for common ceramic components
OXIDE_PROPERTIES = {
    "SiO2": {"density": 2.20, "melting_point": 1713, "thermal_conductivity": 1.4, "elastic_modulus": 73000, "molar_mass": 60.08},
    "Al2O3": {"density": 3.99, "melting_point": 2072, "thermal_conductivity": 30, "elastic_modulus": 370000, "molar_mass": 101.96},
    "CaO": {"density": 3.34, "melting_point": 2572, "thermal_conductivity": 11, "elastic_modulus": 190000, "molar_mass": 56.08},
    "MgO": {"density": 3.58, "melting_point": 2852, "thermal_conductivity": 42, "elastic_modulus": 300000, "molar_mass": 40.30},
    "Na2O": {"density": 2.27, "melting_point": 1132, "thermal_conductivity": 1.0, "elastic_modulus": 50000, "molar_mass": 61.98},
    "K2O": {"density": 2.32, "melting_point": 740, "thermal_conductivity": 0.8, "elastic_modulus": 40000, "molar_mass": 94.20},
    "Fe2O3": {"density": 5.24, "melting_point": 1565, "thermal_conductivity": 5, "elastic_modulus": 200000, "molar_mass": 159.69},
    "TiO2": {"density": 4.23, "melting_point": 1843, "thermal_conductivity": 8, "elastic_modulus": 230000, "molar_mass": 79.87},
    "ZrO2": {"density": 5.68, "melting_point": 2715, "thermal_conductivity": 2, "elastic_modulus": 200000, "molar_mass": 123.22},
    "ZnO": {"density": 5.61, "melting_point": 1975, "thermal_conductivity": 25, "elastic_modulus": 140000, "molar_mass": 81.38},
    "B2O3": {"density": 2.46, "melting_point": 450, "thermal_conductivity": 1.0, "elastic_modulus": 50000, "molar_mass": 69.62},
}

PROPERTY_UNITS = {
    "density": "g/cm3",
    "melting_point": "°C",
    "thermal_conductivity": "W/m·K",
    "elastic_modulus": "MPa",
}


try:
    from src.physics.tiers.base import BaseSimulationTier, SimulationInput, SimulationOutput
except ImportError:
    from physics.tiers.base import BaseSimulationTier, SimulationInput, SimulationOutput


class EmpiricalTier(BaseSimulationTier):
    """Empirical oxide model tier for ceramic and inorganic property prediction."""

    @property
    def tier_name(self) -> str:
        return "group_contribution"

    @property
    def supported_domains(self) -> list[str]:
        return ["ceramic", "inorganic"]

    @property
    def supported_properties(self) -> list[str]:
        return list(PROPERTY_UNITS.keys())

    async def validate(self, sim_input: SimulationInput) -> tuple[bool, str]:
        if sim_input.material_domain not in self.supported_domains:
            return False, f"Empirical models support ceramic/inorganic, got {sim_input.material_domain}"
        return True, "Valid"

    async def simulate(self, sim_input: SimulationInput) -> SimulationOutput:
        start = time.monotonic()
        property_values = {}
        equation_chains = {}

        for prop in sim_input.requested_properties:
            if prop not in PROPERTY_UNITS:
                continue

            total = 0.0
            total_fraction = 0.0
            trace = []

            for component, percentage in sim_input.composition.items():
                oxide = OXIDE_PROPERTIES.get(component)
                if oxide and prop in oxide:
                    fraction = percentage / 100.0
                    contribution = oxide[prop] * fraction
                    total += contribution
                    total_fraction += fraction
                    trace.append({"oxide": component, "fraction": round(fraction, 4), "contribution": round(contribution, 4)})

            if total_fraction > 0:
                if total_fraction < 1.0:
                    total /= total_fraction
                property_values[prop] = {
                    "value": round(total, 4),
                    "unit": PROPERTY_UNITS[prop],
                    "uncertainty": round(abs(total * 0.12), 4),
                }
                equation_chains[prop] = {"groups": trace, "formula": "P = Σ(wi · Pi) [oxide additive model]", "method": "empirical_oxide"}

        elapsed_ms = (time.monotonic() - start) * 1000

        return SimulationOutput(
            property_values=property_values,
            method_metadata={"tier": "group_contribution", "method": "empirical_oxide", "runtime_ms": round(elapsed_ms, 2)},
            explainability={"report_type": "equation_trace", "equation_chain": equation_chains},
        )

    async def explain(self, sim_input: SimulationInput, output: SimulationOutput) -> dict:
        return output.explainability or {}
