from typing import Any

class IngredientMatcher:
    """Find substitute ingredients by functional similarity."""

    async def find_substitutes(
        self,
        ingredient_to_replace: dict,
        performance_envelope: dict,
        available_ingredients: list[dict],
        max_results: int = 10,
    ) -> list[dict]:
        """Find ingredients that can replace the target while maintaining performance."""
        candidates = []

        target_category = ingredient_to_replace.get("category", "")
        maintain_props = performance_envelope.get("maintain_properties", [])
        tolerance = performance_envelope.get("tolerance_percent", 10.0)

        for ingredient in available_ingredients:
            if ingredient.get("id") == ingredient_to_replace.get("id"):
                continue
            if ingredient.get("availability_status") in ("discontinued", "banned"):
                continue

            # Category-based similarity
            category_match = ingredient.get("category") == target_category

            # Functional similarity score
            score = 0.5 if category_match else 0.2

            candidates.append({
                "ingredient": ingredient,
                "similarity_score": score,
                "is_multi_ingredient": False,
                "components": [],
            })

        candidates.sort(key=lambda c: c["similarity_score"], reverse=True)
        return candidates[:max_results]
