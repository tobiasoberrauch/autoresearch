from uuid import UUID
from typing import Any
from src.agents.tools.base import ToolRegistry, SessionContext
from src.agents.tools.registry import create_default_registry
from src.services.design_space import DesignSpaceExplorer
from src.services.validation_plan import ValidationPlanGenerator
from src.services.ranking import CandidateRanker

class DiscovererAgent:
    """Agentic pipeline for novel material discovery.
    Orchestrates: design space -> predict -> simulate -> screen -> literature -> rank -> validation plan."""

    def __init__(self, registry: ToolRegistry | None = None):
        self.registry = registry or create_default_registry()
        self.explorer = DesignSpaceExplorer()
        self.plan_gen = ValidationPlanGenerator()
        self.ranker = CandidateRanker()

    async def run(
        self,
        session_id: UUID,
        description: str,
        targets: list[dict],
        constraints: dict | None = None,
        user_role: str = "rd_engineer",
    ) -> dict[str, Any]:
        context = SessionContext(session_id=session_id, user_role=user_role)
        constraints = constraints or {}
        all_warnings = []

        # Step 1: Search for similar known formulations as seeds
        search_tool = self.registry.get("formulation_search")
        search_result = await search_tool.execute({"query": description, "limit": 20}, context)
        seed_formulations = search_result.data.get("results", [])
        all_warnings.extend(search_result.warnings)

        # Step 2: Explore design space
        novel_compositions = self.explorer.explore(targets, seed_formulations, constraints.get("max_candidates", 10) * 3)

        # Step 3: Predict properties for novel compositions
        predict_tool = self.registry.get("property_predict")
        property_types = [t["property_type"] for t in targets]

        candidates = []
        for comp in novel_compositions:
            embed_tool = self.registry.get("composition_embed")
            embed_result = await embed_tool.execute({"composition": comp.get("composition", {})}, context)

            pred_result = await predict_tool.execute(
                {"features": embed_result.data.get("embedding", []), "property_types": property_types},
                context,
            )
            candidates.append({
                "composition": comp.get("composition", {}),
                "predictions": pred_result.data.get("predictions", {}),
                "method": comp.get("method", ""),
            })

        # Step 4: Screen for toxicity
        screen_tool = self.registry.get("toxicity_screen")
        # Collect unique CAS numbers from compositions
        # Placeholder - real implementation maps ingredient names to CAS

        # Step 5: Literature search
        lit_tool = self.registry.get("literature_search")
        lit_result = await lit_tool.execute({"query": description}, context)
        literature_refs = lit_result.data.get("references", [])
        all_warnings.extend(lit_result.warnings)

        # Step 6: Rank candidates
        for c in candidates:
            c["toxicity_status"] = "unknown"
            c["literature_refs"] = literature_refs
        ranked = self.ranker.rank(candidates, targets)

        # Step 7: Generate validation plans for top candidates
        for candidate in ranked[:5]:
            plan = self.plan_gen.generate(candidate, property_types)
            candidate["validation_plan"] = plan

        max_candidates = constraints.get("max_candidates", 10)
        return {
            "candidates": ranked[:max_candidates],
            "warnings": [{"type": getattr(w, 'type', ''), "message": getattr(w, 'message', '')} for w in all_warnings],
            "literature_references": literature_refs,
        }
