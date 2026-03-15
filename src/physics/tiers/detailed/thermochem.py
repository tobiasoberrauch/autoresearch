"""Thermochemical database runner for ceramic property simulation."""
import logging
import time

logger = logging.getLogger(__name__)

try:
    from src.physics.tiers.base import BaseSimulationTier, SimulationInput, SimulationOutput
except ImportError:
    from physics.tiers.base import BaseSimulationTier, SimulationInput, SimulationOutput

# Thermochemical data for ceramic phases (simplified from NIST/JANAF tables)
THERMOCHEM_DATA = {
    "SiO2": {"Hf_298": -910.7, "S_298": 41.46, "Cp_298": 44.43, "density": 2.20, "melting_point": 1713},
    "Al2O3": {"Hf_298": -1675.7, "S_298": 50.92, "Cp_298": 79.04, "density": 3.99, "melting_point": 2072},
    "CaO": {"Hf_298": -634.9, "S_298": 38.1, "Cp_298": 42.06, "density": 3.34, "melting_point": 2572},
    "MgO": {"Hf_298": -601.6, "S_298": 26.95, "Cp_298": 37.20, "density": 3.58, "melting_point": 2852},
    "ZrO2": {"Hf_298": -1100.6, "S_298": 50.36, "Cp_298": 56.19, "density": 5.68, "melting_point": 2715},
    "TiO2": {"Hf_298": -944.0, "S_298": 50.33, "Cp_298": 55.06, "density": 4.23, "melting_point": 1843},
    "Fe2O3": {"Hf_298": -824.2, "S_298": 87.40, "Cp_298": 103.85, "density": 5.24, "melting_point": 1565},
    "ZnO": {"Hf_298": -350.5, "S_298": 43.64, "Cp_298": 40.25, "density": 5.61, "melting_point": 1975},
}


class ThermochemTier(BaseSimulationTier):
    """Thermochemical database tier for ceramic property simulation."""

    @property
    def tier_name(self) -> str:
        return "detailed"

    @property
    def supported_domains(self) -> list[str]:
        return ["ceramic"]

    @property
    def supported_properties(self) -> list[str]:
        return ["density", "melting_point", "heat_capacity",
                "formation_enthalpy", "entropy"]

    async def validate(self, sim_input: SimulationInput) -> tuple[bool, str]:
        if sim_input.material_domain != "ceramic":
            return False, "Thermochem runner only supports ceramic domain"
        return True, "Valid"

    async def simulate(self, sim_input: SimulationInput) -> SimulationOutput:
        start = time.monotonic()
        property_values = {}
        convergence_data = {}

        # Weighted average of thermochemical properties
        for prop in sim_input.requested_properties:
            total = 0.0
            total_fraction = 0.0
            sources = []

            prop_key_map = {
                "density": "density",
                "melting_point": "melting_point",
                "heat_capacity": "Cp_298",
                "formation_enthalpy": "Hf_298",
                "entropy": "S_298",
            }

            db_key = prop_key_map.get(prop)
            if not db_key:
                continue

            for component, percentage in sim_input.composition.items():
                data = THERMOCHEM_DATA.get(component)
                if data and db_key in data:
                    fraction = percentage / 100.0
                    total += data[db_key] * fraction
                    total_fraction += fraction
                    sources.append({"phase": component, "value": data[db_key], "source": "NIST/JANAF"})

            if total_fraction > 0:
                if total_fraction < 1.0:
                    total /= total_fraction

                unit_map = {"density": "g/cm3", "melting_point": "°C", "heat_capacity": "J/mol·K",
                           "formation_enthalpy": "kJ/mol", "entropy": "J/mol·K"}

                property_values[prop] = {
                    "value": round(total, 4),
                    "unit": unit_map.get(prop, ""),
                    "uncertainty": round(abs(total * 0.05), 4),
                }
                convergence_data[prop] = {"sources": sources, "method": "thermochemical_database"}

        elapsed_ms = (time.monotonic() - start) * 1000

        return SimulationOutput(
            property_values=property_values,
            method_metadata={"tier": "detailed", "method": "thermochemical", "database": "NIST/JANAF", "runtime_ms": round(elapsed_ms, 2)},
            explainability={"report_type": "convergence_analysis", "convergence_data": convergence_data},
        )

    async def explain(self, sim_input: SimulationInput, output: SimulationOutput) -> dict:
        return output.explainability or {}
