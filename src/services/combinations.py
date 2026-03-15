from itertools import combinations
from typing import Any

class CombinationGenerator:
    """Generate multi-ingredient blends when no 1:1 substitute exists."""

    def generate_combinations(
        self,
        target_properties: dict,
        available_ingredients: list[dict],
        max_components: int = 3,
        max_results: int = 10,
    ) -> list[dict]:
        """Find ingredient combinations that match target properties."""
        results = []

        for n in range(2, max_components + 1):
            for combo in combinations(available_ingredients, n):
                # Skip if any ingredient is unavailable
                if any(i.get("availability_status") in ("discontinued", "banned") for i in combo):
                    continue

                # Calculate blend score (placeholder - real implementation uses property models)
                score = sum(1 for i in combo if i.get("category") == target_properties.get("category", "")) / n

                components = [
                    {"name": i.get("name", ""), "percentage": round(100 / n, 1)}
                    for i in combo
                ]

                results.append({
                    "components": components,
                    "is_multi_ingredient": True,
                    "blend_score": score,
                    "predicted_impact": {},
                })

        results.sort(key=lambda r: r["blend_score"], reverse=True)
        return results[:max_results]
