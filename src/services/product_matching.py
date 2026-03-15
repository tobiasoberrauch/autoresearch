from typing import Any
from uuid import UUID

class ProductMatcher:
    """Match customer requirements against existing product formulations."""

    async def find_matches(
        self,
        extracted_targets: list[dict],
        application_domain: str,
        max_results: int = 5,
    ) -> list[dict]:
        """Search existing formulations for matches.
        Returns list of existing product matches with scores."""
        # Placeholder - real implementation queries DB
        return []

    def calculate_match_score(
        self, formulation_properties: list[dict], targets: list[dict]
    ) -> float:
        """Calculate how well a formulation matches the target requirements."""
        if not targets:
            return 0.0

        scores = []
        for target in targets:
            prop_type = target["property_type"]
            target_value = target.get("target_value", 0)

            matching_prop = next(
                (p for p in formulation_properties if p.get("property_type") == prop_type),
                None
            )

            if matching_prop is None:
                scores.append(0.0)
                continue

            actual_value = matching_prop.get("value", 0)
            if target_value != 0:
                error_pct = abs(actual_value - target_value) / abs(target_value)
                scores.append(max(0, 1 - error_pct))
            else:
                scores.append(0.5)

        weights = [t.get("priority_weight", 1.0) for t in targets]
        total_weight = sum(weights)
        if total_weight == 0:
            return 0.0
        return sum(s * w for s, w in zip(scores, weights)) / total_weight
