import hashlib
import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class SimulationDispatcher:
    """Dispatches simulation requests to the appropriate tier and handles auto-cascade."""

    def __init__(self):
        self._tiers = {}  # tier_name -> {domain -> BaseSimulationTier}
        self._cascade_order = ["pinns", "group_contribution", "detailed"]

    def register_tier(self, tier_name: str, domain: str, tier_instance):
        """Register a simulation tier for a specific domain."""
        if tier_name not in self._tiers:
            self._tiers[tier_name] = {}
        self._tiers[tier_name][domain] = tier_instance
        logger.info(f"Registered tier {tier_name} for domain {domain}")

    def compute_composition_hash(self, composition: dict[str, float]) -> str:
        """Compute SHA-256 hash of normalized composition for deduplication."""
        # Normalize: sort keys, round to 4 decimal places
        normalized = {k: round(v, 4) for k, v in sorted(composition.items()) if v > 0}
        return hashlib.sha256(json.dumps(normalized, sort_keys=True).encode()).hexdigest()

    def validate_composition(self, composition: dict[str, float]) -> tuple[bool, str]:
        """Validate input composition. Returns (valid, reason)."""
        if not composition:
            return False, "Composition is empty"

        for ingredient, percentage in composition.items():
            if percentage < 0:
                return False, f"Negative percentage for {ingredient}: {percentage}"
            if percentage > 100:
                return False, f"Percentage exceeds 100% for {ingredient}: {percentage}"

        total = sum(composition.values())
        if abs(total - 100.0) > 5.0:  # 5% tolerance
            return False, f"Total percentage {total:.1f}% is not within tolerance of 100%"

        return True, "Valid"

    def select_tier(self, requested_tier: str, accuracy_level: str,
                    material_domain: str) -> str:
        """Select the appropriate tier based on request and accuracy level."""
        if requested_tier != "auto":
            return requested_tier

        # Auto-select based on accuracy level
        tier_map = {
            "screening": "pinns",
            "standard": "group_contribution",
            "high": "detailed",
        }
        return tier_map.get(accuracy_level, "group_contribution")

    def get_cascade_target(self, current_tier: str) -> Optional[str]:
        """Get the next tier in the cascade chain."""
        try:
            idx = self._cascade_order.index(current_tier)
            if idx + 1 < len(self._cascade_order):
                return self._cascade_order[idx + 1]
        except ValueError:
            pass
        return None

    def get_tier(self, tier_name: str, domain: str):
        """Get a registered tier instance."""
        return self._tiers.get(tier_name, {}).get(domain)

    def get_available_tiers(self, domain: str) -> list[str]:
        """Get list of available tiers for a domain."""
        return [name for name, domains in self._tiers.items() if domain in domains]

    def estimate_duration_ms(self, tier: str) -> int:
        """Estimate duration in milliseconds for a tier."""
        estimates = {
            "pinns": 200,
            "group_contribution": 5000,
            "detailed": 600000,  # 10 minutes
        }
        return estimates.get(tier, 60000)
