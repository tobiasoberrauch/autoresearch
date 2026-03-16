"""Van Krevelen Group Contribution method for polymer property prediction."""
import logging
import time

logger = logging.getLogger(__name__)

# Van Krevelen group contribution increments (simplified from published tables)
# Properties: molar volume (Vg), glass transition increment (Yg),
# cohesive energy (Ecoh), molar refraction (Rll)
GROUP_CONTRIBUTIONS = {
    # Hydrocarbon groups
    "-CH3": {"Vg": 33.5, "Yg": 2.7, "Ecoh": 4710, "molar_mass": 15.035},
    "-CH2-": {"Vg": 16.1, "Yg": 2.7, "Ecoh": 4940, "molar_mass": 14.027},
    "-CH<": {"Vg": -1.0, "Yg": 2.7, "Ecoh": 3430, "molar_mass": 13.019},
    ">C<": {"Vg": -19.2, "Yg": 2.7, "Ecoh": 1470, "molar_mass": 12.011},
    "=CH2": {"Vg": 28.5, "Yg": 5.0, "Ecoh": 4310, "molar_mass": 14.027},
    "=CH-": {"Vg": 13.5, "Yg": 5.0, "Ecoh": 4310, "molar_mass": 13.019},
    # Aromatic groups
    "-C6H4-": {"Vg": 71.4, "Yg": 25.0, "Ecoh": 31940, "molar_mass": 76.096},
    "-C6H3<": {"Vg": 52.4, "Yg": 25.0, "Ecoh": 31940, "molar_mass": 75.088},
    # Oxygen-containing groups
    "-OH": {"Vg": 10.0, "Yg": 25.0, "Ecoh": 29800, "molar_mass": 17.007},
    "-O-": {"Vg": 3.8, "Yg": 4.0, "Ecoh": 3350, "molar_mass": 15.999},
    "-COO-": {"Vg": 18.0, "Yg": 12.0, "Ecoh": 18000, "molar_mass": 44.009},
    ">C=O": {"Vg": 10.8, "Yg": 12.0, "Ecoh": 17370, "molar_mass": 28.010},
    # Nitrogen-containing groups
    "-NH2": {"Vg": 19.2, "Yg": 15.0, "Ecoh": 20500, "molar_mass": 16.023},
    "-NH-": {"Vg": 4.5, "Yg": 8.0, "Ecoh": 8400, "molar_mass": 15.015},
    # Sulfur-containing groups
    "-S-": {"Vg": 12.0, "Yg": 5.0, "Ecoh": 14200, "molar_mass": 32.06},
    "-SO2-": {"Vg": 22.3, "Yg": 20.0, "Ecoh": 28000, "molar_mass": 64.058},
    # Halogen groups
    "-Cl": {"Vg": 24.0, "Yg": 8.0, "Ecoh": 11550, "molar_mass": 35.453},
    "-F": {"Vg": 12.5, "Yg": 5.0, "Ecoh": 4190, "molar_mass": 18.998},
    # Silicon groups
    "-Si(CH3)2-": {"Vg": 75.5, "Yg": -8.0, "Ecoh": 4500, "molar_mass": 58.155},
}

# Known polymer repeat unit decompositions
POLYMER_GROUPS = {
    "Natural Rubber": [("=CH-", 1), ("-CH2-", 2), ("-CH3", 1), (">C<", 1)],
    "SBR": [("-CH2-", 3), ("=CH-", 1), ("-C6H4-", 0.23)],
    "EPDM": [("-CH2-", 4), ("-CH3", 1), ("=CH-", 0.1)],
    "NBR": [("-CH2-", 3), ("=CH-", 1), ("-CH<", 0.3)],
    "VMQ": [("-Si(CH3)2-", 1), ("-O-", 1)],
    "CR": [("-CH2-", 2), ("=CH-", 1), ("-Cl", 1)],
    "FKM": [("-CH2-", 1), ("-F", 4), (">C<", 1)],
    "NR": [("=CH-", 1), ("-CH2-", 2), ("-CH3", 1), (">C<", 1)],
}


