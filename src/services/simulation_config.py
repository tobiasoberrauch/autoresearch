"""Simulation backend configuration service."""
import logging
from uuid import uuid4
from typing import Optional

logger = logging.getLogger(__name__)


class SimulationConfigService:
    """Manages simulation backend configurations for all 4 domains x 3 tiers."""

    def __init__(self):
        self._backends: dict[str, dict] = {}
        self._seed_defaults()

    def _seed_defaults(self):
        """Seed default backends for all domain x tier combinations."""
        # Create 12 default backends: 4 domains x 3 tiers
        defaults = [
            # Polymers
            {"name": "polymer_pinns", "material_domain": "polymer", "tier": "pinns",
             "simulation_type": "pinns", "supported_properties": ["density", "glass_transition_temperature", "elastic_modulus"],
             "accuracy_level": "screening", "max_timeout_seconds": 300, "max_concurrent_jobs": 10},
            {"name": "polymer_gc", "material_domain": "polymer", "tier": "group_contribution",
             "simulation_type": "van_krevelen", "supported_properties": ["density", "glass_transition_temperature", "elastic_modulus", "thermal_conductivity"],
             "accuracy_level": "standard", "max_timeout_seconds": 30, "max_concurrent_jobs": 5},
            {"name": "polymer_lammps", "material_domain": "polymer", "tier": "detailed",
             "simulation_type": "lammps", "supported_properties": ["density", "glass_transition_temperature", "elastic_modulus", "viscosity"],
             "accuracy_level": "high", "max_timeout_seconds": 1800, "max_concurrent_jobs": 3},
            # Inorganics
            {"name": "inorganic_pinns", "material_domain": "inorganic", "tier": "pinns",
             "simulation_type": "pinns", "supported_properties": ["density", "band_gap", "melting_point"],
             "accuracy_level": "screening", "max_timeout_seconds": 300, "max_concurrent_jobs": 10},
            {"name": "inorganic_gc", "material_domain": "inorganic", "tier": "group_contribution",
             "simulation_type": "empirical_oxide", "supported_properties": ["density", "melting_point", "thermal_expansion"],
             "accuracy_level": "standard", "max_timeout_seconds": 30, "max_concurrent_jobs": 5},
            {"name": "inorganic_dft", "material_domain": "inorganic", "tier": "detailed",
             "simulation_type": "dft_pyscf", "supported_properties": ["density", "band_gap", "formation_energy"],
             "accuracy_level": "high", "max_timeout_seconds": 3600, "max_concurrent_jobs": 2},
            # Alloys
            {"name": "alloy_pinns", "material_domain": "alloy", "tier": "pinns",
             "simulation_type": "pinns", "supported_properties": ["density", "melting_point", "hardness"],
             "accuracy_level": "screening", "max_timeout_seconds": 300, "max_concurrent_jobs": 10},
            {"name": "alloy_gc", "material_domain": "alloy", "tier": "group_contribution",
             "simulation_type": "mixing_rules", "supported_properties": ["density", "melting_point", "elastic_modulus", "thermal_conductivity"],
             "accuracy_level": "standard", "max_timeout_seconds": 30, "max_concurrent_jobs": 5},
            {"name": "alloy_calphad", "material_domain": "alloy", "tier": "detailed",
             "simulation_type": "calphad", "supported_properties": ["density", "phase_diagram", "solidus_temperature", "liquidus_temperature"],
             "accuracy_level": "high", "max_timeout_seconds": 1800, "max_concurrent_jobs": 3},
            # Ceramics
            {"name": "ceramic_pinns", "material_domain": "ceramic", "tier": "pinns",
             "simulation_type": "pinns", "supported_properties": ["density", "melting_point", "hardness"],
             "accuracy_level": "screening", "max_timeout_seconds": 300, "max_concurrent_jobs": 10},
            {"name": "ceramic_gc", "material_domain": "ceramic", "tier": "group_contribution",
             "simulation_type": "empirical_oxide", "supported_properties": ["density", "melting_point", "thermal_expansion", "thermal_conductivity"],
             "accuracy_level": "standard", "max_timeout_seconds": 30, "max_concurrent_jobs": 5},
            {"name": "ceramic_thermo", "material_domain": "ceramic", "tier": "detailed",
             "simulation_type": "thermochemical", "supported_properties": ["density", "heat_capacity", "gibbs_free_energy", "formation_enthalpy"],
             "accuracy_level": "high", "max_timeout_seconds": 1800, "max_concurrent_jobs": 3},
        ]

        for backend in defaults:
            backend_id = str(uuid4())
            backend["id"] = backend_id
            backend["is_enabled"] = True
            backend["config"] = {}
            self._backends[backend_id] = backend

    def list_backends(self, domain=None, tier=None) -> list[dict]:
        """List all backends, optionally filtered."""
        backends = list(self._backends.values())
        if domain:
            backends = [b for b in backends if b["material_domain"] == domain]
        if tier:
            backends = [b for b in backends if b["tier"] == tier]
        return backends

    def get_backend(self, backend_id: str) -> Optional[dict]:
        return self._backends.get(backend_id)

    def update_backend(self, backend_id: str, updates: dict) -> Optional[dict]:
        backend = self._backends.get(backend_id)
        if not backend:
            return None
        allowed = {"accuracy_level", "max_timeout_seconds", "max_concurrent_jobs", "is_enabled", "config"}
        for key, value in updates.items():
            if key in allowed:
                backend[key] = value
        return backend

    def get_backend_for_simulation(self, domain: str, tier: str) -> Optional[dict]:
        for b in self._backends.values():
            if b["material_domain"] == domain and b["tier"] == tier and b["is_enabled"]:
                return b
        return None
