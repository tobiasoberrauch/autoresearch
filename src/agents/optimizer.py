from uuid import UUID
from typing import Any
from src.agents.tools.base import ToolRegistry, SessionContext
from src.agents.tools.registry import create_default_registry


class OptimizerAgent:
    """Agentic pipeline for formulation optimization.
    Orchestrates: search -> predict -> simulate -> screen -> rank -> pareto"""

    def __init__(self, registry: ToolRegistry | None = None):
        self.registry = registry or create_default_registry()

    async def run(
        self,
        session_id: UUID,
        formulation_id: UUID,
        targets: list[dict],
        constraints: dict | None = None,
        user_role: str = "rd_engineer",
    ) -> dict[str, Any]:
        """Execute optimization pipeline."""
        context = SessionContext(session_id=session_id, user_role=user_role)
        constraints = constraints or {}
        all_warnings = []

        # Step 1: Embed the source formulation and find similar formulations
        search_tool = self.registry.get("formulation_search")
        search_result = await search_tool.execute(
            {"formulation_id": str(formulation_id), "limit": 50},
            context,
        )
        all_warnings.extend(search_result.warnings)

        # Step 2: Predict properties for candidate compositions
        predict_tool = self.registry.get("property_predict")
        candidates = search_result.data.get("results", [])
        property_types = [t["property_type"] for t in targets]

        for candidate in candidates:
            pred_result = await predict_tool.execute(
                {"features": candidate.get("embedding", []), "property_types": property_types},
                context,
            )
            candidate["predictions"] = pred_result.data.get("predictions", {})
            all_warnings.extend(pred_result.warnings)

        # Step 3: Screen for toxicity
        screen_tool = self.registry.get("toxicity_screen")
        cas_numbers = []
        for c in candidates:
            cas_numbers.extend(c.get("ingredient_cas_numbers", []))
        if cas_numbers:
            screen_result = await screen_tool.execute({"cas_numbers": list(set(cas_numbers))}, context)
            all_warnings.extend(screen_result.warnings)
            # Map toxicity status to candidates
            screenings = {s["cas_number"]: s for s in screen_result.data.get("screenings", [])}
            for candidate in candidates:
                ingredient_cas = candidate.get("ingredient_cas_numbers", [])
                flagged = [cas for cas in ingredient_cas if screenings.get(cas, {}).get("status") == "flagged"]
                candidate["toxicity_status"] = "flagged" if flagged else "clear"
                candidate["toxicity_details"] = {"flagged_substances": flagged}

        # Step 4: Search literature for supporting evidence
        lit_tool = self.registry.get("literature_search")
        query = " ".join(property_types + [str(targets[0].get("target_value", ""))])
        lit_result = await lit_tool.execute({"query": query}, context)
        literature_refs = lit_result.data.get("references", [])
        all_warnings.extend(lit_result.warnings)

        # Step 5: Pareto optimization for multi-objective
        if len(targets) > 1:
            pareto_tool = self.registry.get("pareto_optimize")
            pareto_result = await pareto_tool.execute(
                {"candidates": candidates, "targets": targets}, context
            )
            pareto_solutions = pareto_result.data.get("solutions", [])
            for sol in pareto_solutions:
                if sol["idx"] < len(candidates):
                    candidates[sol["idx"]]["pareto_front"] = sol["is_pareto"]

        # Step 6: Rank candidates
        from src.services.ranking import CandidateRanker
        ranker = CandidateRanker()
        for c in candidates:
            c["literature_refs"] = literature_refs
        ranked = ranker.rank(candidates, targets)

        # Filter by max_candidates
        max_candidates = constraints.get("max_candidates", 10)
        ranked = ranked[:max_candidates]

        return {
            "candidates": ranked,
            "warnings": [{"type": w.type if hasattr(w, 'type') else w.get("type", ""),
                          "message": w.message if hasattr(w, 'message') else w.get("message", "")}
                         for w in all_warnings],
            "literature_references": literature_refs,
        }
