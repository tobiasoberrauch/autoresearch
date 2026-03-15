"""CBAM (Carbon Border Adjustment Mechanism) carbon footprint estimator."""
import logging

logger = logging.getLogger(__name__)

# Default emission factors (kg CO2e per kg material)
# Simplified from EU Commission default values and Climatiq API data
EMISSION_FACTORS = {
    # Polymers (cradle-to-gate)
    "Natural Rubber": 1.8,
    "NR": 1.8,
    "SBR": 3.2,
    "EPDM": 4.1,
    "NBR": 3.8,
    "VMQ": 6.5,
    "CR": 4.5,
    "FKM": 12.0,
    # Fillers
    "Carbon Black N330": 2.5,
    "Carbon Black N550": 2.4,
    "Carbon Black N660": 2.3,
    "Carbon Black": 2.5,
    "Silica": 1.8,
    "Precipitated Silica": 2.0,
    "Fumed Silica": 3.5,
    # Additives
    "ZnO": 3.0,
    "Zinc Oxide": 3.0,
    "Stearic Acid": 2.2,
    "Sulfur": 0.5,
    "Paraffinic Oil": 1.2,
    "Naphthenic Oil": 1.5,
    "Process Oil": 1.3,
    # Inorganic / Ceramic
    "Calcium Carbonate": 0.4,
    "CaCO3": 0.4,
    "Talc": 0.3,
    "Clay": 0.2,
    "Kaolin": 0.3,
    "SiO2": 1.0,
    "Al2O3": 2.5,
    "CaO": 0.8,
    "MgO": 1.2,
    "TiO2": 5.0,
    "ZrO2": 4.5,
    "Fe2O3": 1.5,
    # Metals
    "Fe": 1.8,
    "Al": 8.0,
    "Cu": 4.0,
    "Ni": 12.0,
    "Ti": 35.0,
    "Cr": 15.0,
    "Zn": 3.5,
    "Mg": 6.0,
    "Mn": 3.0,
}

# Default for unknown materials
DEFAULT_EMISSION_FACTOR = 3.0


class CBAMEstimator:
    """Estimate CBAM carbon footprint for material compositions."""

    def __init__(self, emission_factors: dict[str, float] | None = None):
        self._factors = emission_factors or EMISSION_FACTORS

    def get_emission_factor(self, ingredient: str) -> float:
        """Get emission factor for an ingredient (kg CO2e per kg)."""
        return self._factors.get(ingredient, DEFAULT_EMISSION_FACTOR)

    def estimate_footprint(self, composition: dict[str, float]) -> dict:
        """Estimate carbon footprint for a composition.

        Args:
            composition: {ingredient: percentage}

        Returns:
            dict with total kg CO2e per kg and per-ingredient breakdown
        """
        total_co2e = 0.0
        breakdown = {}

        for ingredient, percentage in composition.items():
            weight_fraction = percentage / 100.0
            factor = self.get_emission_factor(ingredient)
            contribution = weight_fraction * factor
            total_co2e += contribution

            breakdown[ingredient] = {
                "weight_fraction": round(weight_fraction, 4),
                "emission_factor": factor,
                "contribution_kg_co2e": round(contribution, 4),
            }

        return {
            "total_kg_co2e_per_kg": round(total_co2e, 4),
            "breakdown": breakdown,
            "methodology": "CBAM default values (EU Commission 2025)",
        }
