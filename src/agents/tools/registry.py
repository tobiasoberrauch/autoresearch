from src.agents.tools.base import AgentTool, ToolResult, ToolRegistry, SessionContext
from typing import Any


# Tool implementations wrapping services


class FormulationSearchTool(AgentTool):
    name = "formulation_search"
    description = "Search and rank existing formulations by similarity or property filters"

    async def execute(self, input: dict[str, Any], context: SessionContext) -> ToolResult:
        from src.services.search import FormulationSearchService
        # DB session would be injected in real usage
        return ToolResult(success=True, data={"results": [], "note": "Requires DB session"})


class PropertyPredictTool(AgentTool):
    name = "property_predict"
    description = "Predict material properties from composition using ML ensemble"

    async def execute(self, input: dict[str, Any], context: SessionContext) -> ToolResult:
        from src.ml.prediction import PropertyPredictor
        predictor = PropertyPredictor()
        import numpy as np
        features = np.array(input.get("features", [0] * 512), dtype=np.float32)
        property_types = input.get("property_types", [])
        results = {}
        for pt in property_types:
            results[pt] = predictor.predict(features, pt)
        return ToolResult(success=True, data={"predictions": results})


class PhysicsSimulateTool(AgentTool):
    name = "physics_simulate"
    description = "Run physics-based simulation for a composition (async)"

    async def execute(self, input: dict[str, Any], context: SessionContext) -> ToolResult:
        from src.physics.worker import PhysicsSimulationWorker
        worker = PhysicsSimulationWorker()
        composition = input.get("composition", {})
        property_types = input.get("property_types", [])
        job = await worker.submit(composition, property_types)
        return ToolResult(success=True, data={"job_id": str(job.id), "status": job.status})


class ToxicityScreenTool(AgentTool):
    name = "toxicity_screen"
    description = "Screen ingredients against toxicity databases (ECHA, EPA)"

    async def execute(self, input: dict[str, Any], context: SessionContext) -> ToolResult:
        from src.screening.toxicity import ToxicityScreener
        screener = ToxicityScreener()
        cas_numbers = input.get("cas_numbers", [])
        results = await screener.screen_ingredients(cas_numbers)
        warnings = []
        for r in results:
            warnings.extend(r.get("warnings", []))
        return ToolResult(success=True, data={"screenings": results}, warnings=warnings)


class RegulatoryCheckTool(AgentTool):
    name = "regulatory_check"
    description = "Check per-jurisdiction regulatory status for ingredients"

    async def execute(self, input: dict[str, Any], context: SessionContext) -> ToolResult:
        from src.screening.regulatory import RegulatoryChecker
        checker = RegulatoryChecker()
        cas_numbers = input.get("cas_numbers", [])
        jurisdictions = input.get("jurisdictions")
        results = await checker.check_ingredients(cas_numbers, jurisdictions)
        return ToolResult(success=True, data={"regulatory_status": results})


class LiteratureSearchTool(AgentTool):
    name = "literature_search"
    description = "Search materials science literature for relevant references"

    async def execute(self, input: dict[str, Any], context: SessionContext) -> ToolResult:
        from src.literature.search import LiteratureSearchService
        service = LiteratureSearchService()
        query = input.get("query", "")
        results = await service.search(query)
        return ToolResult(
            success=True,
            data={"references": [{"title": r.title, "doi": r.doi, "relevance_score": r.relevance_score} for r in results]},
        )


class ParetoOptimizeTool(AgentTool):
    name = "pareto_optimize"
    description = "Find Pareto-optimal solutions for multi-objective optimization"

    async def execute(self, input: dict[str, Any], context: SessionContext) -> ToolResult:
        from src.services.pareto import ParetoOptimizer
        optimizer = ParetoOptimizer()
        candidates = input.get("candidates", [])
        targets = input.get("targets", [])
        solutions = optimizer.find_pareto_front(candidates, targets)
        return ToolResult(
            success=True,
            data={"solutions": [{"idx": s.candidate_idx, "is_pareto": s.is_pareto_optimal, "objectives": s.objectives} for s in solutions]},
        )


class CompositionEmbedTool(AgentTool):
    name = "composition_embed"
    description = "Generate vector embedding from material composition"

    async def execute(self, input: dict[str, Any], context: SessionContext) -> ToolResult:
        from src.ml.embeddings import CompositionEmbedder
        embedder = CompositionEmbedder()
        composition = input.get("composition", {})
        embedding = embedder.embed(composition)
        return ToolResult(success=True, data={"embedding": embedding.tolist()})


def create_default_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(FormulationSearchTool())
    registry.register(PropertyPredictTool())
    registry.register(PhysicsSimulateTool())
    registry.register(ToxicityScreenTool())
    registry.register(RegulatoryCheckTool())
    registry.register(LiteratureSearchTool())
    registry.register(ParetoOptimizeTool())
    registry.register(CompositionEmbedTool())
    return registry
