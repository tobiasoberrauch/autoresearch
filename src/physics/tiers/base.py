from abc import ABC, abstractmethod
from typing import Any


class SimulationInput:
    """Input for a simulation tier."""

    def __init__(
        self,
        composition: dict[str, float],
        material_domain: str,
        requested_properties: list[str],
        config: dict | None = None,
    ):
        self.composition = composition
        self.material_domain = material_domain
        self.requested_properties = requested_properties
        self.config = config or {}


class SimulationOutput:
    """Output from a simulation tier."""

    def __init__(
        self,
        property_values: dict[str, dict],
        method_metadata: dict,
        explainability: dict | None = None,
        is_partial: bool = False,
    ):
        self.property_values = property_values  # {prop: {value, unit, uncertainty}}
        self.method_metadata = method_metadata
        self.explainability = explainability
        self.is_partial = is_partial


class BaseSimulationTier(ABC):
    """Abstract base class for all simulation tiers."""

    @property
    @abstractmethod
    def tier_name(self) -> str:
        """Return tier identifier: 'pinns', 'group_contribution', or 'detailed'."""
        ...

    @property
    @abstractmethod
    def supported_domains(self) -> list[str]:
        """Return list of supported material domains."""
        ...

    @property
    @abstractmethod
    def supported_properties(self) -> list[str]:
        """Return list of property types this tier can compute."""
        ...

    @abstractmethod
    async def validate(self, sim_input: SimulationInput) -> tuple[bool, str]:
        """Validate if this tier can handle the input. Returns (valid, reason)."""
        ...

    @abstractmethod
    async def simulate(self, sim_input: SimulationInput) -> SimulationOutput:
        """Run the simulation and return results."""
        ...

    @abstractmethod
    async def explain(self, sim_input: SimulationInput, output: SimulationOutput) -> dict:
        """Generate explainability data for the simulation result."""
        ...