class VanKrevelenCalculator:
    """Calculate polymer properties using Van Krevelen group contribution method."""

    def calculate_density(self, groups: list[tuple[str, float]]) -> dict:
        """Calculate density from molar volume and molar mass."""
        total_volume = 0.0
        total_mass = 0.0
        trace = []

        for group_name, count in groups:
            gc = GROUP_CONTRIBUTIONS.get(group_name)
            if gc is None:
                continue
            total_volume += gc["Vg"] * count
            total_mass += gc["molar_mass"] * count
            trace.append({"group": group_name, "count": count, "Vg_contribution": gc["Vg"] * count})

        if total_volume <= 0:
            return {"value": 1.0, "unit": "g/cm3", "uncertainty": 0.5, "trace": trace}

        density = total_mass / total_volume
        return {"value": round(density, 4), "unit": "g/cm3", "uncertainty": 0.05, "trace": trace}

    def calculate_tg(self, groups: list[tuple[str, float]]) -> dict:
        """Calculate glass transition temperature from Yg increments."""
        total_yg = 0.0
        trace = []

        for group_name, count in groups:
            gc = GROUP_CONTRIBUTIONS.get(group_name)
            if gc is None:
                continue
            total_yg += gc["Yg"] * count
            trace.append({"group": group_name, "count": count, "Yg_contribution": gc["Yg"] * count})

        # Tg = sum(Yg_i * n_i) — simplified Van Krevelen correlation
        # Typical Tg range: -120 to 300°C
        tg = total_yg * 10 - 100  # Empirical scaling
        return {"value": round(tg, 1), "unit": "°C", "uncertainty": 10.0, "trace": trace}

    def calculate_elastic_modulus(self, groups: list[tuple[str, float]]) -> dict:
        """Estimate elastic modulus from cohesive energy density."""
        total_ecoh = 0.0
        total_volume = 0.0
        trace = []

        for group_name, count in groups:
            gc = GROUP_CONTRIBUTIONS.get(group_name)
            if gc is None:
                continue
            total_ecoh += gc["Ecoh"] * count
            total_volume += gc["Vg"] * count
            trace.append({"group": group_name, "count": count, "Ecoh_contribution": gc["Ecoh"] * count})

        if total_volume <= 0:
            return {"value": 5.0, "unit": "MPa", "uncertainty": 2.0, "trace": trace}

        # CED = Ecoh / V, modulus ~ 3 * CED for amorphous polymers (simplified)
        ced = total_ecoh / total_volume  # J/cm3
        modulus = ced * 3 / 1000  # Convert to MPa (rough)
        return {"value": round(modulus, 2), "unit": "MPa", "uncertainty": round(modulus * 0.15, 2), "trace": trace}

    def get_groups_for_composition(self, composition: dict[str, float]) -> list[tuple[str, float]]:
        """Map composition ingredients to structural groups."""
        combined_groups: dict[str, float] = {}

        for ingredient, percentage in composition.items():
            weight_fraction = percentage / 100.0
            known_groups = POLYMER_GROUPS.get(ingredient)

            if known_groups:
                for group_name, count in known_groups:
                    combined_groups[group_name] = combined_groups.get(group_name, 0) + count * weight_fraction
            else:
                # Generic estimate for fillers and additives: treat as inert volume
                combined_groups["-CH2-"] = combined_groups.get("-CH2-", 0) + weight_fraction * 2

        return [(name, count) for name, count in combined_groups.items()]


try:
    from src.physics.tiers.base import BaseSimulationTier, SimulationInput, SimulationOutput
except ImportError:
    from physics.tiers.base import BaseSimulationTier, SimulationInput, SimulationOutput


class VanKrevelenTier(BaseSimulationTier):
    """Van Krevelen Group Contribution tier for polymer property prediction."""

    PROPERTY_CALCULATORS = {
        "density": "calculate_density",
        "glass_transition_temperature": "calculate_tg",
        "elastic_modulus": "calculate_elastic_modulus",
    }

    def __init__(self):
        self._calculator = VanKrevelenCalculator()

    @property
    def tier_name(self) -> str:
        return "group_contribution"

    @property
    def supported_domains(self) -> list[str]:
        return ["polymer"]

    @property
    def supported_properties(self) -> list[str]:
        return list(self.PROPERTY_CALCULATORS.keys())

    async def validate(self, sim_input: SimulationInput) -> tuple[bool, str]:
        if sim_input.material_domain != "polymer":
            return False, "Van Krevelen only supports polymer domain"
        unsupported = [p for p in sim_input.requested_properties if p not in self.supported_properties]
        if unsupported:
            return False, f"Unsupported properties: {unsupported}"
        return True, "Valid"

    async def simulate(self, sim_input: SimulationInput) -> SimulationOutput:
        start = time.monotonic()

        groups = self._calculator.get_groups_for_composition(sim_input.composition)
        property_values = {}
        equation_chains = {}

        for prop in sim_input.requested_properties:
            method_name = self.PROPERTY_CALCULATORS.get(prop)
            if method_name:
                calculator_fn = getattr(self._calculator, method_name)
                result = calculator_fn(groups)
                trace = result.pop("trace", [])
                property_values[prop] = result
                equation_chains[prop] = {"groups": trace, "method": f"van_krevelen_{method_name}"}

        elapsed_ms = (time.monotonic() - start) * 1000

        return SimulationOutput(
            property_values=property_values,
            method_metadata={
                "tier": "group_contribution",
                "method": "van_krevelen",
                "groups_identified": len(groups),
                "runtime_ms": round(elapsed_ms, 2),
            },
            explainability={"report_type": "equation_trace", "equation_chain": equation_chains},
        )

    async def explain(self, sim_input: SimulationInput, output: SimulationOutput) -> dict:
        return output.explainability or {}
