from uuid import UUID
from typing import Any
from src.agents.tools.base import ToolRegistry, SessionContext
from src.agents.tools.registry import create_default_registry
from src.services.ingredient_matching import IngredientMatcher
from src.services.combinations import CombinationGenerator

class SubstitutorAgent:
    """Agentic pipeline for ingredient substitution.
    Orchestrates: ingredient search -> predict impact -> screen toxicity -> check regulatory -> rank."""

    def __init__(self, registry: ToolRegistry | None = None):
        self.registry = registry or create_default_registry()
        self.matcher = IngredientMatcher()
        self.combiner = CombinationGenerator()

    async def run(
        self,
        session_id: UUID,
        formulation_id: UUID,
        ingredient_to_replace: dict,
        performance_envelope: dict,
        regulatory_requirements: list[str] | None = None,
        max_candidates: int = 10,
        user_role: str = "rd_engineer",
    ) -> dict[str, Any]:
        context = SessionContext(session_id=session_id, user_role=user_role)
        all_warnings = []

        # Step 1: Find similar ingredients
        single_substitutes = await self.matcher.find_substitutes(
            ingredient_to_replace, performance_envelope, [], max_candidates
        )

        # Step 2: If insufficient 1:1 matches, generate combinations
        if len(single_substitutes) < 3:
            combinations = self.combiner.generate_combinations(
                ingredient_to_replace, [], max_components=3, max_results=max_candidates
            )
            single_substitutes.extend(combinations)

        # Step 3: Screen toxicity for all candidates
        screen_tool = self.registry.get("toxicity_screen")
        cas_numbers = [s.get("ingredient", {}).get("cas_number", "") for s in single_substitutes if not s.get("is_multi_ingredient")]
        cas_numbers = [c for c in cas_numbers if c]
        if cas_numbers:
            screen_result = await screen_tool.execute({"cas_numbers": cas_numbers}, context)
            all_warnings.extend(screen_result.warnings)

        # Step 4: Check regulatory status
        if regulatory_requirements:
            reg_tool = self.registry.get("regulatory_check")
            if cas_numbers:
                reg_result = await reg_tool.execute(
                    {"cas_numbers": cas_numbers, "jurisdictions": regulatory_requirements}, context
                )
                all_warnings.extend(reg_result.warnings)

        # Step 5: Predict property impact
        predict_tool = self.registry.get("property_predict")
        for candidate in single_substitutes:
            pred_result = await predict_tool.execute(
                {"features": [], "property_types": performance_envelope.get("maintain_properties", [])},
                context,
            )
            candidate["predictions"] = pred_result.data.get("predictions", {})

        return {
            "candidates": single_substitutes[:max_candidates],
            "warnings": [{"type": getattr(w, 'type', ''), "message": getattr(w, 'message', '')} for w in all_warnings],
        }
